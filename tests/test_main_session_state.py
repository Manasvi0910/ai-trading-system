"""Tests for the "Load Symbol" session-state handling in app/main.py.

Uses Streamlit's AppTest framework to run the dashboard script headlessly and
simulate real widget interactions (typing into the ticker field, clicking
buttons), asserting on the resulting st.session_state — no browser, no OpenAI
calls (agent buttons are never clicked in these tests, only Load Symbol).

Regression coverage for a reviewer-reported bug: submitting a blank/whitespace
ticker through "Load Symbol" used to set st.session_state.symbol to "", and the
agent buttons then used that empty value directly.
"""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app", "main.py")


def _run_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run()
    return at


def test_default_symbol_is_set_and_agent_buttons_enabled():
    at = _run_app()
    assert at.session_state["symbol"] == "AAPL"
    assert not at.button(key="market_analyst_btn").disabled


def test_blank_load_symbol_is_rejected_and_state_is_retained():
    at = _run_app()

    # Simulate the reviewer's reproduction: clear the ticker field to
    # whitespace, then click Load Symbol.
    at.text_input(key="symbol_input").set_value("   ")
    at.button(key="load_symbol_btn").click().run()

    # The active symbol must NOT become blank — the last valid value (the
    # default "AAPL") is retained.
    assert at.session_state["symbol"] == "AAPL"
    assert at.session_state["symbol"] != ""

    # A clear validation error should be shown.
    assert any("blank" in err.value.lower() or "symbol" in err.value.lower() for err in at.error)

    # Agent buttons must still be enabled (symbol is still valid) — but the
    # key defense-in-depth property is that they'd be disabled if the symbol
    # were ever blank, which the next test checks indirectly via has_symbol.
    assert not at.button(key="market_analyst_btn").disabled


def test_valid_load_symbol_updates_state_and_resets_reports():
    at = _run_app()

    # Seed some prior reports directly, simulating earlier agent runs.
    at.session_state["market_report"] = object()
    at.session_state["supervisor_decision"] = object()
    at.run()

    at.text_input(key="symbol_input").set_value("  tsla  ")
    at.button(key="load_symbol_btn").click().run()

    assert at.session_state["symbol"] == "TSLA"
    assert at.session_state["market_report"] is None
    assert at.session_state["supervisor_decision"] is None
    assert not at.button(key="market_analyst_btn").disabled


def test_whitespace_only_symbol_cannot_reach_an_agent():
    """Defense-in-depth: even if session_state.symbol were somehow blank, the
    agent buttons must be disabled, not just rely on Load Symbol's validation.
    """
    at = _run_app()
    at.session_state["symbol"] = ""
    at.run()

    assert at.button(key="market_analyst_btn").disabled
    assert at.button(key="strategy_agent_btn").disabled
    assert at.button(key="regulatory_agent_btn").disabled
    assert at.button(key="risk_manager_btn").disabled
    assert at.button(key="trading_signal_agent_btn").disabled
    assert at.button(key="supervisor_btn").disabled
