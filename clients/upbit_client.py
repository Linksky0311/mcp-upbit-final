"""
Upbit MCP Client (CLI 데모)
MCP 서버에 연결하여 list_tools() / call_tool()을 호출하는 클라이언트입니다.

실행:
    uv run python clients/upbit_client.py
    uv run python clients/upbit_client.py --market KRW-ETH
    uv run python clients/upbit_client.py --verbose
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import sys
from pathlib import Path

# Windows 콘솔 UTF-8 출력 설정
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
SERVER_SCRIPT = str(ROOT / "servers" / "upbit_server.py")
DEFAULT_MARKET = "KRW-BTC"


@contextlib.contextmanager
def server_errlog(verbose: bool):
    """verbose 모드가 아니면 MCP/HTTP 내부 로그를 숨깁니다."""
    if verbose:
        yield sys.stderr
        return
    with open(os.devnull, "w", encoding="utf-8") as sink:
        yield sink


def fmt_num(n) -> str:
    if isinstance(n, (int, float)):
        return f"{n:,}"
    return str(n)


def line(title: str = "") -> str:
    width = 62
    if not title:
        return "─" * width
    label = f" {title} "
    return label + "─" * max(0, width - len(label))


async def run_demo(market: str = DEFAULT_MARKET, verbose: bool = False) -> None:
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[SERVER_SCRIPT],
        cwd=str(ROOT),
    )

    print()
    print("=" * 62)
    print("  Upbit MCP Demo - CLI Client")
    print(f"  기준 마켓: {market}")
    print("=" * 62)

    with server_errlog(verbose) as errlog:
        async with stdio_client(server_params, errlog=errlog) as (read, write):
            async with ClientSession(read, write) as session:

                # ── Step 1: Initialize ──────────────────────────────────
                print()
                print("[1/3] MCP 세션 초기화")
                await session.initialize()
                print("  ✓ 서버 연결 완료 (stdio transport)")

                # ── Step 2: Discover tools ──────────────────────────────
                print()
                print("[2/3] 도구 목록 조회 (list_tools)")
                tools_response = await session.list_tools()
                tools = tools_response.tools
                print(f"  ✓ {len(tools)}개의 도구 발견:")
                for t in tools:
                    print(f"    • {t.name}")
                    if verbose:
                        print(f"      └ {t.description}")

                # ── Step 3: Call tools ──────────────────────────────────
                print()
                print("[3/3] 도구 호출 (call_tool)")
                coin = market.split("-")[1]

                # 도구 1: 현재 가격
                print()
                print(f"  ┌─ get_coin_price(market='{market}')")
                result = await session.call_tool("get_coin_price", {"market": market})
                d = json.loads(result.content[0].text)
                if "error" not in d:
                    change = d["변동률_24h(%)"]
                    arrow = "▲" if change >= 0 else "▼"
                    print(f"  │  현재가    : {fmt_num(d['현재가'])} KRW")
                    print(f"  │  고가/저가 : {fmt_num(d['고가'])} / {fmt_num(d['저가'])}")
                    print(f"  │  24h 변동  : {arrow} {abs(change):.2f}%  ({fmt_num(d['변동가_24h'])} KRW)")
                    print(f"  └  거래대금  : {fmt_num(d['거래대금_24h'])} KRW")
                else:
                    print(f"  └  오류: {d['error']}")

                # 도구 2: 호가창
                print()
                print(f"  ┌─ get_orderbook(market='{market}')")
                result = await session.call_tool("get_orderbook", {"market": market})
                d = json.loads(result.content[0].text)
                if "error" not in d:
                    print(f"  │  총 매도 물량 : {d['총_매도_물량']} {coin}")
                    print(f"  │  총 매수 물량 : {d['총_매수_물량']} {coin}")
                    units = d["호가_목록(상위10)"]
                    if units:
                        best = units[0]
                        print(f"  │  최우선 매도가: {fmt_num(best['매도가'])} KRW  (수량: {best['매도_수량']})")
                        print(f"  └  최우선 매수가: {fmt_num(best['매수가'])} KRW  (수량: {best['매수_수량']})")
                else:
                    print(f"  └  오류: {d['error']}")

                # 도구 3: 마켓 목록
                print()
                print("  ┌─ get_market_list(currency='KRW')")
                result = await session.call_tool("get_market_list", {"currency": "KRW"})
                d = json.loads(result.content[0].text)
                if "error" not in d:
                    names = [m["market"] for m in d["마켓목록"][:6]]
                    print(f"  │  총 {d['총_마켓수']}개 마켓")
                    print(f"  └  상위 6개: {names}")
                else:
                    print(f"  └  오류: {d['error']}")

                # 도구 4: 일봉 캔들
                print()
                print(f"  ┌─ get_candles(market='{market}', count=5)")
                result = await session.call_tool("get_candles", {"market": market, "count": 5})
                d = json.loads(result.content[0].text)
                if "error" not in d:
                    print(f"  │  {market} 최근 {len(d['일봉_데이터'])}일 종가:")
                    for c in d["일봉_데이터"]:
                        print(f"  │    {c['날짜(KST)']}  종가: {fmt_num(c['종가'])} KRW")
                    print("  └  (캔들 데이터 조회 완료)")
                else:
                    print(f"  └  오류: {d['error']}")

                # 도구 5: 최근 체결
                print()
                print(f"  ┌─ get_recent_trades(market='{market}', count=5)")
                result = await session.call_tool("get_recent_trades", {"market": market, "count": 5})
                d = json.loads(result.content[0].text)
                if "error" not in d:
                    for t in d["체결내역"]:
                        label = "매수▲" if t["구분"] == "매수" else "매도▼"
                        print(f"  │  [{label}] {fmt_num(t['체결가격'])} KRW × {t['체결수량']}")
                    print("  └  (체결 내역 조회 완료)")
                else:
                    print(f"  └  오류: {d['error']}")

                print()
                print("=" * 62)
                print("  모든 도구 호출 완료!")
                print("=" * 62)
                print()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Upbit MCP CLI 데모 클라이언트",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--market",
        default=DEFAULT_MARKET,
        help="조회할 마켓 코드 (예: KRW-BTC, KRW-ETH, KRW-XRP)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="MCP/HTTP 내부 로그를 함께 표시합니다. 문제 해결 시에만 사용하세요.",
    )
    args = parser.parse_args()
    asyncio.run(run_demo(market=args.market.upper(), verbose=args.verbose))


if __name__ == "__main__":
    main()
