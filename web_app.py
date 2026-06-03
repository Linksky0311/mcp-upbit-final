"""
Upbit MCP Web Backend (Starlette)
브라우저 UI의 요청을 받아 MCP 클라이언트로서 MCP 서버를 호출합니다.

흐름:
  Browser → Starlette (MCP Client) → MCP Server → Upbit API → 결과 반환

실행:
    uv run python web_app.py
브라우저:
    http://127.0.0.1:8765
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
from pathlib import Path
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route
import uvicorn

ROOT = Path(__file__).parent
SERVER_SCRIPT = str(ROOT / "servers" / "upbit_server.py")


@contextlib.contextmanager
def quiet_server_logs():
    """웹 UI에서는 MCP/HTTP 내부 로그보다 사용자 결과가 중요하므로 stderr를 숨깁니다."""
    with open(os.devnull, "w", encoding="utf-8") as sink:
        yield sink


async def call_tool(tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
    """MCP 서버의 도구를 호출하고, 호출 메타데이터와 결과를 함께 반환합니다."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
        cwd=str(ROOT),
    )
    try:
        with quiet_server_logs() as errlog:
            async with stdio_client(server_params, errlog=errlog) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    tool_names = [t.name for t in tools.tools]
                    if tool_name not in tool_names:
                        return {
                            "ok": False,
                            "tool": tool_name,
                            "arguments": args,
                            "available_tools": tool_names,
                            "error": f"알 수 없는 도구: {tool_name}",
                        }
                    result = await session.call_tool(tool_name, args)
                    is_error = bool(
                        getattr(result, "isError", False)
                        or getattr(result, "is_error", False)
                    )
                    data = json.loads(result.content[0].text)
                    return {
                        "ok": not is_error,
                        "tool": tool_name,
                        "arguments": args,
                        "available_tools": tool_names,
                        "result": data,
                    }
    except Exception as e:
        return {
            "ok": False,
            "tool": tool_name,
            "arguments": args,
            "error": f"{type(e).__name__}: {e}",
        }


async def list_tools_from_server() -> list[dict]:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
        cwd=str(ROOT),
    )
    with quiet_server_logs() as errlog:
        async with stdio_client(server_params, errlog=errlog) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                response = await session.list_tools()
                return [
                    {
                        "name": t.name,
                        "description": t.description,
                        "parameters": (
                            t.inputSchema.get("properties", {}) if t.inputSchema else {}
                        ),
                    }
                    for t in response.tools
                ]


# ── API Endpoints ─────────────────────────────────────────────────────────────

async def api_tools(request: Request):
    try:
        tools = await list_tools_from_server()
        return JSONResponse({"ok": True, "tools": tools})
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)


async def api_price(request: Request):
    market = request.query_params.get("market", "KRW-BTC").upper()
    return JSONResponse(await call_tool("get_coin_price", {"market": market}))


async def api_orderbook(request: Request):
    market = request.query_params.get("market", "KRW-BTC").upper()
    return JSONResponse(await call_tool("get_orderbook", {"market": market}))


async def api_markets(request: Request):
    currency = request.query_params.get("currency", "KRW").upper()
    return JSONResponse(await call_tool("get_market_list", {"currency": currency}))


async def api_candles(request: Request):
    market = request.query_params.get("market", "KRW-BTC").upper()
    count = int(request.query_params.get("count", "7"))
    return JSONResponse(await call_tool("get_candles", {"market": market, "count": count}))


async def api_trades(request: Request):
    market = request.query_params.get("market", "KRW-BTC").upper()
    count = int(request.query_params.get("count", "10"))
    return JSONResponse(await call_tool("get_recent_trades", {"market": market, "count": count}))


async def index(request: Request):
    return FileResponse(str(ROOT / "web" / "index.html"))


# ── App ───────────────────────────────────────────────────────────────────────

app = Starlette(routes=[
    Route("/", index),
    Route("/api/tools", api_tools),
    Route("/api/price", api_price),
    Route("/api/orderbook", api_orderbook),
    Route("/api/markets", api_markets),
    Route("/api/candles", api_candles),
    Route("/api/trades", api_trades),
])

if __name__ == "__main__":
    print()
    print("=" * 50)
    print("  Upbit MCP Web Server")
    print("  http://127.0.0.1:8765")
    print("=" * 50)
    print()
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="warning")
