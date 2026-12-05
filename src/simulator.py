"""Simulated IoT sensor telemetry & seed-data helpers for Smart IoT Supply Chain."""

import random
from typing import Dict

from src.ledger import SupplyChainLedger


def simulate_cold_chain_reading(base_temp: float = 13.8, base_humidity: float = 83.0, seed: int = None) -> Dict[str, float]:
    """Generates simulated cold-chain temperature (°C) and humidity (%) readings."""
    rng = random.Random(seed)
    temp = round(max(4.0, min(32.0, base_temp + rng.uniform(-0.9, 1.1))), 2)
    hum = round(max(55.0, min(96.0, base_humidity + rng.uniform(-2.5, 2.5))), 2)
    return {"temperature_c": temp, "humidity_pct": hum}


def seed_demo_supply_chain(ledger: SupplyChainLedger) -> None:
    """Seeds sample organic produce baskets if the SQLite database is empty."""
    if ledger.list_baskets():
        return

    b1 = ledger.create_basket(
        basket_id="BSK-101",
        farmer_id="FRM-204",
        produce_type="Organic Alphonso Mangoes (12 kg)",
        origin_farm="Ratnagiri Orchard Cluster A",
        temperature_c=14.1,
        humidity_pct=81.5,
    )
    ledger.perform_action(
        b1["basket_id"],
        actor_role="Farmer",
        actor_id="FRM-204",
        action="dispatch",
        location="Ratnagiri Cold Hub",
        temperature_c=13.9,
        humidity_pct=82.0,
        notes="Dispatched via refrigerated carrier TRK-09.",
    )
    ledger.perform_action(
        b1["basket_id"],
        actor_role="Lab Official",
        actor_id="LAB-012",
        action="inspect_unlock",
        location="Pune Agri Quality Lab",
        temperature_c=13.5,
        humidity_pct=83.2,
        notes="Pesticide-free organic grade verified.",
    )
    ledger.perform_action(
        b1["basket_id"],
        actor_role="Lab Official",
        actor_id="LAB-012",
        action="reseal",
        location="Pune Agri Quality Lab",
        temperature_c=13.6,
        humidity_pct=83.0,
        notes="Basket resealed after QA clearance.",
    )

    b2 = ledger.create_basket(
        basket_id="BSK-102",
        farmer_id="FRM-311",
        produce_type="Organic Mahabaleshwar Strawberries (6 kg)",
        origin_farm="Satara Highland Farm",
        temperature_c=9.8,
        humidity_pct=86.4,
    )
    ledger.perform_action(
        b2["basket_id"],
        actor_role="Farmer",
        actor_id="FRM-311",
        action="dispatch",
        location="Satara Dispatch Gate",
        temperature_c=10.1,
        humidity_pct=86.0,
    )

    b3 = ledger.create_basket(
        basket_id="BSK-103",
        farmer_id="FRM-118",
        produce_type="Organic Nashik Grapes (10 kg)",
        origin_farm="Nashik Cooperative Vineyard",
        temperature_c=11.4,
        humidity_pct=84.0,
    )
    ledger.perform_action(
        b3["basket_id"],
        actor_role="Farmer",
        actor_id="FRM-118",
        action="dispatch",
        location="Nashik Highway Checkpoint",
        temperature_c=12.0,
        humidity_pct=83.5,
    )
    ledger.perform_action(
        b3["basket_id"],
        actor_role="Transporter",
        actor_id="TRN-402",
        action="retail_unlock",
        location="Transit Layover",
        temperature_c=18.7,
        humidity_pct=78.0,
    )
