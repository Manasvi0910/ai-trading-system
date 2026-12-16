"""Storage for trading decisions and compliance audit logs.

Default storage is CSV (works out of the box, no setup needed). Setting
config.STORAGE_BACKEND to "postgres" (with DATABASE_URL configured) swaps in the
Database class from app/db/database.py instead — the stand-out suggestion to
"manage data in PostgreSQL instead of .csv files". Callers always go through
get_storage(), so agent code never needs to know which backend is active.
"""

import csv
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app import config


class CSVStorage:
    """Default storage backend: appends records to CSV files in data_storage/."""

    def __init__(self, data_dir: Optional[str] = None):
        self.data_dir = data_dir or config.DATA_STORAGE_DIR
        os.makedirs(self.data_dir, exist_ok=True)

    def _append_row(self, filename: str, row: Dict[str, Any]) -> None:
        path = os.path.join(self.data_dir, filename)
        file_exists = os.path.exists(path)
        with open(path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(row.keys()))
            if not file_exists:
                writer.writeheader()
            writer.writerow(row)

    def save_trading_decision(
        self,
        symbol: str,
        decision: str,
        risk_level: str,
        confidence: float,
        reasoning: str,
        agent_name: str = "unknown",
    ) -> Dict[str, Any]:
        row = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "symbol": symbol,
            "agent": agent_name,
            "decision": decision,
            "risk_level": risk_level,
            "confidence": confidence,
            "reasoning": reasoning,
        }
        self._append_row("trading_decisions.csv", row)
        return row

    def save_compliance_log(self, symbol: str, compliant: bool, notes: str) -> Dict[str, Any]:
        row = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "symbol": symbol,
            "compliant": compliant,
            "notes": notes,
        }
        self._append_row("compliance_audit.csv", row)
        return row

    def get_trading_history(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        import pandas as pd

        path = os.path.join(self.data_dir, "trading_decisions.csv")
        if not os.path.exists(path):
            return []
        df = pd.read_csv(path)
        if symbol:
            df = df[df["symbol"] == symbol]
        return df.to_dict("records")


def get_storage():
    """Returns the active storage backend based on config.STORAGE_BACKEND.

    Stand-out upgrade: set STORAGE_BACKEND=postgres and DATABASE_URL in
    app/config.py (or via environment variables) to switch from CSV files to a
    real PostgreSQL database, using app/db/database.py's Database class.
    """
    if config.STORAGE_BACKEND == "postgres" and config.DATABASE_URL:
        from app.db.database import Database

        return Database(config.DATABASE_URL)
    return CSVStorage()
