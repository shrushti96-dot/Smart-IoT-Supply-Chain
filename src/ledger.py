"""SQLite-backed supply-chain tracking and SHA-256 hash-chained audit ledger.

NOTE: Software prototype / simulator. Hardware solenoid locks and ESP32-CAM
reed switches are modeled in software without physical microcontroller hardware.
"""

import hashlib
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

STAGES = [
    "Farm Packing",
    "In Transit",
    "Quality Lab Inspection",
    "Retail / Shopkeeper",
    "Customer Verified",
]

ROLE_PERMISSIONS = {
    "Farmer": {"seal", "dispatch"},
    "Transporter": {"transit_update"},  # Cannot unlock solenoid seal
    "Lab Official": {"inspect_unlock", "reseal"},
    "Shopkeeper": {"retail_unlock"},
    "Customer": {"verify_qr"},
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def compute_block_hash(payload: Dict[str, Any], prev_hash: str) -> str:
    """Computes a deterministic SHA-256 hash chaining each custody event to prev_hash."""
    canonical = json.dumps({"prev_hash": prev_hash, "payload": payload}, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class SupplyChainLedger:
    """Manages smart fruit baskets, role-based lock transitions, and hash-chained events."""

    def __init__(self, db_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS baskets (
                    basket_id TEXT PRIMARY KEY,
                    qr_token TEXT UNIQUE NOT NULL,
                    farmer_id TEXT NOT NULL,
                    produce_type TEXT NOT NULL,
                    origin_farm TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    lock_state TEXT NOT NULL,
                    tamper_flag INTEGER NOT NULL DEFAULT 0,
                    temperature_c REAL NOT NULL,
                    humidity_pct REAL NOT NULL,
                    reward_points INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ledger_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    basket_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    lock_state TEXT NOT NULL,
                    location TEXT NOT NULL,
                    temperature_c REAL NOT NULL,
                    humidity_pct REAL NOT NULL,
                    notes TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                )
                """
            )

    def _append_event(
        self,
        conn: sqlite3.Connection,
        basket_id: str,
        actor_role: str,
        actor_id: str,
        action: str,
        stage: str,
        lock_state: str,
        location: str,
        temperature_c: float,
        humidity_pct: float,
        notes: str,
    ) -> str:
        cur = conn.execute(
            "SELECT event_hash FROM ledger_events WHERE basket_id = ? ORDER BY id DESC LIMIT 1",
            (basket_id,),
        )
        row = cur.fetchone()
        prev_hash = row["event_hash"] if row else "0" * 64
        ts = _utc_now()
        payload = {
            "basket_id": basket_id,
            "timestamp": ts,
            "actor_role": actor_role,
            "actor_id": actor_id,
            "action": action,
            "stage": stage,
            "lock_state": lock_state,
            "location": location,
            "temperature_c": round(float(temperature_c), 2),
            "humidity_pct": round(float(humidity_pct), 2),
            "notes": notes,
        }
        event_hash = compute_block_hash(payload, prev_hash)
        conn.execute(
            """
            INSERT INTO ledger_events (
                basket_id, timestamp, actor_role, actor_id, action, stage,
                lock_state, location, temperature_c, humidity_pct, notes,
                prev_hash, event_hash
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                basket_id,
                ts,
                actor_role,
                actor_id,
                action,
                stage,
                lock_state,
                location,
                payload["temperature_c"],
                payload["humidity_pct"],
                notes,
                prev_hash,
                event_hash,
            ),
        )
        return event_hash

    def create_basket(
        self,
        basket_id: str,
        farmer_id: str,
        produce_type: str,
        origin_farm: str,
        temperature_c: float = 14.2,
        humidity_pct: float = 82.0,
    ) -> Dict[str, Any]:
        """Registers and seals a new smart fruit basket at the farm."""
        qr_token = hashlib.sha256(f"{basket_id}:{farmer_id}:{produce_type}".encode("utf-8")).hexdigest()[:16].upper()
        now = _utc_now()
        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                INSERT INTO baskets (
                    basket_id, qr_token, farmer_id, produce_type, origin_farm,
                    stage, lock_state, tamper_flag, temperature_c, humidity_pct,
                    reward_points, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    basket_id,
                    f"QR-{qr_token}",
                    farmer_id,
                    produce_type,
                    origin_farm,
                    "Farm Packing",
                    "LOCKED (SIMULATED SOLENOID)",
                    0,
                    round(float(temperature_c), 2),
                    round(float(humidity_pct), 2),
                    10,
                    now,
                ),
            )
            self._append_event(
                conn,
                basket_id=basket_id,
                actor_role="Farmer",
                actor_id=farmer_id,
                action="SEAL_BASKET",
                stage="Farm Packing",
                lock_state="LOCKED (SIMULATED SOLENOID)",
                location=origin_farm,
                temperature_c=temperature_c,
                humidity_pct=humidity_pct,
                notes=f"Initial farm seal generated for {produce_type} (QR-{qr_token}).",
            )
        return self.get_basket(basket_id)

    def perform_action(
        self,
        basket_id: str,
        actor_role: str,
        actor_id: str,
        action: str,
        location: str,
        temperature_c: float,
        humidity_pct: float,
        notes: str = "",
    ) -> Tuple[bool, str]:
        """
        Executes a role-validated supply chain transition.
        Unauthorized lock/unlock attempts trigger a tamper alert and are logged.
        """
        basket = self.get_basket(basket_id)
        if not basket:
            return False, f"Basket '{basket_id}' not found."

        allowed = ROLE_PERMISSIONS.get(actor_role, set())
        if action not in allowed:
            # Unauthorized unlock attempt triggers simulated tamper flag
            with closing(self._connect()) as conn, conn:
                conn.execute(
                    "UPDATE baskets SET tamper_flag = 1, updated_at = ? WHERE basket_id = ?",
                    (_utc_now(), basket_id),
                )
                self._append_event(
                    conn,
                    basket_id=basket_id,
                    actor_role=actor_role,
                    actor_id=actor_id,
                    action="UNAUTHORIZED_ACCESS_ATTEMPT",
                    stage=basket["stage"],
                    lock_state="TAMPER ALERT",
                    location=location,
                    temperature_c=temperature_c,
                    humidity_pct=humidity_pct,
                    notes=f"Blocked unauthorized '{action}' attempt by role '{actor_role}'.",
                )
            return False, f"Access denied: role '{actor_role}' is not authorized to perform '{action}'. Tamper alert logged."

        new_stage = basket["stage"]
        new_lock = basket["lock_state"]
        reward_delta = 0

        if action == "dispatch":
            new_stage = "In Transit"
            new_lock = "LOCKED (SIMULATED SOLENOID)"
        elif action == "transit_update":
            new_stage = "In Transit"
        elif action == "inspect_unlock":
            new_stage = "Quality Lab Inspection"
            new_lock = "UNLOCKED (LAB INSPECTION)"
        elif action == "reseal":
            new_stage = "Quality Lab Inspection"
            new_lock = "LOCKED (SIMULATED SOLENOID)"
        elif action == "retail_unlock":
            new_stage = "Retail / Shopkeeper"
            new_lock = "UNLOCKED (RETAIL SALE)"
            reward_delta = 15
        elif action == "verify_qr":
            new_stage = "Customer Verified"
            reward_delta = 5

        with closing(self._connect()) as conn, conn:
            conn.execute(
                """
                UPDATE baskets
                SET stage = ?, lock_state = ?, temperature_c = ?, humidity_pct = ?,
                    reward_points = reward_points + ?, updated_at = ?
                WHERE basket_id = ?
                """,
                (
                    new_stage,
                    new_lock,
                    round(float(temperature_c), 2),
                    round(float(humidity_pct), 2),
                    reward_delta,
                    _utc_now(),
                    basket_id,
                ),
            )
            self._append_event(
                conn,
                basket_id=basket_id,
                actor_role=actor_role,
                actor_id=actor_id,
                action=action.upper(),
                stage=new_stage,
                lock_state=new_lock,
                location=location,
                temperature_c=temperature_c,
                humidity_pct=humidity_pct,
                notes=notes or f"Authorized '{action}' completed by {actor_role}.",
            )
        return True, f"Action '{action}' recorded cleanly for {basket_id}."

    def simulate_physical_tamper(self, basket_id: str, location: str, temperature_c: float, humidity_pct: float) -> None:
        """Simulates a physical enclosure breach detected by a reed/hall-effect sensor."""
        basket = self.get_basket(basket_id)
        if not basket:
            raise ValueError(f"Basket '{basket_id}' not found.")
        with closing(self._connect()) as conn, conn:
            conn.execute(
                "UPDATE baskets SET tamper_flag = 1, lock_state = 'TAMPER BREACH (SIMULATED)', updated_at = ? WHERE basket_id = ?",
                (_utc_now(), basket_id),
            )
            self._append_event(
                conn,
                basket_id=basket_id,
                actor_role="IoT Sensor Node (Simulated)",
                actor_id="SIM-ESP32-REED-01",
                action="PHYSICAL_TAMPER_BREACH",
                stage=basket["stage"],
                lock_state="TAMPER BREACH (SIMULATED)",
                location=location,
                temperature_c=temperature_c,
                humidity_pct=humidity_pct,
                notes="Simulated reed-switch enclosure open detected without valid QR unlock token.",
            )

    def get_basket(self, basket_id: str) -> Optional[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM baskets WHERE basket_id = ?", (basket_id,)).fetchone()
            return dict(row) if row else None

    def get_basket_by_qr(self, qr_token: str) -> Optional[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM baskets WHERE qr_token = ?", (qr_token.strip(),)).fetchone()
            return dict(row) if row else None

    def list_baskets(self) -> List[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute("SELECT * FROM baskets ORDER BY updated_at DESC").fetchall()
            return [dict(r) for r in rows]

    def get_events(self, basket_id: str) -> List[Dict[str, Any]]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM ledger_events WHERE basket_id = ? ORDER BY id ASC",
                (basket_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def verify_chain(self, basket_id: str) -> Tuple[bool, int]:
        """Verifies SHA-256 hash chaining across all custody events for basket_id."""
        events = self.get_events(basket_id)
        expected_prev = "0" * 64
        for ev in events:
            if ev["prev_hash"] != expected_prev:
                return False, ev["id"]
            payload = {
                "basket_id": ev["basket_id"],
                "timestamp": ev["timestamp"],
                "actor_role": ev["actor_role"],
                "actor_id": ev["actor_id"],
                "action": ev["action"],
                "stage": ev["stage"],
                "lock_state": ev["lock_state"],
                "location": ev["location"],
                "temperature_c": round(float(ev["temperature_c"]), 2),
                "humidity_pct": round(float(ev["humidity_pct"]), 2),
                "notes": ev["notes"],
            }
            if compute_block_hash(payload, expected_prev) != ev["event_hash"]:
                return False, ev["id"]
            expected_prev = ev["event_hash"]
        return True, len(events)
