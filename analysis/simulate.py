"""Generate artificial data for testing only, outside the real data folder.
This is NOT a participant study or evidence for the research hypothesis.
"""
import csv
from pathlib import Path
import sys
import random
import math

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiment"))
from delay_discounting import FIELDS, load_conditions, make_seed, build_schedule, record_row

rng = random.Random(20261218)
output = ROOT / "demo_data"
output.mkdir(exist_ok=True)

for index in range(1, 9):
    participant = f"SIM{index:03}"
    seed = make_seed(participant, "1")
    practice, experiment = build_schedule(load_conditions(), seed)
    time = 0
    bias = rng.gauss(0, .7)
    with (output / f"sub-{participant}_ses-1_dd.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for i, trial in enumerate(practice + experiment, 1):
            if trial["phase"] == "practice":
                choice = trial["requested_choice"] if rng.random() > .08 else (
                    "delayed" if trial["requested_choice"] == "immediate" else "immediate")
            else:
                # Artificial choice model: designed to exercise the plotting pipeline.
                logit = (50 - trial["immediate_amount"]) / 8 - trial["delay_days"] / 28 - .6 + bias
                logit += .7 if trial["condition"] == "future" else 0
                choice = "delayed" if rng.random() < 1 / (1 + math.exp(-logit)) else "immediate"
            key = trial["immediate_side"] if choice == "immediate" else (
                "right" if trial["immediate_side"] == "left" else "left")
            rt = min(3.99, max(.25, rng.lognormvariate(.03, .4)))
            if trial["phase"] == "experimental" and rng.random() < .04:
                key, rt = "", None
            elif trial["phase"] == "experimental" and rng.random() < .02:
                rt = .12
            time += 2.5
            writer.writerow(record_row(trial, participant, "1", seed, i, key, rt, time, source="simulated"))
            time += (rt if rt is not None else 4.0) + (.7 if i > len(practice) else 1.2)
print(f"Generated eight SIMULATED sessions in {output}.")
