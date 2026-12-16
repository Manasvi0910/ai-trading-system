"""Pydantic models and enums shared by every agent in app/agents/pydantic_agents.py.

Using enums (TradingSignal, RiskLevel) as the *type* of a model field, rather than
a free-text string, is what lets PydanticAI enforce structured output: the model is
constrained to return one of the literal enum values, not arbitrary prose. That's
the core "type-safe AI" skill this project is built around.
"""

from enum import Enum
from typing import Dict, List

from pydantic import BaseModel, Field


class TradingSignal(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class MarketAnalysis(BaseModel):
    """Structured output of the Market Analyst Agent."""

    symbol: str
    current_price: float
    trend: str = Field(description="Short description of the recent price trend")
    sentiment: str = Field(description="Positive, Negative, or Neutral")
    fibonacci_summary: str = Field(description="Plain-language summary of the Fibonacci levels")
    key_factors: List[str] = Field(default_factory=list, description="Top factors driving this analysis")


class StrategyReport(BaseModel):
    """Structured output of the Strategy Agent."""

    symbol: str
    signal: TradingSignal
    rsi: float
    moving_average_signal: str = Field(description="'bullish' or 'bearish' based on moving average crossover")
    rationale: str
    key_factors: List[str] = Field(default_factory=list)


class ComplianceCheck(BaseModel):
    """Structured output of the Regulatory Agent."""

    symbol: str
    regulation_m_compliant: bool
    restricted_period: bool = Field(description="True if currently inside a Regulation M restricted period")
    notes: str
    checked_items: List[str] = Field(default_factory=list, description="Audit trail of individual checks performed")


class RiskAssessment(BaseModel):
    """Structured output of the Risk Manager Agent."""

    symbol: str
    risk_level: RiskLevel
    volatility_pct: float = Field(description="Annualized volatility, in percent")
    recommended_position_size_pct: float = Field(description="Recommended position size as % of portfolio")
    rationale: str
    key_factors: List[str] = Field(default_factory=list)


class SupervisorDecision(BaseModel):
    """Structured output of the Supervisor Agent, synthesizing every other agent's report."""

    symbol: str
    final_decision: TradingSignal
    risk_level: RiskLevel = Field(description="Echoes the Risk Manager's assessed risk level")
    confidence: float = Field(ge=0, le=1)
    summary: str
    contributing_factors: List[str] = Field(default_factory=list)


class TradingDecision(BaseModel):
    """Structured, enum-typed output for the new agent (Project Step 4).

    Both `decision` (a TradingSignal enum) and `risk_level` (a RiskLevel enum) are
    present regardless of which option (A or B) the new agent emphasizes in its
    prompt — PydanticAI validates the whole object, so the model must return a
    literal enum value for each field, never free text.
    """

    symbol: str
    decision: TradingSignal
    risk_level: RiskLevel
    confidence: float = Field(ge=0, le=1)
    reasoning: str
    key_factors: List[str] = Field(default_factory=list)
