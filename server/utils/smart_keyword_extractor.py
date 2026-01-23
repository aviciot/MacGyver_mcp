"""
Smart Keyword Extractor - Self-Learning System
===============================================
Hybrid keyword extraction combining:
1. Fast rules-based extraction (90% of queries)
2. LLM fallback for complex queries (10% of queries)
3. Auto-learning from LLM results (dictionary grows over time)

Performance:
- Rules extraction: <1ms (cached dictionary)
- LLM fallback: ~200ms ($0.001/query)
- Cost optimization: Decreases over time as dictionary grows
"""

import re
import asyncio
import asyncpg
import logging
from typing import List, Tuple, Dict, Set
from datetime import datetime

logger = logging.getLogger(__name__)


class SmartKeywordExtractor:
    """
    Self-learning keyword extractor for code search.

    Features:
    - Fast dictionary-based extraction (in-memory cache)
    - LLM fallback for ambiguous queries
    - Auto-learning from LLM results
    - Usage statistics tracking
    """

    def __init__(self, db_config: Dict):
        """
        Initialize extractor with database configuration.

        Args:
            db_config: PostgreSQL configuration dict
        """
        self.db_config = db_config
        self.tech_terms: Set[str] = set()  # In-memory cache
        self.cache_loaded = False
        self._db_pool = None

        # Stopwords (common words to filter out)
        self.STOPWORDS = {
            'what', 'where', 'when', 'how', 'why', 'who', 'which', 'does', 'do',
            'is', 'are', 'can', 'could', 'would', 'should', 'the', 'a', 'an',
            'in', 'on', 'at', 'to', 'for', 'of', 'with', 'from', 'by', 'about',
            'this', 'that', 'these', 'those', 'i', 'you', 'we', 'they', 'it',
            'find', 'show', 'tell', 'explain', 'describe', 'understand', 'work',
            'works', 'working', 'used', 'using', 'make', 'makes', 'made',
            'like', 'have', 'has', 'had', 'been', 'being', 'have', 'has',
            'tools', 'tool', 'code', 'function', 'functions', 'method', 'methods',
            'file', 'files', 'some', 'any', 'all', 'each', 'every', 'both',
            'get', 'gets', 'set', 'sets', 'put', 'puts', 'give', 'gives',
            'take', 'takes', 'call', 'calls', 'called', 'calling'
        }

    async def init_cache(self):
        """Load keyword dictionary from database into memory"""
        if self.cache_loaded:
            return

        try:
            logger.info("🔄 Loading keyword dictionary from database...")

            # Create database pool
            self._db_pool = await asyncpg.create_pool(
                host=self.db_config['host'],
                port=self.db_config['port'],
                database=self.db_config['database'],
                user=self.db_config['user'],
                password=self.db_config['password'],
                min_size=2,
                max_size=5
            )

            # Load all keywords
            async with self._db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT keyword
                    FROM macgyver.keyword_dictionary
                    WHERE confidence_score >= 0.5
                    ORDER BY usage_count DESC
                """)

                self.tech_terms = {row['keyword'] for row in rows}

            self.cache_loaded = True
            logger.info(f"✅ Loaded {len(self.tech_terms)} keywords into cache")

        except Exception as e:
            logger.error(f"❌ Failed to load keyword dictionary: {e}")
            logger.warning("⚠️  Continuing with empty dictionary (will use LLM fallback)")
            self.tech_terms = set()
            self.cache_loaded = True

    async def close(self):
        """Close database pool"""
        if self._db_pool:
            await self._db_pool.close()

    async def extract_keywords(self, question: str) -> List[str]:
        """
        Extract keywords from question using hybrid approach.

        Args:
            question: Natural language question

        Returns:
            List of extracted keywords (lowercase)
        """
        if not self.cache_loaded:
            await self.init_cache()

        # STEP 1: Try rules-based extraction
        keywords, confidence = await self._extract_with_rules(question)

        # STEP 2: If confident, return immediately (fast path)
        if confidence >= 0.7:
            logger.info(f"✅ Rules extraction: {keywords} (confidence: {confidence:.2f})")
            await self._update_usage_stats(keywords)
            return keywords

        # STEP 3: Low confidence - use LLM fallback
        logger.info(f"🧠 Low confidence ({confidence:.2f}), using LLM fallback")
        llm_keywords = await self._extract_with_llm(question)

        # STEP 4: Learn new keywords
        await self._learn_new_keywords(llm_keywords)

        # STEP 5: Update usage stats
        await self._update_usage_stats(llm_keywords)

        return llm_keywords

    async def _extract_with_rules(self, question: str) -> Tuple[List[str], float]:
        """
        Extract keywords using rules + dictionary.

        Returns:
            (keywords, confidence_score)
        """
        keywords = set()
        confidence_signals = []

        # 1. Capture proper nouns (Oracle, MySQL, PostgreSQL, etc.)
        proper_nouns = re.findall(r'\b[A-Z][a-z]+\b', question)
        if proper_nouns:
            keywords.update(p.lower() for p in proper_nouns)
            confidence_signals.append(0.3)  # +30% confidence
            logger.debug(f"   Found proper nouns: {proper_nouns}")

        # 2. Match tech dictionary
        question_lower = question.lower()
        tech_matches = [t for t in self.tech_terms if t in question_lower]
        if tech_matches:
            keywords.update(tech_matches)
            confidence_signals.append(0.4)  # +40% confidence
            logger.debug(f"   Found tech terms: {tech_matches}")

        # 3. Meaningful words (after stopwords AND not already in keywords)
        words = re.findall(r'\b\w{4,}\b', question_lower)  # 4+ chars
        meaningful = [w for w in words if w not in self.STOPWORDS and w not in keywords]
        if meaningful:
            # Only add words not already captured
            keywords.update(meaningful[:3])  # Top 3 only (reduced from 5)
            if len(meaningful) >= 3:
                confidence_signals.append(0.2)  # +20% confidence
            logger.debug(f"   Found meaningful words: {meaningful[:3]}")

        # Calculate confidence
        confidence = min(1.0, sum(confidence_signals))

        return list(keywords)[:10], confidence

    async def _extract_with_llm(self, question: str) -> List[str]:
        """
        Use LLM to extract keywords (fallback for complex queries).

        This uses Anthropic's API with Haiku model (~200ms, $0.001/query).
        """
        try:
            import anthropic
            import os

            # Get API key from environment
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                logger.warning("⚠️  ANTHROPIC_API_KEY not set, falling back to rules extraction")
                keywords, _ = await self._extract_with_rules(question)
                return keywords

            client = anthropic.Anthropic(api_key=api_key)

            prompt = f"""Extract technical keywords for code search.
Focus on: technology names, specific tools, database names, frameworks, concepts.
Ignore common words like "how", "what", "work", "does".

Question: "{question}"

Return ONLY comma-separated lowercase keywords (no explanations).
Example: "oracle, analysis, performance, query"

Keywords:"""

            # Call Haiku (fast + cheap)
            response = client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=50,
                messages=[{"role": "user", "content": prompt}]
            )

            # Extract keywords from response
            content = response.content[0].text.strip()
            keywords = [k.strip().lower() for k in content.split(',')]
            keywords = [k for k in keywords if k and len(k) > 2][:10]  # Max 10

            logger.info(f"🧠 LLM extracted: {keywords}")
            return keywords

        except ImportError:
            logger.warning("⚠️  anthropic package not installed, falling back to rules")
            keywords, _ = await self._extract_with_rules(question)
            return keywords
        except Exception as e:
            logger.error(f"❌ LLM extraction failed: {e}")
            # Fallback to rules
            keywords, _ = await self._extract_with_rules(question)
            return keywords

    async def _learn_new_keywords(self, keywords: List[str]):
        """
        Auto-append new keywords to dictionary (self-learning).

        Args:
            keywords: Keywords extracted by LLM
        """
        if not self._db_pool:
            return

        new_keywords = [k for k in keywords if k not in self.tech_terms]

        if new_keywords:
            logger.info(f"🎓 Learning {len(new_keywords)} new keywords: {new_keywords}")

            try:
                async with self._db_pool.acquire() as conn:
                    for keyword in new_keywords:
                        await conn.execute("""
                            INSERT INTO macgyver.keyword_dictionary
                                (keyword, category, learned_from_llm, confidence_score)
                            VALUES ($1, 'learned', true, 0.8)
                            ON CONFLICT (keyword) DO UPDATE
                            SET usage_count = macgyver.keyword_dictionary.usage_count + 1,
                                last_used_at = CURRENT_TIMESTAMP
                        """, keyword)

                        # Add to in-memory cache
                        self.tech_terms.add(keyword)

                logger.info(f"📚 Dictionary size: {len(self.tech_terms)} terms (↑ {len(new_keywords)})")

            except Exception as e:
                logger.error(f"❌ Failed to learn keywords: {e}")

    async def _update_usage_stats(self, keywords: List[str]):
        """
        Update usage statistics for keywords.

        Args:
            keywords: Keywords that were used in search
        """
        if not self._db_pool:
            return

        try:
            async with self._db_pool.acquire() as conn:
                for keyword in keywords:
                    if keyword in self.tech_terms:
                        await conn.execute("""
                            UPDATE macgyver.keyword_dictionary
                            SET usage_count = usage_count + 1,
                                last_used_at = CURRENT_TIMESTAMP
                            WHERE keyword = $1
                        """, keyword)
        except Exception as e:
            logger.debug(f"Failed to update usage stats: {e}")

    async def get_stats(self) -> Dict:
        """Get dictionary statistics"""
        if not self._db_pool:
            return {}

        try:
            async with self._db_pool.acquire() as conn:
                stats = await conn.fetchrow("""
                    SELECT
                        COUNT(*) as total_keywords,
                        COUNT(*) FILTER (WHERE learned_from_llm = true) as learned_keywords,
                        SUM(usage_count) as total_usage,
                        MAX(last_used_at) as last_activity
                    FROM macgyver.keyword_dictionary
                """)

                category_stats = await conn.fetch("""
                    SELECT
                        category,
                        COUNT(*) as count,
                        SUM(usage_count) as uses
                    FROM macgyver.keyword_dictionary
                    GROUP BY category
                    ORDER BY count DESC
                """)

                top_keywords = await conn.fetch("""
                    SELECT keyword, usage_count, category, learned_from_llm
                    FROM macgyver.keyword_dictionary
                    ORDER BY usage_count DESC
                    LIMIT 20
                """)

                return {
                    "total_keywords": stats['total_keywords'],
                    "learned_from_llm": stats['learned_keywords'],
                    "percentage_learned": round(stats['learned_keywords'] / max(stats['total_keywords'], 1) * 100, 1),
                    "total_usage": stats['total_usage'],
                    "last_activity": stats['last_activity'].isoformat() if stats['last_activity'] else None,
                    "by_category": [
                        {
                            "category": row['category'],
                            "count": row['count'],
                            "uses": row['uses']
                        }
                        for row in category_stats
                    ],
                    "top_keywords": [
                        {
                            "keyword": row['keyword'],
                            "uses": row['usage_count'],
                            "category": row['category'],
                            "learned": row['learned_from_llm']
                        }
                        for row in top_keywords
                    ]
                }
        except Exception as e:
            logger.error(f"❌ Failed to get stats: {e}")
            return {}


# Singleton instance
_extractor_instance = None


async def get_keyword_extractor(db_config: Dict = None) -> SmartKeywordExtractor:
    """Get singleton keyword extractor instance"""
    global _extractor_instance

    if _extractor_instance is None:
        if db_config is None:
            from config import get_config
            config = get_config()
            db_config = config.get_postgresql_config()

        _extractor_instance = SmartKeywordExtractor(db_config)
        await _extractor_instance.init_cache()

    return _extractor_instance
