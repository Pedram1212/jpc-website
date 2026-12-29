#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for scripts/quality-gate.py flowRate, equivalence, and FAQ validators."""

import importlib.util
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
GATE_PATH = ROOT_DIR / "scripts" / "quality-gate.py"


def _load_gate_module():
    spec = importlib.util.spec_from_file_location("jpc_quality_gate", GATE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gate = _load_gate_module()


class TestQualityGateValidators(unittest.TestCase):
    def test_validate_flow_rate_accepts_null_and_valid_units(self):
        for val in (None, "890 L/min", "1300 l/min", "500 Nl/min", "3500 L/min", "120 لیتر بر دقیقه", "800 - 1200 L/min"):
            ok, msg = gate.validate_flow_rate(val)
            self.assertTrue(ok, f"Expected valid flowRate for {val!r}, got error: {msg}")

    def test_validate_flow_rate_rejects_port_sizes_and_placeholders(self):
        for bad in ("G1/8", "G1/4", "G3/8", "G1/2", "R1/4", "M5", "شیلنگ 6 mm", "مطابق دیتاشیت سری", "", 890):
            ok, _ = gate.validate_flow_rate(bad)
            self.assertFalse(ok, f"Expected invalid flowRate for {bad!r}")

    def test_extract_bore_stroke(self):
        self.assertEqual(gate.extract_bore_stroke("DSBC-32-200-PPVA-N3"), (32, 200))
        self.assertEqual(gate.extract_bore_stroke("JPC-DNC-63-200-PPV-A"), (63, 200))
        self.assertEqual(gate.extract_bore_stroke("JPC-SC-80x150-S"), (80, 150))
        self.assertEqual(gate.extract_bore_stroke("Festo ADVU-40-50-P-A"), (40, 50))
        self.assertEqual(gate.extract_bore_stroke("Norgren PRA/182063/M/200"), (63, 200))
        self.assertEqual(gate.extract_bore_stroke("سری JPC-DNC (سایز 32×20mm)"), (32, 20))
        self.assertIsNone(gate.extract_bore_stroke("JPC-4V210-08-24DC"))

    def test_validate_equivalence_bore_stroke_matching(self):
        dsbc_32_200 = {
            "sku": "FESTO-DSBC-32-200-PPVA-N3",
            "modelCode": "DSBC-32-200-PPVA-N3",
            "technicalAttributes": {"boreMm": 32, "strokeMm": 200},
        }
        dsbc_63_200 = {
            "sku": "FESTO-DSBC-63-200-PPVA-N3",
            "modelCode": "DSBC-63-200-PPVA-N3",
            "technicalAttributes": {"boreMm": 63, "strokeMm": 200},
        }
        jpc_dnc_63_200 = {
            "sku": "JPC-DNC-63-200-PPV-A",
            "modelCode": "JPC-DNC-63-200-PPV-A",
            "technicalAttributes": {"boreMm": 63, "strokeMm": 200},
        }

        ok_mismatch_str, _ = gate.validate_equivalence_entry(dsbc_32_200, "JPC-DNC-63-200-PPV-A")
        self.assertFalse(ok_mismatch_str)

        ok_mismatch_dict, _ = gate.validate_equivalence_entry(dsbc_32_200, jpc_dnc_63_200)
        self.assertFalse(ok_mismatch_dict)

        ok_match_str, msg = gate.validate_equivalence_entry(dsbc_63_200, "JPC-DNC-63-200-PPV-A")
        self.assertTrue(ok_match_str, msg)

        ok_match_dict, msg2 = gate.validate_equivalence_entry(dsbc_63_200, jpc_dnc_63_200)
        self.assertTrue(ok_match_dict, msg2)

    def test_validate_category_faq_text(self):
        bad_text = "پیش از جایگزینی، استاندارد ISO 15552 و ولتاژ بوبین و شیار سنسور مگنتی را بررسی کنید."
        self.assertTrue(len(gate.validate_category_faq_text("pneumatic-fittings", bad_text)) >= 3)
        self.assertEqual(gate.validate_category_faq_text("pneumatic-cylinders", bad_text), [])
        clean_fitting_text = "قطر خارجی شیلنگ (Tube OD) و رزوه G موازی در برابر R مخروطی را کنترل کنید."
        self.assertEqual(gate.validate_category_faq_text("pneumatic-fittings", clean_fitting_text), [])


if __name__ == "__main__":
    unittest.main()
