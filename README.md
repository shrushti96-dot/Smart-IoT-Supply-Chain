<div align="center">
  <img src="assets/banner.png" alt="Smart IoT Supply Chain Banner" width="100%" />
</div>

# Smart IoT Supply Chain — Tamper-Evident Produce Tracker (Software Prototype)

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Ledger%20Store-003B57?style=flat&logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?style=flat&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Telemetry-3F4F75?style=flat&logo=plotly&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10B981?style=flat)

**Smart IoT Supply Chain** is a software prototype and hardware-behavior simulator demonstrating a QR-tracked, role-gated, tamper-evident farm-to-market produce supply chain backed by SQLite persistence and a SHA-256 hash-chained audit ledger.

> **Simulation Notice:** Physical microcontroller hardware (`ESP32-CAM`, solenoid lock actuator, and reed-switch enclosure sensors) is **simulated in software** (`src/simulator.py` and `src/ledger.py`) to demonstrate custody workflows, access control, and tamper detection end-to-end. No physical IoT hardware deployment is claimed in this repository.

---

## Problem Statement

Organic produce supply chains rely heavily on manual paper logs or unverified container seals. Without role-restricted access control and tamper-evident custody tracking, middlemen can open baskets in transit and mix lower-grade produce without detection.

## Proposed Solution

This prototype models the five-stage custody lifecycle (*Farm Packing → In Transit → Quality Lab Inspection → Retail / Shopkeeper → Customer Verified*) using:
- **Unique QR / Code-39 Identification (`src/qr_utils.py`):** Generates a deterministic SVG identification card and scannable Code-39 token for each sealed basket.
- **Role-Based Lock Simulation (`src/ledger.py`):** Enforces strict action permissions (`Transporter` cannot unlock the simulated solenoid seal; unauthorized unlock attempts automatically trigger a tamper alert).
- **SHA-256 Hash-Chained Audit Ledger:** Links every custody, sensor, and tamper event cryptographically (`prev_hash -> event_hash`) inside SQLite with full chain verification.

---

## Key Features

- **Basket Registration & Sealing:** Register produce batches with farmer ID, origin farm, produce type, and simulated initial cold-chain telemetry.
- **Role-Based Access Control Matrix:**
  - `Farmer`: Seal basket, dispatch to transit.
  - `Transporter`: Log transit checkpoints only (unlock attempts denied & flagged as tamper events).
  - `Lab Official`: Authorized unlock for quality inspection and reseal.
  - `Shopkeeper`: Authorized retail unlock upon delivery.
  - `Customer`: QR token verification and full custody history inspection.
- **Simulated Physical Tamper Injection:** Trigger a simulated reed-switch enclosure breach and verify tamper alerts across the SVG tag and audit ledger.
- **Cold-Chain Telemetry Visualization:** Interactive Plotly temperature (°C) and humidity (% RH) tracking across custody checkpoints.

---

## System Architecture & Custody Workflow

<div align="center">
  <img src="assets/architecture.png" alt="Smart IoT Supply Chain Architecture" width="100%" />
</div>

```mermaid
flowchart LR
    UI["Streamlit Prototype Dashboard<br/>(app.py)"] --> Roles["Role-Based Access Engine<br/>(src/ledger.py)"]
    Sim["Simulated IoT Sensors<br/>(Temp, Humidity, Reed Switch)"] --> Roles
    Roles -->|"SHA-256 Hash Chain"| DB["SQLite Custody Ledger<br/>(baskets & ledger_events)"]
    DB --> QR["SVG QR & Code-39 Tag<br/>(src/qr_utils.py)"]
    DB --> Charts["Plotly Telemetry & Audit Table"]
```

```mermaid
sequenceDiagram
    participant F as Farmer
    participant T as Transporter
    participant L as Lab Official
    participant S as Shopkeeper
    participant C as Customer

    F->>F: Seal Basket + Generate QR Token
    F->>T: Dispatch (Simulated Solenoid LOCKED)
    T-->>T: Transit Checkpoint (Unlock Denied -> Tamper Alert if attempted)
    T->>L: Arrive at Quality Lab
    L->>L: Authorized Lab Unlock -> QA Check -> Reseal
    L->>S: Deliver to Retail
    S->>S: Authorized Retail Unlock
    C->>C: Verify QR Token & SHA-256 Custody Chain
```

---

## Dashboard Screenshot

![Smart IoT Supply Chain Dashboard](assets/supply_chain_dashboard.png)

---

## Project Structure

```text
Smart-IoT-Supply-Chain/
├── app.py                              # Interactive Streamlit prototype & simulator UI
├── requirements.txt                    # Python dependencies
├── .gitignore
├── .github/workflows/ci.yml            # Automated unit test CI
├── LICENSE                             # MIT License
├── src/
│   ├── __init__.py
│   ├── ledger.py                       # SQLite persistence, RBAC & SHA-256 hash-chained ledger
│   ├── qr_utils.py                     # SVG identification matrix & Code-39 barcode renderer
│   └── simulator.py                    # Simulated cold-chain telemetry & demo seed data
├── docs/
│   └── project_presentation.pptx       # Sanitized team architecture slides (enrollment IDs removed)
├── assets/                             # Project banner & verified dashboard screenshot
└── tests/
    └── test_supply_chain.py            # Lifecycle, tamper & hash-chain verification tests
```

---

## Installation & Usage

```bash
git clone https://github.com/shrushti96-dot/Smart-IoT-Supply-Chain.git
cd Smart-IoT-Supply-Chain
pip install -r requirements.txt
```

### Run Tests
```bash
python -m unittest discover -s tests -v
```

### Launch Prototype Dashboard
```bash
python -m streamlit run app.py
```
Open `http://localhost:8501` in your browser.

---

## Limitations & Future Enhancements

- **Hardware Simulation Only:** Microcontroller communication (`ESP32-CAM` MQTT/HTTP webhooks), relay actuation, and physical QR camera scanning are modeled in software rather than connected to physical hardware.
- **Academic Attribution:** Original hardware/blockchain concept documentation in `docs/` was developed as a collaborative academic PBL project.
- **Future Work:** Expose FastAPI/MQTT endpoints for real ESP32 hardware telemetry, generate standard ISO 18004 QR bitmaps via `qrcode`, and support smart-contract anchoring.

---

## Contributor & License

- **Author:** Shrushti Shinde ([`shrushti96-dot`](https://github.com/shrushti96-dot))
- **License:** [MIT License](LICENSE)
