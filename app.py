"""Smart IoT Supply Chain — Software Prototype & Simulated Hardware Dashboard."""

import os

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ledger import ROLE_PERMISSIONS, SupplyChainLedger
from src.qr_utils import render_qr_verification_svg
from src.simulator import seed_demo_supply_chain, simulate_cold_chain_reading

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(ROOT_DIR, "data", "supply_chain_sim.db")

st.set_page_config(
    page_title="Smart IoT Supply Chain — Prototype & Simulator",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .stApp { background-color: #0b1120; color: #e2e8f0; }
        .iot-banner {
            background: linear-gradient(135deg, #064e3b 0%, #0f172a 100%);
            border: 1px solid #10b981;
            border-radius: 8px;
            padding: 1rem 1.4rem;
            margin-bottom: 0.9rem;
        }
        .sim-notice {
            background: rgba(245, 158, 11, 0.14);
            border: 1px solid #f59e0b;
            border-radius: 6px;
            padding: 0.55rem 0.9rem;
            font-size: 0.84rem;
            color: #fde68a;
            margin-bottom: 1rem;
        }
        .iot-card {
            background: #111827;
            border: 1px solid #1f2937;
            border-radius: 6px;
            padding: 0.75rem 1rem;
        }
        .iot-label { font-size: 0.72rem; color: #94a3b8; text-transform: uppercase; }
        .iot-val { font-size: 1.4rem; font-weight: 700; color: #f8fafc; margin-top: 0.1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

ledger = SupplyChainLedger(DB_PATH)
seed_demo_supply_chain(ledger)

st.markdown(
    """
    <div class="iot-banner">
        <h1 style="margin:0; font-size:1.55rem; color:#f8fafc;">Smart IoT Supply Chain &amp; Tamper-Evident Produce Tracker</h1>
        <p style="margin:0.25rem 0 0; font-size:0.84rem; color:#a7f3d0;">
            Role-Based Solenoid Lock Simulation · QR Identification · SHA-256 Hash-Chained Custody Ledger
        </p>
    </div>
    <div class="sim-notice">
        <b>Software Prototype Notice:</b> ESP32-CAM, solenoid lock actuation, reed-switch tamper events, and cold-chain temperature/humidity readings are simulated in software for demonstration. No physical microcontroller hardware is connected.
    </div>
    """,
    unsafe_allow_html=True,
)

baskets = ledger.list_baskets()
total_baskets = len(baskets)
locked_count = sum(1 for b in baskets if "LOCKED" in b["lock_state"] and "UNLOCKED" not in b["lock_state"])
tampered_count = sum(1 for b in baskets if b["tamper_flag"] == 1)
verified_count = sum(1 for b in baskets if b["stage"] == "Customer Verified")

k1, k2, k3, k4 = st.columns(4)
k1.markdown(f'<div class="iot-card"><div class="iot-label">Tracked Baskets</div><div class="iot-val">{total_baskets}</div></div>', unsafe_allow_html=True)
k2.markdown(f'<div class="iot-card"><div class="iot-label">Sealed / Locked</div><div class="iot-val" style="color:#10b981;">{locked_count}</div></div>', unsafe_allow_html=True)
k3.markdown(f'<div class="iot-card"><div class="iot-label">Tamper Alerts</div><div class="iot-val" style="color:#ef4444;">{tampered_count}</div></div>', unsafe_allow_html=True)
k4.markdown(f'<div class="iot-card"><div class="iot-label">Customer Verified</div><div class="iot-val" style="color:#38bdf8;">{verified_count}</div></div>', unsafe_allow_html=True)

st.write("")

# Sidebar: Register New Basket & QR Lookup
with st.sidebar:
    st.header("Register & Seal Basket")
    with st.form("register_basket_form"):
        new_id = st.text_input("Basket ID", value=f"BSK-{101 + total_baskets}")
        farmer_id = st.text_input("Farmer ID", value="FRM-501")
        produce = st.text_input("Produce Type", value="Organic Nagpur Oranges (8 kg)")
        origin = st.text_input("Origin Farm", value="Nagpur Organic Co-op")
        if st.form_submit_button("Seal New Basket", use_container_width=True):
            if ledger.get_basket(new_id.strip()):
                st.error(f"Basket {new_id} already exists.")
            else:
                reading = simulate_cold_chain_reading()
                ledger.create_basket(
                    basket_id=new_id.strip(),
                    farmer_id=farmer_id.strip(),
                    produce_type=produce.strip(),
                    origin_farm=origin.strip(),
                    temperature_c=reading["temperature_c"],
                    humidity_pct=reading["humidity_pct"],
                )
                st.success(f"Sealed {new_id}")
                st.rerun()

    st.divider()
    st.header("Customer QR Token Lookup")
    qr_query = st.text_input("Enter QR Token (e.g., QR-...)")
    if qr_query.strip():
        found = ledger.get_basket_by_qr(qr_query)
        if found:
            st.success(f"Matched {found['basket_id']} ({found['produce_type']}) — Stage: {found['stage']}")
        else:
            st.warning("No matching QR token found.")

basket_ids = [b["basket_id"] for b in baskets]
selected_id = st.selectbox("Select Basket to Inspect & Simulate", basket_ids)
basket = ledger.get_basket(selected_id)
events = ledger.get_events(selected_id)
chain_valid, chain_len = ledger.verify_chain(selected_id)

left_col, right_col = st.columns([1.25, 1.0])

with left_col:
    st.subheader(f"Basket Identification & Custody Status: {basket['basket_id']}")
    svg_tag = render_qr_verification_svg(basket["basket_id"], basket["qr_token"], basket["tamper_flag"])
    st.markdown(svg_tag, unsafe_allow_html=True)

    st.markdown(
        f"""
        - **Produce:** {basket['produce_type']} (`{basket['origin_farm']}`)
        - **Current Stage:** `{basket['stage']}`
        - **Simulated Solenoid State:** `{basket['lock_state']}`
        - **Simulated Sensor Snapshot:** `{basket['temperature_c']} °C` | `{basket['humidity_pct']}% RH`
        - **Reuse Reward Points:** `{basket['reward_points']}` pts
        - **SHA-256 Chain Integrity:** `{'VERIFIED (' + str(chain_len) + ' blocks)' if chain_valid else 'HASH MISMATCH'}`
        """
    )

with right_col:
    st.subheader("Role-Based Lock & Hardware Simulator")
    role = st.selectbox("Actor Role", list(ROLE_PERMISSIONS.keys()))
    action_choices = ["dispatch", "transit_update", "inspect_unlock", "reseal", "retail_unlock", "verify_qr"]
    action = st.selectbox("Requested Action", action_choices)
    actor_id = st.text_input("Actor ID", value=f"{role[:3].upper()}-101")
    location = st.text_input("Checkpoint Location", value="Pune Distribution Hub")

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Execute Role Action", use_container_width=True):
            sim = simulate_cold_chain_reading(basket["temperature_c"], basket["humidity_pct"])
            ok, msg = ledger.perform_action(
                basket_id=selected_id,
                actor_role=role,
                actor_id=actor_id.strip(),
                action=action,
                location=location.strip(),
                temperature_c=sim["temperature_c"],
                humidity_pct=sim["humidity_pct"],
            )
            if ok:
                st.success(msg)
            else:
                st.error(msg)
            st.rerun()

    with b2:
        if st.button("Simulate Physical Tamper", use_container_width=True):
            sim = simulate_cold_chain_reading(basket["temperature_c"] + 4.0, basket["humidity_pct"])
            ledger.simulate_physical_tamper(
                basket_id=selected_id,
                location=location.strip(),
                temperature_c=sim["temperature_c"],
                humidity_pct=sim["humidity_pct"],
            )
            st.rerun()

st.divider()
ch1, ch2 = st.columns([1.1, 1.3])
events_df = pd.DataFrame(events)

with ch1:
    st.subheader("Simulated Cold-Chain Telemetry")
    if not events_df.empty:
        fig_env = px.line(
            events_df,
            x="id",
            y=["temperature_c", "humidity_pct"],
            markers=True,
            labels={"id": "Custody Event #", "value": "Sensor Reading"},
            template="plotly_dark",
        )
        fig_env.update_layout(paper_bgcolor="#111827", plot_bgcolor="#111827", font=dict(color="#e2e8f0"), height=270, margin=dict(l=20, r=20, t=15, b=20))
        st.plotly_chart(fig_env, use_container_width=True)

with ch2:
    st.subheader("Hash-Chained Custody & Tamper Audit Ledger")
    cols = ["id", "timestamp", "actor_role", "action", "stage", "lock_state", "location", "temperature_c", "event_hash"]
    st.dataframe(events_df[cols], use_container_width=True, hide_index=True)
