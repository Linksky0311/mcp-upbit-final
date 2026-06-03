"""
Upbit MCP Server
업비트 공개 API를 MCP 도구(tool)로 노출하는 서버입니다.
클라이언트는 list_tools() / call_tool()로 이 도구들을 호출합니다.
"""

import json
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Upbit MCP Server")

UPBIT_BASE = "https://api.upbit.com/v1"
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "upbit-mcp-demo/1.0",
}


async def upbit_get(path: str, params: dict = None) -> dict | list:
    url = f"{UPBIT_BASE}{path}"
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, params=params, headers=HEADERS, timeout=10.0)
        resp.raise_for_status()
        return resp.json()


@mcp.tool()
async def get_coin_price(market: str = "KRW-BTC") -> str:
    """
    현재 코인 가격 및 시세 정보를 조회합니다.
    market: 마켓 코드 (예: KRW-BTC, KRW-ETH, KRW-XRP, KRW-SOL)
    반환: 현재가, 시가, 고가, 저가, 전일종가, 24h 변동률, 거래량, 거래대금
    """
    try:
        data = await upbit_get("/ticker", {"markets": market.upper()})
        if not data:
            return json.dumps({"error": f"마켓 '{market}' 데이터를 찾을 수 없습니다."}, ensure_ascii=False)
        t = data[0]
        result = {
            "market": t["market"],
            "현재가": t["trade_price"],
            "시가": t["opening_price"],
            "고가": t["high_price"],
            "저가": t["low_price"],
            "전일종가": t["prev_closing_price"],
            "변동률_24h(%)": round(t["signed_change_rate"] * 100, 2),
            "변동가_24h": t["signed_change_price"],
            "거래량_24h": round(t["acc_trade_volume_24h"], 4),
            "거래대금_24h": int(t["acc_trade_price_24h"]),
            "조회시각(UTC)": t["trade_date"] + " " + t["trade_time"],
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
async def get_orderbook(market: str = "KRW-BTC") -> str:
    """
    호가창(주문장) 데이터를 조회합니다.
    market: 마켓 코드 (예: KRW-BTC, KRW-ETH, KRW-XRP)
    반환: 매도/매수 호가 목록 (상위 10개), 총 매도/매수 물량
    """
    try:
        data = await upbit_get("/orderbook", {"markets": market.upper()})
        if not data:
            return json.dumps({"error": f"마켓 '{market}' 호가 데이터를 찾을 수 없습니다."}, ensure_ascii=False)
        ob = data[0]
        units = ob["orderbook_units"][:10]
        result = {
            "market": ob["market"],
            "총_매도_물량": round(ob["total_ask_size"], 6),
            "총_매수_물량": round(ob["total_bid_size"], 6),
            "호가_목록(상위10)": [
                {
                    "매도가": u["ask_price"],
                    "매도_수량": u["ask_size"],
                    "매수가": u["bid_price"],
                    "매수_수량": u["bid_size"],
                }
                for u in units
            ],
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
async def get_market_list(currency: str = "KRW") -> str:
    """
    업비트에서 거래 가능한 마켓(코인) 목록을 조회합니다.
    currency: 기준 통화 (KRW, BTC, USDT)
    반환: 마켓 코드, 한글명, 영문명 목록
    """
    try:
        data = await upbit_get("/market/all", {"isDetails": "false"})
        prefix = currency.upper() + "-"
        markets = [
            {
                "market": m["market"],
                "한글명": m["korean_name"],
                "영문명": m["english_name"],
            }
            for m in data
            if m["market"].startswith(prefix)
        ]
        return json.dumps({
            "기준통화": currency.upper(),
            "총_마켓수": len(markets),
            "마켓목록": markets,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
async def get_candles(market: str = "KRW-BTC", count: int = 7) -> str:
    """
    일봉 캔들 데이터를 조회합니다.
    market: 마켓 코드 (예: KRW-BTC, KRW-ETH)
    count: 조회할 일수 (1~200, 기본값 7)
    반환: 날짜별 시가/고가/저가/종가/거래량 데이터
    """
    try:
        count = max(1, min(count, 200))
        data = await upbit_get("/candles/days", {"market": market.upper(), "count": count})
        candles = [
            {
                "날짜(KST)": c["candle_date_time_kst"][:10],
                "시가": c["opening_price"],
                "고가": c["high_price"],
                "저가": c["low_price"],
                "종가": c["trade_price"],
                "거래량": round(c["candle_acc_trade_volume"], 6),
                "거래대금": int(c["candle_acc_trade_price"]),
            }
            for c in data
        ]
        return json.dumps({
            "market": market.upper(),
            "캔들수": len(candles),
            "일봉_데이터": candles,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
async def get_recent_trades(market: str = "KRW-BTC", count: int = 10) -> str:
    """
    최근 체결 내역을 조회합니다.
    market: 마켓 코드 (예: KRW-BTC, KRW-ETH, KRW-XRP)
    count: 조회할 체결 수 (1~500, 기본값 10)
    반환: 체결시각, 체결가격, 체결수량, 매수/매도 구분
    """
    try:
        count = max(1, min(count, 500))
        data = await upbit_get("/trades/ticks", {"market": market.upper(), "count": count})
        trades = [
            {
                "체결시각(UTC)": t["trade_date_utc"] + " " + t["trade_time_utc"],
                "체결가격": t["trade_price"],
                "체결수량": t["trade_volume"],
                "구분": "매수" if t["ask_bid"] == "BID" else "매도",
                "체결금액": int(t["trade_price"] * t["trade_volume"]),
            }
            for t in data
        ]
        return json.dumps({
            "market": market.upper(),
            "체결내역": trades,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
