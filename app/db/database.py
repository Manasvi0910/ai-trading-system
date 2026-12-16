"""PostgreSQL-backed storage (stand-out suggestion: "Manage data in PostgreSQL
database instead of .csv files").

Database exposes the same methods as CSVStorage (app/tools/pydantic_storage_tools.py)
so app/tools/pydantic_storage_tools.get_storage() can swap backends transparently
based on app/config.STORAGE_BACKEND, without any agent code needing to change.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import psycopg2
import psycopg2.extras


class Database:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self._init_schema()

    def _connect(self):
        return psycopg2.connect(self.database_url)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS trading_decisions (
                        id SERIAL PRIMARY KEY,
                        timestamp TIMESTAMPTZ NOT NULL,
                        symbol TEXT NOT NULL,
                        agent TEXT NOT NULL,
                        decision TEXT NOT NULL,
                        risk_level TEXT NOT NULL,
                        confidence DOUBLE PRECISION,
                        reasoning TEXT
                    )
                    """
                )
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS compliance_audit (
                        id SERIAL PRIMARY KEY,
                        timestamp TIMESTAMPTZ NOT NULL,
                        symbol TEXT NOT NULL,
                        compliant BOOLEAN NOT NULL,
                        notes TEXT
                    )
                    """
                )
            conn.commit()

    def save_trading_decision(
        self,
        symbol: str,
        decision: str,
        risk_level: str,
        confidence: float,
        reasoning: str,
        agent_name: str = "unknown",
    ) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """INSERT INTO trading_decisions
                       (timestamp, symbol, agent, decision, risk_level, confidence, reasoning)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (ts, symbol, agent_name, decision, risk_level, confidence, reasoning),
                )
            conn.commit()
        return {
            "timestamp": ts.isoformat(),
            "symbol": symbol,
            "agent": agent_name,
            "decision": decision,
            "risk_level": risk_level,
            "confidence": confidence,
            "reasoning": reasoning,
        }

    def save_compliance_log(self, symbol: str, compliant: bool, notes: str) -> Dict[str, Any]:
        ts = datetime.now(timezone.utc)
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO compliance_audit (timestamp, symbol, compliant, notes) VALUES (%s, %s, %s, %s)",
                    (ts, symbol, compliant, notes),
                )
            conn.commit()
        return {"timestamp": ts.isoformat(), "symbol": symbol, "compliant": compliant, "notes": notes}

    def get_trading_history(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                if symbol:
                    cur.execute(
                        "SELECT * FROM trading_decisions WHERE symbol = %s ORDER BY timestamp", (symbol,)
                    )
                else:
                    cur.execute("SELECT * FROM trading_decisions ORDER BY timestamp")
                return [dict(row) for row in cur.fetchall()]
