@echo off
chcp 65001 > nul
echo.
echo ============================================================
echo   Upbit MCP Web Server
echo   http://127.0.0.1:8765
echo ============================================================
echo.
echo 브라우저에서 http://127.0.0.1:8765 를 열어주세요.
echo 종료하려면 Ctrl+C 를 누르세요.
echo.
uv run python web_app.py
