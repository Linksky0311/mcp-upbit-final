@echo off
chcp 65001 > nul
set PYTHONIOENCODING=utf-8
echo.
echo ============================================================
echo   Upbit MCP Demo - CLI Client
echo   MCP Server ↔ MCP Client ↔ Upbit API
echo ============================================================
echo.
uv run python clients\upbit_client.py %*
echo.
pause
