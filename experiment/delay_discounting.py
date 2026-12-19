"""Delay discounting with future vs present imagery (PsychoPy Coder).
Run with PsychoPy Standalone, or Python in an environment with PsychoPy.
Adapted from the lecture delay-discounting task: hypothetical monetary choices.
"""
from pathlib import Path
import csv
import hashlib
import random
import re

# ---------- Parameters ----------
ROOT = Path(__file__).resolve().parents[1]
CONDITIONS = ROOT / "experiment" / "conditions.csv"
DATA_DIR = ROOT / "data"
WINDOW_SIZE = (1200, 800)
FIXATION_S = 0.5
CUE_S = 2.0
RESPONSE_S = 4.0
FEEDBACK_S = 0.7
PRACTICE_FEEDBACK_S = 1.2
LEFT_KEY, RIGHT_KEY, CONTINUE_KEY, QUIT_KEY = "left", "right", "space", "escape"
FIELDS = [
    "participant_id", "session", "random_seed", "data_source", "trial",
    "block", "phase", "condition", "offer_id", "immediate_amount",
    "delayed_amount", "delay_days", "cue_text", "immediate_side",
    "requested_choice", "response_key", "choice", "delayed_choice",
    "rt_s", "practice_correct", "onset_s",
]


def load_conditions(path=CONDITIONS):
    """Read stimuli, conditions and practice targets from the CSV."""
    with Path(path).open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    required = {"phase", "condition", "offer_id", "immediate_amount",
                "delayed_amount", "delay_days", "cue_text", "requested_choice"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Missing required conditions columns.")
    for row in rows:
        row["immediate_amount"] = float(row["immediate_amount"])
        row["delayed_amount"] = float(row["delayed_amount"])
        row["delay_days"] = int(row["delay_days"])
        if not 0 < row["immediate_amount"] < row["delayed_amount"] or row["delay_days"] <= 0:
            raise ValueError("Invalid offer: " + row["offer_id"])
        if row["phase"] not in ("practice", "experimental"):
            raise ValueError("Unknown phase.")
        if row["phase"] == "practice" and row["requested_choice"] not in ("immediate", "delayed"):
            raise ValueError("Practice trials require an instructed choice.")
        if row["phase"] == "experimental" and (row["condition"] not in ("future", "present") or row["requested_choice"]):
            raise ValueError("Experimental trials require a condition and no instructed choice.")
    return rows


def make_seed(participant_id, session):
    """Stable reproducible randomization; Python's built-in hash varies by run."""
    return int.from_bytes(hashlib.sha256(f"{participant_id}|{session}".encode()).digest()[:4], "big")


def build_schedule(rows, seed):
    """Require paired offers and balance immediate-card sides in each condition."""
    rng = random.Random(seed)
    practice = [dict(row) for row in rows if row["phase"] == "practice"]
    experiment = [dict(row) for row in rows if row["phase"] == "experimental"]
    if len(practice) < 4 or len(practice) % 2:
        raise ValueError("Use an even number of practice trials (at least four).")
    future = {row["offer_id"]: row for row in experiment if row["condition"] == "future"}
    present = {row["offer_id"]: row for row in experiment if row["condition"] == "present"}
    if (not future or future.keys() != present.keys() or len(future) % 2
            or len(experiment) != 2 * len(future)):
        raise ValueError("Each condition needs the same even number of unique matched offers.")
    offer_ids = sorted(future)
    for offer in offer_ids:
        for field in ("immediate_amount", "delayed_amount", "delay_days"):
            if future[offer][field] != present[offer][field]:
                raise ValueError(f"Mismatched offer {offer}: {field}")
    rng.shuffle(offer_ids)
    for index, offer in enumerate(offer_ids):
        side = "left" if index < len(offer_ids) // 2 else "right"
        future[offer]["immediate_side"] = side
        present[offer]["immediate_side"] = "right" if side == "left" else "left"
    sides = ["left", "right"] * (len(practice) // 2)
    rng.shuffle(sides)
    for row, side in zip(practice, sides):
        row["immediate_side"] = side
    rng.shuffle(practice)
    rng.shuffle(experiment)
    return practice, experiment


def decode_choice(response_key, immediate_side):
    """Convert physical key to economic choice; a timeout is missing."""
    if response_key not in (LEFT_KEY, RIGHT_KEY):
        return "miss"
    return "immediate" if response_key == immediate_side else "delayed"


def record_row(trial, participant_id, session, seed, number, response_key,
               reaction_time, onset, source="participant"):
    """Create one tidy row; accuracy applies only to instructed practice."""
    choice = decode_choice(response_key, trial["immediate_side"])
    practice = trial["phase"] == "practice"
    return dict(
        participant_id=participant_id, session=session, random_seed=seed,
        data_source=source, trial=number, block=0 if practice else 1,
        phase=trial["phase"], condition=trial["condition"],
        offer_id=trial["offer_id"], immediate_amount=trial["immediate_amount"],
        delayed_amount=trial["delayed_amount"], delay_days=trial["delay_days"],
        cue_text=trial["cue_text"], immediate_side=trial["immediate_side"],
        requested_choice=trial["requested_choice"], response_key=response_key or "",
        choice=choice, delayed_choice="" if choice == "miss" else int(choice == "delayed"),
        rt_s="" if reaction_time is None else round(reaction_time, 6),
        practice_correct=int(choice == trial["requested_choice"]) if practice else "",
        onset_s=round(onset, 6),
    )


class StopTask(Exception):
    """Escape was pressed; close the experiment safely."""


def main():
    # Import the GUI only when running; schedule/data helpers can be unit-tested.
    from psychopy import core, event, gui, visual

    rows = load_conditions()
    DATA_DIR.mkdir(exist_ok=True)
    info = {"participant_id": "", "session": "1"}
    while True:
        dialog = gui.DlgFromDict(info, title="Delay Discounting", order=["participant_id", "session"])
        if not dialog.OK:
            return
        participant_id = str(info["participant_id"]).strip().upper()
        session = str(info["session"]).strip()
        # Use anonymous study codes only, not names, birthdays, or school IDs.
        if not re.fullmatch(r"P[0-9]{3,6}", participant_id) or not re.fullmatch(r"[1-9][0-9]{0,2}", session):
            error = gui.Dlg(title="Invalid study code")
            error.addText("Enter an anonymous code such as P001 and a session number such as 1.")
            error.show()
            continue
        output = DATA_DIR / f"sub-{participant_id}_ses-{session}_dd.csv"
        if output.exists():
            error = gui.Dlg(title="Existing session")
            error.addText("That code/session already has a data file. Choose a new session or code.")
            error.show()
            continue
        break

    seed = make_seed(participant_id, session)
    practice, experiment = build_schedule(rows, seed)
    win = None
    completed = 0
    try:
        # Exclusive create prevents accidental overwrites.
        with output.open("x", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            file.flush()
            win = visual.Window(size=WINDOW_SIZE, fullscr=False, color="#F7F7F4", units="height")
            win.mouseVisible = False
            clock = core.Clock()
            trial_clock = core.Clock()
            title = visual.TextStim(win, text="", color="#172635", height=0.044,
                                    pos=(0, 0.29), wrapWidth=1.45, bold=True)
            message = visual.TextStim(win, text="", color="#172635", height=0.034,
                                      wrapWidth=1.35, pos=(0, 0))
            fixation = visual.TextStim(win, text="+", color="#172635", height=0.075)
            cue = visual.TextStim(win, text="", color="#172635", height=0.043,
                                 wrapWidth=1.3, pos=(0, 0.12))
            left_card = visual.Rect(win, width=0.53, height=0.27, pos=(-0.33, -0.02),
                                    fillColor="#FFFFFF", lineColor="#3B5268", lineWidth=2)
            right_card = visual.Rect(win, width=0.53, height=0.27, pos=(0.33, -0.02),
                                     fillColor="#FFFFFF", lineColor="#3B5268", lineWidth=2)
            left_offer = visual.TextStim(win, text="", pos=(-0.33, -0.02), height=0.037,
                                        color="#172635", wrapWidth=0.47)
            right_offer = visual.TextStim(win, text="", pos=(0.33, -0.02), height=0.037,
                                         color="#172635", wrapWidth=0.47)
            footer = visual.TextStim(win, text="LEFT arrow                         RIGHT arrow",
                                     color="#364B5E", pos=(0, -0.29), height=0.025)
            counter = visual.TextStim(win, text="", color="#364B5E", pos=(0, 0.41), height=0.025)

            def check_escape(keys):
                for key in keys:
                    if (key[0] if isinstance(key, (tuple, list)) else key) == QUIT_KEY:
                        raise StopTask

            def timed_screen(duration):
                # Keep Escape responsive during fixation, cue, and feedback.
                timer = core.Clock()
                win.callOnFlip(timer.reset)
                win.flip()
                while timer.getTime() < duration:
                    check_escape(event.getKeys(keyList=[QUIT_KEY]))
                    core.wait(0.005)

            def screen(heading, body):
                title.text, message.text = heading, body
                title.draw()
                message.draw()
                check_escape(event.getKeys(keyList=[QUIT_KEY]))
                win.callOnFlip(event.clearEvents, eventType="keyboard")
                win.flip()
                keys = event.waitKeys(keyList=[CONTINUE_KEY, QUIT_KEY], clearEvents=False)
                check_escape(keys)

            screen("Monetary Choices",
                   "You will choose between a smaller amount of money today and a larger amount after a delay.\n\n"
                   "The amounts are hypothetical; no actual payment is made. Before each choice, briefly imagine "
                   "the situation on the screen. Choose whichever offer you would genuinely prefer.\n\n"
                   "Use the LEFT and RIGHT arrow keys. You have four seconds per choice. "
                   "There are no correct or incorrect preferences. Escape exits and saves completed trials.\n\nPress SPACE to continue.")
            screen("Practice",
                   "Complete four practice choices. Follow the instruction to choose the TODAY or LATER amount. "
                   "You will receive feedback about whether you followed it.\n\nPress SPACE to begin.")
            clock.reset()

            def run_trial(trial, number, progress, total):
                nonlocal completed
                is_practice = trial["phase"] == "practice"
                fixation.draw()
                timed_screen(FIXATION_S)
                cue.text = trial["cue_text"]
                cue.draw()
                timed_screen(CUE_S)

                immediate = f"${trial['immediate_amount']:.2f}\ntoday"
                delayed = f"${trial['delayed_amount']:.2f}\nin {trial['delay_days']} days"
                if trial["immediate_side"] == "left":
                    left_offer.text, right_offer.text = immediate, delayed
                else:
                    left_offer.text, right_offer.text = delayed, immediate
                counter.text = f"{'Practice' if is_practice else 'Task'}: {progress} / {total}"
                title.text = (f"Choose the {'TODAY' if trial['requested_choice'] == 'immediate' else 'LATER'} amount"
                              if is_practice else "Which offer do you prefer?")
                for stimulus in (counter, title, left_card, right_card, left_offer, right_offer, footer):
                    stimulus.draw()
                onset = []
                check_escape(event.getKeys(keyList=[QUIT_KEY]))
                win.callOnFlip(event.clearEvents, eventType="keyboard")
                win.callOnFlip(trial_clock.reset)
                win.callOnFlip(lambda: onset.append(clock.getTime()))
                win.flip()
                keys = event.waitKeys(maxWait=RESPONSE_S,
                                      keyList=[LEFT_KEY, RIGHT_KEY, QUIT_KEY],
                                      timeStamped=trial_clock, clearEvents=False)
                if keys:
                    check_escape(keys)
                    response_key, rt = keys[0]
                else:
                    response_key, rt = "", None
                row = record_row(trial, participant_id, session, seed, number,
                                 response_key, rt, onset[0])
                # Save immediately after the response; Escape during feedback retains this row.
                writer.writerow(row)
                file.flush()
                completed += 1
                if is_practice:
                    feedback = ("Correct!" if row["practice_correct"] else
                                "Not quite. Follow the requested TODAY or LATER option.")
                    if row["choice"] == "miss":
                        feedback = "No response. Use an arrow key before time runs out."
                else:
                    feedback = "Choice recorded." if row["choice"] != "miss" else "No response."
                message.text = feedback
                message.draw()
                timed_screen(PRACTICE_FEEDBACK_S if is_practice else FEEDBACK_S)

            for index, row in enumerate(practice, 1):
                run_trial(row, index, index, len(practice))
            screen("Main Task",
                   "Now make your own choices. The imagery prompt will sometimes describe today and sometimes "
                   "a future day. Imagine each situation, then choose the offer you prefer. "
                   "There is no right or wrong choice.\n\nPress SPACE to start.")
            for index, row in enumerate(experiment, 1):
                run_trial(row, len(practice) + index, index, len(experiment))
            screen("Thank you!", "Your responses have been saved.\n\nPress SPACE to finish.")
    except StopTask:
        print(f"Session ended early; {completed} trial rows saved.")
    finally:
        if win is not None:
            win.close()
        print(f"Data file: {output}")


if __name__ == "__main__":
    main()
