import os
import tempfile
import unittest

from src.ledger import SupplyChainLedger
from src.qr_utils import render_qr_verification_svg
from src.simulator import seed_demo_supply_chain, simulate_cold_chain_reading


class TestSmartSupplyChain(unittest.TestCase):
    def test_authorized_lifecycle_and_hash_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "test.db")
            ledger = SupplyChainLedger(db_path)

            basket = ledger.create_basket("BSK-900", "FRM-1", "Organic Apples", "Nashik")
            self.assertEqual(basket["stage"], "Farm Packing")
            self.assertTrue(basket["qr_token"].startswith("QR-"))

            ok, _ = ledger.perform_action("BSK-900", "Farmer", "FRM-1", "dispatch", "Gate 1", 14.0, 82.0)
            self.assertTrue(ok)

            # Transporter attempting retail unlock must be blocked and trigger tamper flag
            ok_unauth, msg = ledger.perform_action("BSK-900", "Transporter", "TRN-9", "retail_unlock", "Highway", 19.0, 75.0)
            self.assertFalse(ok_unauth)
            self.assertIn("Access denied", msg)

            updated = ledger.get_basket("BSK-900")
            self.assertEqual(updated["tamper_flag"], 1)

            valid, count = ledger.verify_chain("BSK-900")
            self.assertTrue(valid)
            self.assertEqual(count, 3)

    def test_physical_tamper_and_svg_qr(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "sim.db")
            ledger = SupplyChainLedger(db_path)
            seed_demo_supply_chain(ledger)
            baskets = ledger.list_baskets()
            self.assertEqual(len(baskets), 3)

            ledger.simulate_physical_tamper("BSK-101", "Checkpoint B", 21.5, 70.0)
            b1 = ledger.get_basket("BSK-101")
            self.assertEqual(b1["tamper_flag"], 1)

            svg = render_qr_verification_svg(b1["basket_id"], b1["qr_token"], b1["tamper_flag"])
            self.assertIn("<svg", svg)
            self.assertIn("TAMPER ALERT", svg)

    def test_simulated_sensor_bounds(self):
        reading = simulate_cold_chain_reading(seed=7)
        self.assertGreaterEqual(reading["temperature_c"], 4.0)
        self.assertLessEqual(reading["humidity_pct"], 96.0)


if __name__ == "__main__":
    unittest.main()
