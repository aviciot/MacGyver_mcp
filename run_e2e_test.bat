@echo off
echo ================================================================================
echo MacGyver MCP - END-TO-END INDEXING TEST
echo ================================================================================
echo.
echo This test will:
echo   1. Clear existing index from database
echo   2. Build fresh index from GitHub
echo   3. Test all indexing tools (status, search, read)
echo   4. Validate everything works
echo.
echo Estimated time: 30-60 seconds
echo.
pause

echo.
echo Starting test...
echo.

python tests\debug\test_e2e_indexing.py

echo.
echo ================================================================================
echo Test complete! Check results above.
echo ================================================================================
pause
