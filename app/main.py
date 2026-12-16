"""Streamlit dashboard for the AI-Powered Trading System.

Five specialist agents (Market Analyst, Strategy, Regulatory, Risk Manager,
Supervisor) plus a new enum-enforcing Trading Signal Agent collaborate here.
Each agent's button reads the active ticker symbol from st.session_state,
calls its agent, and stores the structured (Pydantic) result back into
st.session_state so later agents — especially the Supervisor, which needs
every other report — can use it.
"""

import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config  # noqa: E402
from app.agents.pydantic_agents import (  # noqa: E402
    run_market_analyst,
    run_regulatory_agent,
    run_risk_manager,
    run_strategy_agent,
    run_supervisor,
    run_trading_signal_agent,
)

st.set_page_config(page_title="AI Trading System", page_icon="📈", layout="wide")

# =============================================================================
# Session state
# =============================================================================
if "symbol" not in st.session_state:
    st.session_state.symbol = "AAPL"

for _key in (
    "market_report",
    "strategy_report",
    "compliance_report",
    "risk_report",
    "supervisor_decision",
    "trading_signal_decision",
):
    if _key not in st.session_state:
        st.session_state[_key] = None

st.title("📈 AI-Powered Trading System")
st.caption(
    "A team of specialized AI agents analyzes a stock from multiple angles and "
    "presents a clear, auditable, and compliant recommendation."
)

if not config.OPENAI_API_KEY:
    st.warning(
        "No OPENAI_API_KEY configured. Set it in `app/config.py` or the "
        "`OPENAI_API_KEY` environment variable before running any agent."
    )

# =============================================================================
# Sidebar: symbol input + agent controls
# =============================================================================
with st.sidebar:
    st.header("Controls")
    symbol_input = st.text_input("Stock Symbol", value=st.session_state.symbol, key="symbol_input")
    if st.button("Load Symbol", width="stretch", key="load_symbol_btn"):
        normalized_symbol = symbol_input.strip().upper()
        if not normalized_symbol:
            st.error("Please enter a stock symbol before loading — the ticker field can't be blank.")
        else:
            st.session_state.symbol = normalized_symbol
            for _key in (
                "market_report",
                "strategy_report",
                "compliance_report",
                "risk_report",
                "supervisor_decision",
                "trading_signal_decision",
            ):
                st.session_state[_key] = None
            st.rerun()

    st.caption(f"Active symbol: **{st.session_state.symbol}**")
    st.divider()

    st.subheader("Run Agents")

    has_symbol = bool(st.session_state.symbol)
    no_symbol_help = None if has_symbol else "Load a stock symbol first."

    if st.button("🔍 Market Analyst", width="stretch", disabled=not has_symbol, help=no_symbol_help, key="market_analyst_btn"):
        with st.spinner("Market Analyst is researching..."):
            try:
                st.session_state.market_report = run_market_analyst(st.session_state.symbol)
            except Exception as exc:  # noqa: BLE001
                st.session_state.market_report = None
                st.error(f"Market Analyst failed: {exc}")

    if st.button("📊 Strategy Agent", width="stretch", disabled=not has_symbol, help=no_symbol_help, key="strategy_agent_btn"):
        with st.spinner("Strategy Agent is forming a view..."):
            try:
                st.session_state.strategy_report = run_strategy_agent(st.session_state.symbol)
            except Exception as exc:  # noqa: BLE001
                st.session_state.strategy_report = None
                st.error(f"Strategy Agent failed: {exc}")

    if st.button("⚖️ Regulatory Agent", width="stretch", disabled=not has_symbol, help=no_symbol_help, key="regulatory_agent_btn"):
        with st.spinner("Regulatory Agent is checking compliance..."):
            try:
                result = run_regulatory_agent(st.session_state.symbol)
                st.session_state.compliance_report = result
            except Exception as exc:  # noqa: BLE001
                st.session_state.compliance_report = None
                st.error(f"Regulatory Agent failed: {exc}")

    if st.button("🛡️ Risk Manager", width="stretch", disabled=not has_symbol, help=no_symbol_help, key="risk_manager_btn"):
        with st.spinner("Risk Manager is assessing exposure..."):
            try:
                st.session_state.risk_report = run_risk_manager(st.session_state.symbol)
            except Exception as exc:  # noqa: BLE001
                st.session_state.risk_report = None
                st.error(f"Risk Manager failed: {exc}")

    if st.button("🎯 Trading Signal Agent", width="stretch", disabled=not has_symbol, help=no_symbol_help, key="trading_signal_agent_btn"):
        with st.spinner("Trading Signal Agent is deciding..."):
            try:
                st.session_state.trading_signal_decision = run_trading_signal_agent(st.session_state.symbol)
            except Exception as exc:  # noqa: BLE001
                st.session_state.trading_signal_decision = None
                st.error(f"Trading Signal Agent failed: {exc}")

    st.divider()
    all_reports_ready = all(
        st.session_state[k] is not None
        for k in ("market_report", "strategy_report", "compliance_report", "risk_report")
    )
    supervisor_disabled = not has_symbol or not all_reports_ready
    if not has_symbol:
        supervisor_help = no_symbol_help
    elif not all_reports_ready:
        supervisor_help = "Run Market Analyst, Strategy, Regulatory, and Risk Manager first."
    else:
        supervisor_help = None
    supervisor_clicked = st.button(
        "👔 Supervisor (final decision)",
        width="stretch",
        disabled=supervisor_disabled,
        help=supervisor_help,
        key="supervisor_btn",
    )
    if not all_reports_ready:
        st.caption("⏳ Supervisor needs all four reports above before it can run.")
    if supervisor_clicked:
        with st.spinner("Supervisor is making the final call..."):
            try:
                st.session_state.supervisor_decision = run_supervisor(
                    st.session_state.symbol,
                    st.session_state.market_report,
                    st.session_state.strategy_report,
                    st.session_state.compliance_report,
                    st.session_state.risk_report,
                )
            except Exception as exc:  # noqa: BLE001
                st.session_state.supervisor_decision = None
                st.error(f"Supervisor failed: {exc}")

# =============================================================================
# Main area
# =============================================================================
tab_dashboard, tab_reasons, tab_audit = st.tabs(["Agent Reports", "Reason View", "Audit Trail"])

with tab_dashboard:
    if st.session_state.supervisor_decision:
        d = st.session_state.supervisor_decision
        color = {"BUY": "green", "SELL": "red", "HOLD": "orange"}[d.final_decision.value]
        st.subheader("👔 Supervisor's Final Decision")
        st.markdown(f"### :{color}[{d.final_decision.value}] — {st.session_state.symbol}")
        st.write(f"**Risk level:** {d.risk_level.value}  |  **Confidence:** {d.confidence:.0%}")
        st.write(d.summary)
        st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("🔍 Market Analyst")
        m = st.session_state.market_report
        if m:
            st.metric("Current Price", f"${m.current_price}")
            st.write(f"**Trend:** {m.trend}")
            st.write(f"**Sentiment:** {m.sentiment}")
            st.write(f"**Fibonacci:** {m.fibonacci_summary}")
        else:
            st.info("Not run yet.")

        st.subheader("⚖️ Regulatory Agent")
        c = st.session_state.compliance_report
        if c:
            icon = "✅" if c.regulation_m_compliant else "❌"
            st.write(f"{icon} **Reg M compliant:** {c.regulation_m_compliant}")
            st.write(f"**Restricted period:** {c.restricted_period}")
            st.write(c.notes)
            with st.expander("Checked items (audit trail)"):
                for item in c.checked_items:
                    st.write(f"- {item}")
        else:
            st.info("Not run yet.")

    with col2:
        st.subheader("📊 Strategy Agent")
        s = st.session_state.strategy_report
        if s:
            st.write(f"**Signal:** {s.signal.value}")
            st.write(f"**RSI:** {s.rsi}  |  **MA signal:** {s.moving_average_signal}")
            st.write(s.rationale)
        else:
            st.info("Not run yet.")

        st.subheader("🛡️ Risk Manager")
        r = st.session_state.risk_report
        if r:
            st.write(f"**Risk level:** {r.risk_level.value}")
            st.write(f"**Volatility:** {r.volatility_pct}%  |  **Position size:** {r.recommended_position_size_pct}%")
            st.write(r.rationale)
        else:
            st.info("Not run yet.")

    st.divider()
    st.subheader("🎯 Trading Signal Agent (type-safe enum output)")
    t = st.session_state.trading_signal_decision
    if t:
        colA, colB, colC = st.columns(3)
        colA.metric("Decision", t.decision.value)
        colB.metric("Risk Level", t.risk_level.value)
        colC.metric("Confidence", f"{t.confidence:.0%}")
        st.write(t.reasoning)
        st.caption(f"Python types — decision: {type(t.decision).__name__}, risk_level: {type(t.risk_level).__name__}")
    else:
        st.info("Not run yet.")

with tab_reasons:
    st.subheader("Top factors behind each agent's output")
    agents_with_factors = [
        ("Market Analyst", st.session_state.market_report),
        ("Strategy Agent", st.session_state.strategy_report),
        ("Risk Manager", st.session_state.risk_report),
        ("Supervisor", st.session_state.supervisor_decision),
        ("Trading Signal Agent", st.session_state.trading_signal_decision),
    ]
    any_shown = False
    for name, report in agents_with_factors:
        factors = getattr(report, "key_factors", None) or getattr(report, "contributing_factors", None)
        if report and factors:
            any_shown = True
            st.markdown(f"**{name}**")
            for factor in factors[:3]:
                st.write(f"- {factor}")
    if not any_shown:
        st.info("Run some agents to see their top factors here.")

with tab_audit:
    st.subheader("Trading Decisions Audit Log")
    decisions_path = os.path.join(config.DATA_STORAGE_DIR, "trading_decisions.csv")
    if os.path.exists(decisions_path):
        st.dataframe(pd.read_csv(decisions_path), width="stretch")
    else:
        st.info("No trading decisions logged yet.")

    st.subheader("Compliance Audit Log")
    compliance_path = os.path.join(config.DATA_STORAGE_DIR, "compliance_audit.csv")
    if os.path.exists(compliance_path):
        st.dataframe(pd.read_csv(compliance_path), width="stretch")
    else:
        st.info("No compliance checks logged yet.")
