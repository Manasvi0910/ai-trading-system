"""Defines every AI agent in the system using PydanticAI.

Each agent is a specialist with exactly one job, a narrow system prompt, a small
set of tools (plain Python functions it can call to ground its answer in real
data), and a Pydantic `output_type` that PydanticAI validates the model's
response against — so every agent returns a structured, type-safe object, never
raw unpredictable text.

Agents:
    market_agent        — Market Analyst: price data, Fibonacci levels, sentiment.
    strategy_agent       — Strategy: RSI/moving-average technical signal (BUY/SELL/HOLD).
    regulatory_agent     — Regulatory: SEC Regulation M compliance + audit trail.
    risk_manager_agent   — Risk Manager: volatility, position sizing, risk level.
    supervisor_agent     — Supervisor: synthesizes all four reports into one final,
                            auditable decision. Cannot run until the others have.
    trading_signal_agent — New agent (project Step 4, Option A): enum-enforced
                            TradingDecision output (TradingSignal + RiskLevel).
"""

from typing import Any, Dict

import yfinance as yf
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app import config
from app.models.trading_models import (
    ComplianceCheck,
    MarketAnalysis,
    RiskAssessment,
    RiskLevel,
    StrategyReport,
    SupervisorDecision,
    TradingDecision,
    TradingSignal,
)
from app.tools.pydantic_market_tools import (
    analyze_patterns,
    calculate_fibonacci_levels,
    calculate_volatility,
    get_sentiment_analysis,
    get_stock_data,
)
from app.tools.pydantic_storage_tools import get_storage

storage = get_storage()


def _build_model() -> OpenAIChatModel:
    """Builds the shared OpenAI-compatible model, routed through Vocareum's proxy
    when a Vocareum key (starts with "voc-") is configured, or directly to OpenAI
    otherwise.

    The underlying OpenAI SDK client validates that an api_key is a non-empty
    string *at construction time*, before any network call is made. If no real
    key is configured yet, we still need this module to import successfully (so
    the app can start and show main.py's "no API key configured" warning,
    rather than crashing before that warning ever renders) — so we pass a
    harmless placeholder here. An actual agent run with no real key will still
    fail with a clear authentication error from the API, which the UI's
    try/except blocks already surface via st.error(...).
    """
    api_key = config.OPENAI_API_KEY or "not-configured"
    provider = OpenAIProvider(base_url=config.OPENAI_BASE_URL, api_key=api_key)
    return OpenAIChatModel(config.OPENAI_MODEL, provider=provider)


_model = _build_model()

# =============================================================================
# Market Analyst Agent
# =============================================================================
market_agent = Agent(
    _model,
    output_type=MarketAnalysis,
    system_prompt=(
        "You are a Market Analyst at a hedge fund. For the given stock symbol, use "
        "your tools to fetch real market data, compute Fibonacci retracement levels, "
        "and assess sentiment. Summarize the trend and Fibonacci levels in plain "
        "language, and list the top factors driving your analysis. Always call your "
        "tools before answering — never guess at prices."
    ),
)


@market_agent.tool_plain
def get_market_data(symbol: str) -> Dict[str, Any]:
    """Fetch current price, moving averages, and recent performance for a stock symbol."""
    return get_stock_data(symbol)


@market_agent.tool_plain
def get_fibonacci_analysis(symbol: str) -> Dict[str, Any]:
    """Calculate Fibonacci retracement levels for a stock symbol."""
    # TODO (Step 2 — completed): call calculate_fibonacci_levels and return the result.
    fib_data = calculate_fibonacci_levels(symbol)
    return fib_data


@market_agent.tool_plain
def get_sentiment(symbol: str) -> Dict[str, Any]:
    """Assess recent price-momentum-based sentiment for a stock symbol."""
    return get_sentiment_analysis(symbol)


def run_market_analyst(symbol: str) -> MarketAnalysis:
    result = market_agent.run_sync(
        f"Analyze {symbol}. Fetch its market data, Fibonacci levels, and sentiment, "
        "then summarize your findings."
    )
    return result.output


# =============================================================================
# Strategy Agent
# =============================================================================
strategy_agent = Agent(
    _model,
    output_type=StrategyReport,
    system_prompt=(
        "You are a Strategy Agent at a hedge fund. For the given stock symbol, use "
        "your tools to fetch market data and analyze technical patterns (RSI, moving "
        "averages). Based on that, generate a BUY, SELL, or HOLD signal with a clear "
        "rationale and the key factors behind it."
    ),
)


@strategy_agent.tool_plain
def get_market_data_for_strategy(symbol: str) -> Dict[str, Any]:
    """Fetch current price and moving averages for a stock symbol."""
    # TODO (Step 2 — completed): call get_stock_data and return the result.
    return get_stock_data(symbol)


@strategy_agent.tool_plain
def get_technical_patterns(symbol: str) -> Dict[str, Any]:
    """Analyze RSI and moving-average crossover patterns for a stock symbol."""
    return analyze_patterns(symbol)


def run_strategy_agent(symbol: str) -> StrategyReport:
    result = strategy_agent.run_sync(
        f"Develop a trading strategy for {symbol}. Use your tools to gather data and "
        "technical patterns, then produce a signal."
    )
    report = result.output
    storage.save_trading_decision(
        symbol,
        decision=report.signal.value,
        risk_level="N/A",
        confidence=0.0,
        reasoning=report.rationale,
        agent_name="strategy_agent",
    )
    return report


# =============================================================================
# Regulatory Agent
# =============================================================================
regulatory_agent = Agent(
    _model,
    output_type=ComplianceCheck,
    system_prompt=(
        "You are a Regulatory Compliance Agent at a hedge fund. For the given stock "
        "symbol, use your tool to check for SEC Regulation M restricted-period "
        "indicators (Regulation M restricts certain trading activity by underwriters "
        "and issuers around a securities distribution). List every check you "
        "performed in checked_items, for the audit trail, and state clearly whether "
        "the symbol is regulation_m_compliant."
    ),
)


@regulatory_agent.tool_plain
def check_regulation_m_indicators(symbol: str) -> Dict[str, Any]:
    """Heuristic Regulation M restricted-period proxy check.

    Without a live SEC offerings-calendar feed, this uses an unusually large
    trading-volume spike (> 2x the recent average) as a proxy signal worth
    flagging for manual compliance review — a real deployment would replace
    this with an actual distribution-calendar data source.
    """
    ticker = yf.Ticker(symbol)
    hist = ticker.history(period="1mo")
    if hist.empty:
        raise ValueError(f"No market data found for symbol '{symbol}'")

    avg_volume = float(hist["Volume"].mean())
    latest_volume = float(hist["Volume"].iloc[-1])
    volume_spike = avg_volume > 0 and latest_volume > (avg_volume * 2)

    return {
        "symbol": symbol,
        "avg_volume": int(avg_volume),
        "latest_volume": int(latest_volume),
        "volume_spike_detected": volume_spike,
        "restricted_period_flag": volume_spike,
    }


def run_regulatory_agent(symbol: str) -> ComplianceCheck:
    result = regulatory_agent.run_sync(
        f"Run a Regulation M compliance check for {symbol} using your tool, and "
        "produce an audit-ready compliance report."
    )
    report = result.output
    storage.save_compliance_log(symbol, report.regulation_m_compliant, report.notes)
    return report


# =============================================================================
# Risk Manager Agent
# =============================================================================
risk_manager_agent = Agent(
    _model,
    output_type=RiskAssessment,
    system_prompt=(
        "You are a Risk Manager at a hedge fund. For the given stock symbol, use your "
        "tools to assess volatility and current market data. Classify the risk as "
        "LOW, MEDIUM, or HIGH, and recommend a position size (as a percent of "
        "portfolio) appropriate to that risk level. Lower risk tolerance should mean "
        "a smaller recommended position size for HIGH-volatility names."
    ),
)


@risk_manager_agent.tool_plain
def get_volatility(symbol: str) -> Dict[str, Any]:
    """Calculate the annualized volatility (%) for a stock symbol."""
    return {"symbol": symbol, "annualized_volatility_pct": calculate_volatility(symbol)}


@risk_manager_agent.tool_plain
def get_market_data_for_risk(symbol: str) -> Dict[str, Any]:
    """Fetch current price and recent performance for a stock symbol."""
    return get_stock_data(symbol)


def run_risk_manager(symbol: str) -> RiskAssessment:
    result = risk_manager_agent.run_sync(
        f"Assess portfolio risk for {symbol}. Use your tools to gather volatility and "
        "market data, then classify the risk level and recommend a position size."
    )
    report = result.output
    storage.save_trading_decision(
        symbol,
        decision="N/A",
        risk_level=report.risk_level.value,
        confidence=0.0,
        reasoning=report.rationale,
        agent_name="risk_manager_agent",
    )
    return report


# =============================================================================
# Supervisor Agent
# =============================================================================
supervisor_agent = Agent(
    _model,
    output_type=SupervisorDecision,
    system_prompt=(
        "You are the Supervisor Agent at a hedge fund — the final decision-maker. "
        "You will be given structured reports from the Market Analyst, Strategy, "
        "Regulatory, and Risk Manager agents. Synthesize them into one final, "
        "auditable BUY/SELL/HOLD decision. If the compliance report shows the symbol "
        "is NOT regulation_m_compliant, you must return HOLD regardless of the other "
        "signals, and explain why in your summary. Always echo the Risk Manager's "
        "risk level in your own risk_level field. List the contributing factors from "
        "each agent's report that most influenced your decision."
    ),
)


def run_supervisor(
    symbol: str,
    market_report: MarketAnalysis,
    strategy_report: StrategyReport,
    compliance_report: ComplianceCheck,
    risk_report: RiskAssessment,
) -> SupervisorDecision:
    prompt = f"""Synthesize the following agent reports for {symbol} into one final decision.

MARKET ANALYSIS:
{market_report.model_dump_json(indent=2)}

STRATEGY REPORT:
{strategy_report.model_dump_json(indent=2)}

COMPLIANCE CHECK:
{compliance_report.model_dump_json(indent=2)}

RISK ASSESSMENT:
{risk_report.model_dump_json(indent=2)}
"""
    result = supervisor_agent.run_sync(prompt)
    decision = result.output
    storage.save_trading_decision(
        symbol,
        decision=decision.final_decision.value,
        risk_level=decision.risk_level.value,
        confidence=decision.confidence,
        reasoning=decision.summary,
        agent_name="supervisor_agent",
    )
    return decision


# =============================================================================
# Trading Signal Agent (new agent — project Step 4, Option A)
#
# Enforces enum-typed output via output_type=TradingDecision. The prompt
# explicitly requires literal TradingSignal (BUY/SELL/HOLD) and RiskLevel
# (LOW/MEDIUM/HIGH) enum values — PydanticAI validates the response against
# TradingDecision, rejecting anything that isn't one of those literals, so the
# model can never return free-text like "probably buy" instead.
# =============================================================================
trading_signal_agent = Agent(
    _model,
    output_type=TradingDecision,
    system_prompt=(
        "You are a Trading Signal Agent at a hedge fund. For the given stock symbol, "
        "use your tools to gather market data and technical patterns. You MUST set "
        "the `decision` field to exactly one of the TradingSignal enum literals: "
        "BUY, SELL, or HOLD — never a sentence, never a qualifier like 'maybe buy'. "
        "You MUST set `risk_level` to exactly one of the RiskLevel enum literals: "
        "LOW, MEDIUM, or HIGH, based on the volatility and pattern signals you "
        "observe. Provide a numeric confidence between 0 and 1, a short reasoning "
        "string, and the key factors that drove your decision."
    ),
)


@trading_signal_agent.tool_plain
def get_market_data_for_signal(symbol: str) -> Dict[str, Any]:
    """Fetch current price and moving averages for a stock symbol."""
    return get_stock_data(symbol)


@trading_signal_agent.tool_plain
def get_patterns_for_signal(symbol: str) -> Dict[str, Any]:
    """Analyze RSI and moving-average patterns for a stock symbol."""
    return analyze_patterns(symbol)


def run_trading_signal_agent(symbol: str) -> TradingDecision:
    result = trading_signal_agent.run_sync(
        f"Produce a type-safe trading decision for {symbol}. Use your tools to gather "
        "data, then set `decision` and `risk_level` to the required enum literals."
    )
    decision = result.output
    storage.save_trading_decision(
        symbol,
        decision=decision.decision.value,
        risk_level=decision.risk_level.value,
        confidence=decision.confidence,
        reasoning=decision.reasoning,
        agent_name="trading_signal_agent",
    )
    return decision
