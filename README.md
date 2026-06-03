# Upbit MCP Demo

업비트(Upbit) 거래소 데이터를 MCP(Model Context Protocol) 구조로 조회하는 데모 프로젝트입니다.  
MCP 서버가 업비트 공개 API를 **도구(Tool)** 로 노출하고, MCP 클라이언트가 `list_tools()` / `call_tool()` 로 이를 호출하는 흐름을 CLI와 웹 UI로 시연합니다.

---

## MCP란?

**MCP(Model Context Protocol)** 는 AI나 프로그램이 외부 기능(API, 로컬 코드)을 **표준화된 방식**으로 호출할 수 있도록 정의된 프로토콜입니다.

```
사용자 / 브라우저 / CLI
  ↓ 요청
MCP 클라이언트 (web_app.py 또는 upbit_client.py)
  ↓ list_tools() → 사용 가능한 도구 목록 조회
  ↓ call_tool()  → 특정 도구 호출
MCP 서버 (upbit_server.py)
  ↓ HTTP 요청
api.upbit.com (업비트 공개 API)
  ↓ JSON 응답
MCP 서버 → MCP 클라이언트 → 사용자
```

---

## 프로젝트 구조

```
기말 과제/
├── README.md               # 이 파일
├── pyproject.toml          # Python 의존성 (uv 관리)
├── run_demo.bat            # CLI 데모 실행 (Windows)
├── run_web.bat             # 웹 서버 실행 (Windows)
├── web_app.py              # Starlette 웹 백엔드 (MCP 클라이언트 역할)
├── servers/
│   └── upbit_server.py     # Upbit MCP 서버 — 5개 도구 노출
├── clients/
│   └── upbit_client.py     # CLI MCP 클라이언트 데모
└── web/
    └── index.html          # 브라우저 UI
```

---

## 노출된 MCP 도구 (5개)

MCP 서버(`upbit_server.py`)가 `@mcp.tool()` 데코레이터로 등록한 도구 목록입니다.  
클라이언트는 `list_tools()`로 이 목록을 발견하고, `call_tool()`로 호출합니다.

| 도구 | 파라미터 | 설명 |
|---|---|---|
| `get_coin_price` | `market` (예: `KRW-BTC`) | 현재가, 고/저가, 시가, 24h 변동률, 거래대금 |
| `get_orderbook` | `market` | 호가창 — 매도/매수 10단계 호가 및 물량 |
| `get_market_list` | `currency` (KRW·BTC·USDT) | 해당 통화로 거래 가능한 전체 마켓 목록 |
| `get_candles` | `market`, `count` (1~200) | 일봉 캔들 — 날짜별 시/고/저/종가, 거래량 |
| `get_recent_trades` | `market`, `count` (1~500) | 최근 체결 내역 — 체결가, 수량, 매수/매도 구분 |

---

## 요구 사항

- Python **3.11 이상**
- [`uv`](https://docs.astral.sh/uv/) 패키지 매니저
- 인터넷 연결 (업비트 공개 API 호출)

> 업비트 공개 API는 **API 키 없이** 사용 가능합니다.

---

## 설치

```powershell
cd "기말 과제"
uv sync
```

`uv sync`는 `pyproject.toml`을 읽어 가상환경(`.venv`)을 생성하고 의존성을 설치합니다.

설치되는 주요 패키지:

| 패키지 | 역할 |
|---|---|
| `mcp` | MCP 서버·클라이언트 프레임워크 |
| `httpx` | 업비트 API HTTP 요청 |
| `starlette` | 웹 백엔드 ASGI 프레임워크 |
| `uvicorn` | ASGI 웹 서버 |

---

## 실행 방법

### 1. CLI 데모

터미널에서 MCP 클라이언트가 서버에 연결해 도구를 발견하고 호출하는 전체 흐름을 출력합니다.

```powershell
# 기본 실행 (KRW-BTC)
uv run python clients\upbit_client.py

# 다른 마켓 지정
uv run python clients\upbit_client.py --market KRW-ETH
uv run python clients\upbit_client.py --market KRW-XRP

# MCP/HTTP 내부 로그 함께 표시
uv run python clients\upbit_client.py --verbose

# 또는 bat 파일로 실행
run_demo.bat
```

**출력 예시:**

```
==============================================================
  Upbit MCP Demo - CLI Client
  기준 마켓: KRW-BTC
==============================================================

[1/3] MCP 세션 초기화
  ✓ 서버 연결 완료 (stdio transport)

[2/3] 도구 목록 조회 (list_tools)
  ✓ 5개의 도구 발견:
    • get_coin_price
    • get_orderbook
    • get_market_list
    • get_candles
    • get_recent_trades

[3/3] 도구 호출 (call_tool)

  ┌─ get_coin_price(market='KRW-BTC')
  │  현재가    : 98,917,000 KRW
  │  고가/저가 : 99,460,000 / 98,516,000
  │  24h 변동  : ▲ 0.16%  (157,000 KRW)
  └  거래대금  : 380,125,339,309 KRW

  ┌─ get_orderbook(market='KRW-BTC')
  │  총 매도 물량 : 4.043024 BTC
  │  총 매수 물량 : 2.439262 BTC
  │  최우선 매도가: 98,762,000 KRW  (수량: 0.25360694)
  └  최우선 매수가: 98,761,000 KRW  (수량: 0.14034436)
  ...
```

### 2. 웹 UI

브라우저에서 각 기능을 탭으로 탐색할 수 있는 인터페이스입니다.  
웹 백엔드(`web_app.py`)가 MCP 클라이언트 역할을 하여 서버를 호출합니다.

```powershell
# 서버 시작
uv run python web_app.py

# 또는
run_web.bat
```

브라우저에서 접속:

```
http://127.0.0.1:8765
```

#### 웹 UI 탭 기능

| 탭 | 호출 도구 | 기능 |
|---|---|---|
| **도구 목록** | `list_tools()` | MCP 서버가 제공하는 도구 목록 표시 |
| **가격 조회** | `get_coin_price` | 코인 현재가·변동률·거래대금 카드 표시 |
| **호가창** | `get_orderbook` | 매도/매수 10단계 호가 테이블 |
| **캔들** | `get_candles` | 일봉 시/고/저/종가 테이블 (7·14·30일) |
| **체결 내역** | `get_recent_trades` | 최근 실시간 체결 목록 |
| **마켓 목록** | `get_market_list` | KRW·BTC·USDT 전체 마켓 칩 목록 |

> 각 탭의 결과 상단에는 **MCP 메타데이터 박스**가 표시됩니다.  
> 어떤 도구를 어떤 인수로 호출했는지, 사용 가능한 전체 도구 목록이 무엇인지 확인할 수 있습니다.

---

## 사용 가능한 마켓 코드

업비트 마켓 코드는 `{기준통화}-{코인심볼}` 형식입니다.

| 코인 | 마켓 코드 |
|---|---|
| 비트코인 | `KRW-BTC` |
| 이더리움 | `KRW-ETH` |
| 리플 | `KRW-XRP` |
| 솔라나 | `KRW-SOL` |
| 도지코인 | `KRW-DOGE` |
| 에이다 | `KRW-ADA` |

전체 마켓 목록은 웹 UI **마켓 목록** 탭 또는 CLI에서 확인할 수 있습니다.

---

## 문제 해결

### 포트 8765가 이미 사용 중인 경우

```powershell
# 사용 중인 프로세스 확인
netstat -ano | findstr :8765

# 다른 포트로 실행
uv run uvicorn web_app:app --host 127.0.0.1 --port 8766
```

### 한글이 깨지는 경우 (Windows)

CLI 실행 시 다음 환경변수를 설정하세요.

```powershell
$env:PYTHONIOENCODING = "utf-8"
uv run python clients\upbit_client.py
```

`run_demo.bat`을 사용하면 자동으로 설정됩니다.

### 업비트 API 오류

업비트 공개 API는 분당 요청 횟수 제한이 있습니다. 오류 발생 시 잠시 후 다시 시도하세요.  
API 상태는 [업비트 공지](https://upbit.com/service_center/notice) 에서 확인할 수 있습니다.

### 구문 오류 확인

```powershell
uv run python -m py_compile servers\upbit_server.py clients\upbit_client.py web_app.py
```

---

## 기술 스택

- **MCP 서버**: `mcp.server.fastmcp.FastMCP` — `@mcp.tool()` 데코레이터로 도구 등록
- **MCP 클라이언트**: `mcp.ClientSession` + `stdio_client` — stdio transport 사용
- **웹 백엔드**: Starlette + uvicorn
- **HTTP 클라이언트**: httpx (비동기)
- **외부 API**: [업비트 공개 REST API v1](https://docs.upbit.com/reference)
