"""Headless tests for the trial schedule, data coding and analysis."""
import csv
from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiment"))
sys.path.insert(0, str(ROOT / "analysis"))
from delay_discounting import FIELDS, load_conditions, make_seed, build_schedule, record_row, decode_choice
from analyze import clean_trials, summarize, load_trials


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.rows = load_conditions()

    def test_counts_and_counterbalance(self):
        practice, experiment = build_schedule(self.rows, 42)
        self.assertEqual(len(practice), 4)
        self.assertEqual(len(experiment), 48)
        for condition in ("present", "future"):
            trials = [row for row in experiment if row["condition"] == condition]
            self.assertEqual(len(trials), 24)
            self.assertEqual(sum(row["immediate_side"] == "left" for row in trials), 12)
        for offer in {row["offer_id"] for row in experiment}:
            a, b = [row for row in experiment if row["offer_id"] == offer]
            self.assertNotEqual(a["immediate_side"], b["immediate_side"])
            for field in ("immediate_amount", "delayed_amount", "delay_days"):
                self.assertEqual(a[field], b[field])

    def test_seed_reproducible(self):
        seed = make_seed("P001", "1")
        self.assertEqual(build_schedule(self.rows, seed), build_schedule(self.rows, seed))
        self.assertNotEqual(build_schedule(self.rows, seed), build_schedule(self.rows, make_seed("P002", "1")))
        self.assertNotEqual(make_seed("P001", "1"), make_seed("P001", "2"))

    def test_choice_coding(self):
        self.assertEqual(decode_choice("left", "left"), "immediate")
        self.assertEqual(decode_choice("left", "right"), "delayed")
        self.assertEqual(decode_choice("right", "left"), "delayed")
        self.assertEqual(decode_choice("", "left"), "miss")

    def test_rows(self):
        practice, experiment = build_schedule(self.rows, 42)
        row = experiment[0]
        rec = record_row(row, "P001", 1, 42, 5, row["immediate_side"], 1.2, 20)
        self.assertEqual(list(rec), FIELDS)
        self.assertEqual(rec["choice"], "immediate")
        self.assertEqual(rec["delayed_choice"], 0)
        self.assertEqual(rec["practice_correct"], "")
        miss = record_row(row, "P001", 1, 42, 5, "", None, 20)
        self.assertEqual(miss["delayed_choice"], "")
        self.assertEqual(miss["rt_s"], "")
        p = practice[0]
        key = p["immediate_side"] if p["requested_choice"] == "immediate" else (
            "right" if p["immediate_side"] == "left" else "left")
        self.assertEqual(record_row(p, "P001", 1, 42, 1, key, .8, 2)["practice_correct"], 1)


class AnalysisTests(unittest.TestCase):
    def fixture(self):
        rows = []
        _, experiment = build_schedule(load_conditions(), 42)
        for i, trial in enumerate(experiment):
            key = trial["immediate_side"] if trial["condition"] == "present" else (
                "right" if trial["immediate_side"] == "left" else "left")
            rows.append(record_row(trial, "P001", 1, 42, i+1, key, 1, 3+i))
        return rows

    def test_clean_and_summary(self):
        rows = self.fixture()
        # Invalid RT, practice, miss are removed in this order of classification.
        rows[0]["rt_s"] = 0.1
        rows[1]["phase"] = "practice"
        rows[2]["choice"] = "miss"
        rows[2]["delayed_choice"] = ""
        clean, audit = clean_trials(pd.DataFrame(rows))
        self.assertEqual(len(clean), 45)
        self.assertEqual(set(audit.exclusion), {"retained", "practice", "missed_response", "invalid_or_outlier_rt"})
        participant, paired, summary = summarize(clean)
        self.assertEqual(len(participant), 2)
        self.assertEqual(paired.loc["P001", "present"], 0)
        self.assertEqual(paired.loc["P001", "future"], 100)
        self.assertTrue(summary["se_delayed_choice_pct"].isna().all())

    def test_multiple_sessions_pooled(self):
        rows = self.fixture()
        second = [dict(row, session=2) for row in rows]
        clean, _ = clean_trials(pd.DataFrame(rows + second))
        participant, paired, summary = summarize(clean)
        self.assertEqual(len(paired), 1)
        self.assertEqual(set(participant["n_sessions"]), {2})
        self.assertEqual(set(participant["n_trials"]), {48})

    def test_simulated_rows_rejected_by_real_analysis(self):
        rows = self.fixture()
        rows[0]["data_source"] = "simulated"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub-P001_ses-1_dd.csv"
            with path.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            with self.assertRaises(ValueError):
                load_trials(tmp, "participant")


if __name__ == "__main__":
    unittest.main()
