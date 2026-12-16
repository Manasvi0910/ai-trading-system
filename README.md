# AI-Powered Trading System

A proof-of-concept multi-agent AI system for a hedge fund trading desk. Instead of
one "black box" model shouting BUY/SELL, a team of specialized AI agents — each
with one job — analyzes a stock from multiple angles and hands off structured,
type-safe reports to a final Supervisor, producing a clear, auditable, and
compliant recommendation.

Built with [Streamlit](https://streamlit.io/) (dashboard), [PydanticAI](https://ai.pydantic.dev/)
(structured, validated agent outputs), OpenAI (GPT-4o-mini), [yfinance](https://pypi.org/project/yfinance/)
(real market data), and Pandas.

## The agents

| Agent | Job | Output type |
|---|---|---|
| **Market Analyst** | Fetches price data, computes Fibonacci retracement levels, assesses sentiment | `MarketAnalysis` |
| **Strategy Agent** | Technical analysis (RSI, moving averages) → BUY/SELL/HOLD signal | `StrategyReport` |
| **Regulatory Agent** | SEC Regulation M restricted-period check, audit trail of what was checked | `ComplianceCheck` |
| **Risk Manager** | Volatility, risk level (LOW/MEDIUM/HIGH), recommended position size | `RiskAssessment` |
| **Supervisor** | Synthesizes all four reports above into one final, auditable decision — overrides to HOLD if compliance fails | `SupervisorDecision` |
| **Trading Signal Agent** *(new)* | Enforces enum-typed output directly: `decision` must be a literal `TradingSignal` (BUY/SELL/HOLD), `risk_level` a literal `RiskLevel` (LOW/MEDIUM/HIGH) — no free text, no post-hoc parsing | `TradingDecision` |

Every agent's output is a validated Pydantic model, not raw text — PydanticAI
rejects any model response that doesn't conform to the schema, which is the whole
point: these are numbers a compliance officer can audit, not vibes.

## Requirements

- Python 3.11+
- An OpenAI (or Vocareum-routed OpenAI) API key

## Setup

```sh
cd project
python -m venv venv
source venv/bin/activate   # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

Configure your API key in `app/config.py` (paste it between the quotes on the
`OPENAI_API_KEY = ""` line), or set it as an environment variable instead
(recommended, so the key never ends up in a file you might commit):

```sh
export OPENAI_API_KEY="your-key-here"
```

If you're using a Vocareum-issued key (starts with `voc-`), it's automatically
routed through `https://openai.vocareum.com/v1` — no extra configuration needed.
To use a direct OpenAI key instead, also set:

```sh
export OPENAI_BASE_URL="https://api.openai.com/v1"
```

## Running the app

```sh
streamlit run app/main.py --server.port 5000 --server.address 0.0.0.0
```

Open the printed local URL (e.g. `http://localhost:5000`) in your browser.

## Using the dashboard

1. Type a ticker symbol (e.g. `AAPL`) and click **Load Symbol**.
2. Click each agent button in the sidebar in any order — **Market Analyst**,
   **Strategy Agent**, **Regulatory Agent**, **Risk Manager**, **Trading Signal
   Agent**.
3. Once Market Analyst, Strategy, Regulatory, and Risk Manager have all run, the
   **Supervisor** button unlocks — it needs every other agent's report to make its
   final call.
4. Check the **Reason View** tab for each agent's top factors, and the **Audit
   Trail** tab for the full CSV-logged history of every decision and compliance
   check.

## Data storage

By default, trading decisions and compliance checks are appended to CSV files in
`data_storage/` — works out of the box, no setup required.

### Optional: PostgreSQL upgrade (stand-out feature)

To switch to a real database instead of CSV files:

```sh
export STORAGE_BACKEND="postgres"
export DATABASE_URL="postgresql://user:password@localhost:5432/trading_db"
```

`app/tools/pydantic_storage_tools.get_storage()` picks the backend based on
`config.STORAGE_BACKEND` — agent code never needs to know which one is active.
`app/db/database.py`'s `Database` class creates its own schema (`trading_decisions`
and `compliance_audit` tables) on first connection.

## Project layout

```
app/
├── main.py                      — Streamlit dashboard, agent wiring, session state
├── config.py                    — API key, model, and storage configuration
├── agents/
│   └── pydantic_agents.py       — all six agents, their tools, and run_*() entry points
├── tools/
│   ├── pydantic_market_tools.py — yfinance-backed market data, Fibonacci, RSI, volatility, sentiment
│   └── pydantic_storage_tools.py— CSVStorage + get_storage() backend switch
├── models/
│   └── trading_models.py        — TradingSignal/RiskLevel enums + every agent's Pydantic output model
└── db/
    └── database.py              — optional PostgreSQL storage backend
data_storage/                    — CSV audit logs (gitignored; created on first run)
```

## Known limitation

The Regulatory Agent's Regulation M check is a heuristic proxy (an unusually
large trading-volume spike flags a symbol for manual review) rather than a real
SEC distribution-calendar feed, since no such feed is available in this POC's
budget/scope. This is clearly documented in the tool's docstring — a production
deployment would replace it with real offering-calendar data.
