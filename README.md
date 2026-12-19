# Thinking Ahead: The Effect of Future Imagery on Delay Discounting

**Programming for Psychologists — Final Project**  
Destiny Donaldson | December 2026

This project uses a PsychoPy behavioral experiment to investigate whether imagining a pleasant future activity influences decisions between smaller immediate monetary rewards and larger delayed rewards. Participants complete a practice block and make hypothetical monetary choices after either a present-focused or a future-focused imagery cue. The experiment saves anonymous trial-level data, and a separate Python script cleans the data, summarizes the proportion of delayed choices, and makes reproducible figures.

## 1. Background

Delay discounting describes how a reward becomes less subjectively valuable as the waiting time increases. It is relevant to decision-making because a person who strongly discounts future rewards may prefer a smaller reward today over a larger reward later. Episodic future thinking involves imagining possible personal future experiences. Peters and Büchel (2010) found that future-event cues during a monetary choice task were associated with reduced discounting; a meta-analysis by Ye et al. (2022) also found an overall reduction in delay discounting, especially for positively framed imagery. The current classroom task is a simplified, hypothetical-choice adaptation of these paradigms, rather than a replication of their procedures or a clinical assessment.

## 2. Hypothesis

Participants will choose the larger delayed monetary reward on a higher percentage of valid trials in the future-imagery condition than in the present-imagery condition. A higher percentage of delayed choices for matched financial offers is operationalized here as less immediate-reward preference (lower behavioral delay discounting); this experiment does not estimate a formal discount-rate parameter.

**Independent variable:** imagery condition (future vs. present), manipulated within participants.  
**Primary dependent variable:** percentage of valid experimental responses in which the delayed reward is selected.  
**Secondary measure:** reaction time in seconds, measured from the appearance of the monetary offers until the first response.

## 3. Task design

Each participant completes **4 practice trials** followed by **48 experimental trials** in one randomized experimental block (24 per condition). The conditions CSV includes four practice offers and 24 matched monetary offers presented once under each experimental condition. The larger experimental reward is always $50, while smaller immediate rewards are $10, $20, $30, $35, $40, or $45. Delays are 7, 14, 30, and 60 days.

| Condition | Prompt example | Choice |
|---|---|---|
| Present imagery (control) | Imagine yourself enjoying a pleasant everyday activity today. | $30 today or $50 in 14 days |
| Future imagery | Imagine yourself enjoying a pleasant everyday activity in 14 days. | Same offer |

Both prompts are positively framed and ask participants to imagine a personal everyday activity, but differ in temporal horizon. No personal events or descriptions are stored. All monetary offers are hypothetical; participants are not promised a payout.

### Trial sequence

| Step | Display | Duration |
|---|---|---|
| 1 | Fixation cross (+) | 0.5 s |
| 2 | Imagery cue | 2.0 s |
| 3 | Immediate and delayed offers (left/right) | Until response, maximum 4.0 s |
| 4 | Feedback | 0.7 s experimental; 1.2 s practice |

```text
  FIXATION       IMAGERY CUE         CHOICE SCREEN          FEEDBACK
     +       →   Imagine a    →    [$30]     [$50]    →    Choice recorded
    0.5 s        future day          today    14 days           0.7 s
                    2 s          LEFT / RIGHT ≤ 4 s
```

- Practice asks for a specified TODAY or LATER choice, with correct/incorrect feedback about following the instruction. Experimental preferences have no objectively correct answer; the feedback confirms that a choice was recorded or missed.
- **Left arrow / Right arrow:** select the corresponding displayed offer. **Space:** continue through instructions and the end screen. **Escape:** quit and preserve all completed rows.
- The CSV is loaded from `experiment/conditions.csv`. Experimental trial order is shuffled per session with a reproducible seed generated from the anonymous code and session. The immediate option appears on the left on 12 trials and right on 12 trials per condition. The same offer appears on opposite sides across conditions, controlling for lateral response preference.
- The participant dialog collects an anonymous code (e.g., P001) and session number (e.g., 1). It does not request names, age, email, or payment information. The experiment saves each completed trial immediately to `data/` and never overwrites an existing session.
- A response missing the 4-second deadline is a miss, not an immediate or delayed choice. A partial session may contribute valid data to descriptive summaries; the paired group figures require at least one valid response in both conditions.
- The task takes about 4–7 minutes, depending on response speed and the time spent reading instructions.

### Design limitations

Generic imagery is less individualized than personalized event cues used in published studies. Mixed-trial cue presentation may introduce carryover, and the hypothetical rewards and short imagery period may reduce ecological validity. Positive future and present imagery may also differ in vividness or perceived desirability. A small convenience sample can illustrate the analysis but cannot support strong causal, clinical, or population-level conclusions.

## 4. Installation

**Target environment:** PsychoPy 2026.2.4 (Standalone recommended), Python 3.11. The analysis was developed with Python 3 and uses pandas, NumPy, and Matplotlib. No external images or special monitor profile are needed.

### Recommended: PsychoPy Standalone

1. Download the matching Standalone release from <https://github.com/psychopy/psychopy/releases/tag/2026.2.4> or see <https://psychopy.org/download>.
2. Install and open PsychoPy. Switch to **Coder** view.
3. Download or clone this repository, keeping all folders together.

### Optional: Python environment

For an existing Python 3.11 installation, open a terminal in the repository root. On Windows:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

On macOS/Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

PsychoPy has platform-dependent graphics and GUI dependencies; if a pip installation fails, use Standalone to run the experiment and install only analysis dependencies in a separate environment with `python -m pip install -r requirements-analysis.txt`. The reference target is specified, but the full graphical experiment still needs a local desktop smoke test.

## 5. Run the experiment

In PsychoPy Coder, open `experiment/delay_discounting.py` and click **Run**. Alternatively, in a configured Python environment, run:

```bash
python experiment/delay_discounting.py
```

Enter an anonymous participant code such as P001 and session number 1. Complete all four practice trials and all 48 experimental trials. For a second participant use P002, session 1; for a repeat session with the same person use their original code and session 2. Do not use a person's real name or an existing identifying number as the code. Each full session produces 52 rows. Data will be written to `data/sub-P001_ses-1_dd.csv` (the filename varies by code and session).

Record only voluntary classroom data from people who agree to participate; obtain appropriate course approval and permission before publicly sharing raw trial data. The task is for coursework, not diagnosis or clinical research. No identifiers should be entered.

## 6. Data dictionary

One CSV row represents one completed practice or experimental trial, including timed-out trials. Blank cells are intentional where a measure does not apply.

| Column | Meaning |
|---|---|
| participant_id | Anonymous participant code; P001, P002, etc. |
| session | Session number, starting from 1 |
| random_seed | Reproducible integer seed used to shuffle trials |
| data_source | `participant` for a regular experimental run; `simulated` for test fixtures only |
| trial | One-based trial number across the practice and experimental blocks (1–52) |
| block | 0 = practice; 1 = experimental |
| phase | `practice` or `experimental` |
| condition | `practice`, `present`, or `future` |
| offer_id | ID identifying the matched monetary offer across conditions |
| immediate_amount | Dollar amount available hypothetically today |
| delayed_amount | Dollar amount available hypothetically after the delay |
| delay_days | Delay until the larger reward, in days |
| cue_text | Full standardized imagery or practice prompt shown |
| immediate_side | Location of the immediate offer: `left` or `right` |
| requested_choice | Instructed target in practice: `immediate` or `delayed`; blank for experimental |
| response_key | Physical arrow-key response; blank for a miss |
| choice | `immediate`, `delayed`, or `miss` |
| delayed_choice | 1 = delayed, 0 = immediate; blank for a miss |
| rt_s | Response time from choice-screen onset, seconds; blank for a miss |
| practice_correct | 1 = followed the requested practice choice, 0 = incorrect or missed; blank for experimental |
| onset_s | Time of choice-screen onset relative to the experimental clock, seconds |

## 7. Analyze the data

From the repository root, in an environment with the analysis dependencies installed:

```bash
python -m pip install -r requirements-analysis.txt
python analysis/analyze.py
```

The script automatically loads all `data/sub-*_ses-*_dd.csv` files, rejects duplicate rows and data labeled simulated, drops practice trials, removes misses and invalid response/condition values, and removes nonnumeric reaction times or RTs below 0.200 seconds or above 4.000 seconds. This is a prespecified descriptive cleaning rule. It then pools sessions within each participant and calculates delayed-choice percentages and mean RT by condition. The paired group summary gives each participant equal weight and includes participants with at least one valid response per condition. SD and SEM are computed across participants (SEM is unavailable for one participant).

| Output | What it contains |
|---|---|
| `results/tables/cleaning_summary.csv` | Count of retained/excluded trials by participant, session, and reason |
| `results/tables/participant_summary.csv` | Each participant's condition, trial and session counts, mean/SD delayed choice (0–1), delayed-choice percentage, mean/SD RT (s) |
| `results/tables/condition_summary.csv` | Paired group n (participants and trials), mean/SD/SEM of delayed-choice percentages and participant mean RTs |
| `results/figures/main_effect.png` | Paired individual delayed-choice percentages, group mean ± SEM |
| `results/figures/choice_distribution.png` | Distribution of participant delayed-choice percentages in both conditions |
| `results/figures/rt_distribution.png` | Distribution of retained trial reaction times by condition |

The real-data analysis also updates the marked Results section of this README to embed the current figures and describe the observed values. The script does not run a significance test. With no participant CSVs, it exits with a useful message instead of fabricating results.

To reproduce the explicitly labeled simulated demonstration separately:

```bash
python analysis/simulate.py
python analysis/analyze.py --demo
```

These commands write artificial fixtures to `demo_data/` and figures/tables to `results/demo/`, leaving real participant data and results untouched.

## 8. Results

### Observed participant data

<!-- REAL_RESULTS_START -->

**Observed classroom data:** 2 anonymous participant(s) with valid responses in both conditions. These are descriptive results; no statistical significance is claimed.

![Delayed choices by condition](results/figures/main_effect.png)

Participants selected delayed rewards on average in 6.4% of present-imagery trials and 95.8% of future-imagery trials (difference: +89.4 percentage points). This pattern is consistent with the hypothesized direction, but the small classroom sample limits inference.

![Distribution of delayed-choice percentages](results/figures/choice_distribution.png)

Individual present-condition delayed-choice percentages ranged from 4.2% to 8.7%; future-condition percentages ranged from 91.7% to 100.0%. The distribution shows variation in preferences without treating each trial as an independent person.

![Distribution of reaction times](results/figures/rt_distribution.png)

Mean participant RT was 0.71 s for present imagery and 0.78 s for future imagery. RT is a secondary descriptive outcome; it does not establish whether either cue changes decision speed.

<!-- REAL_RESULTS_END -->

### Simulated demonstration — not empirical findings

The example below uses eight artificial sessions generated by a fixed random seed to check the analysis pipeline. The generation model deliberately includes a future-condition preference, so the example cannot test the research hypothesis.

![Simulated paired delayed-choice percentages](results/demo/figures/main_effect.png)

**Figure 1 (simulated).** Artificial participants chose delayed rewards on average in 61.1% of present-imagery trials and 67.7% of future-imagery trials. The figure illustrates how paired observations and means with SEM will be displayed; the 6.7 percentage-point difference is not evidence from people.

![Simulated delayed-choice distribution](results/demo/figures/choice_distribution.png)

**Figure 2 (simulated).** The distribution illustrates how participant-level preference can vary by condition. It displays delayed-choice percentages rather than treating individual trials as independent participants.

![Simulated response-time distribution](results/demo/figures/rt_distribution.png)

**Figure 3 (simulated).** This secondary visualization displays reaction times for retained trials grouped by condition. It checks that the RT cleaning and plotting pipeline works, not that either condition changes real decision speed.

## 9. References

Peters, J., & Büchel, C. (2010). Episodic future thinking reduces reward delay discounting through an enhancement of prefrontal-mediotemporal interactions. *Neuron, 66*(1), 138–148. https://doi.org/10.1016/j.neuron.2010.03.026

Ye, J.-Y., Ding, Q.-Y., Cui, J.-F., Liu, Z., Jia, L.-X., Qin, X.-J., Xu, H., & Wang, Y. (2022). A meta-analysis of the effects of episodic future thinking on delay discounting. *Quarterly Journal of Experimental Psychology, 75*(10), 1876–1891. https://doi.org/10.1177/17470218211066282

## 10. Repository map and checks

```text
Future_Thinking_Delay_Discounting/
├── README.md
├── START_HERE.txt
├── requirements.txt
├── requirements-analysis.txt
├── experiment/
│   ├── delay_discounting.py
│   └── conditions.csv
├── analysis/
│   ├── analyze.py
│   └── simulate.py
├── data/                      # actual anonymous session CSVs, initially empty
├── demo_data/                 # simulated fixtures only
├── results/
│   ├── tables/                # actual summaries after collection
│   ├── figures/               # actual figures after collection
│   └── demo/                  # separately labeled simulated examples
└── tests/
    └── test_project.py
```

Run `python -m unittest discover -s tests -v` to check condition matching, side balance, deterministic shuffling, choice coding, cleaning, and summaries. These headless checks do not test timing/graphics on a participant's physical computer; run the complete experiment and verify the output CSV before collecting classroom data.
