"""Clean trial CSVs, summarize choice by condition, and create reproducible figures."""
from pathlib import Path
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MIN_RT, MAX_RT = 0.2, 4.0
CONDITIONS = ["present", "future"]
LABELS = {"present": "Present imagery", "future": "Future imagery"}
COLORS = {"present": "#596D86", "future": "#007C83"}
REQUIRED = {"participant_id", "session", "data_source", "trial", "phase",
            "condition", "choice", "delayed_choice", "rt_s"}


def load_trials(directory, source):
    """Load each study CSV automatically, verify schema and avoid duplicate trial rows."""
    paths = sorted(Path(directory).glob("sub-*_ses-*_dd.csv"))
    if not paths:
        raise SystemExit(f"No trial CSVs in {directory}. Run the experiment first; use --demo for a simulated example.")
    frames = []
    for path in paths:
        frame = pd.read_csv(path, dtype={"participant_id": str, "session": str})
        if not REQUIRED.issubset(frame.columns):
            raise ValueError(f"{path.name}: missing {sorted(REQUIRED - set(frame.columns))}")
        if not frame.empty and not frame["data_source"].eq(source).all():
            raise ValueError(f"{path.name}: expected only {source!r} rows.")
        frame["source_file"] = path.name
        frames.append(frame)
    raw = pd.concat(frames, ignore_index=True)
    if raw.duplicated(["participant_id", "session", "trial"]).any():
        raise ValueError("Duplicate participant/session/trial IDs found. Remove duplicate files.")
    return raw


def clean_trials(raw):
    """Sequential exclusions: practice, misses, invalid choice/condition, RT out of bounds."""
    data = raw.copy()
    data["rt_s"] = pd.to_numeric(data["rt_s"], errors="coerce")
    data["delayed_choice"] = pd.to_numeric(data["delayed_choice"], errors="coerce")
    data["exclusion"] = "retained"
    masks = [
        ("practice", data["phase"].eq("practice")),
        ("invalid_phase", ~data["phase"].eq("experimental")),
        ("missed_response", data["choice"].eq("miss") | data["choice"].isna()),
        ("invalid_condition_or_choice",
         ~data["condition"].isin(CONDITIONS) |
         ~data["choice"].isin(["immediate", "delayed"]) |
         ~data["delayed_choice"].isin([0, 1]) |
         (data["delayed_choice"] != data["choice"].eq("delayed").astype(int))),
        ("invalid_or_outlier_rt", ~data["rt_s"].between(MIN_RT, MAX_RT, inclusive="both")),
    ]
    for reason, mask in masks:
        data.loc[data["exclusion"].eq("retained") & mask, "exclusion"] = reason
    retained = data.loc[data["exclusion"].eq("retained")].copy()
    audit = (data.groupby(["participant_id", "session", "exclusion"], dropna=False)
             .size().rename("n_trials").reset_index())
    return retained, audit


def summarize(clean):
    # Repeated sessions by the same participant are pooled before the group summary.
    participant = (clean.groupby(["participant_id", "condition"], observed=True)
                   .agg(n_trials=("delayed_choice", "size"),
                        n_sessions=("session", "nunique"),
                        mean_delayed_choice=("delayed_choice", "mean"),
                        sd_delayed_choice=("delayed_choice", "std"),
                        mean_rt_s=("rt_s", "mean"),
                        sd_rt_s=("rt_s", "std"))
                   .reset_index())
    participant["delayed_choice_pct"] = 100 * participant["mean_delayed_choice"]
    wide = participant.pivot(index="participant_id", columns="condition",
                             values="delayed_choice_pct").reindex(columns=CONDITIONS)
    paired = wide.dropna()
    paired_long = participant[participant["participant_id"].isin(paired.index)]
    summary = (paired_long.groupby("condition", observed=True)
               .agg(n_participants=("participant_id", "nunique"),
                    n_trials=("n_trials", "sum"),
                    mean_delayed_choice_pct=("delayed_choice_pct", "mean"),
                    sd_delayed_choice_pct=("delayed_choice_pct", "std"),
                    se_delayed_choice_pct=("delayed_choice_pct", "sem"),
                    mean_rt_s=("mean_rt_s", "mean"),
                    sd_participant_mean_rt_s=("mean_rt_s", "std"),
                    se_participant_mean_rt_s=("mean_rt_s", "sem"))
               .reindex(CONDITIONS).reset_index())
    return participant, paired, summary


def configure_plot():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelcolor": "#202C3B", "axes.titleweight": "bold",
        "axes.edgecolor": "#B3BDC8", "xtick.color": "#202C3B",
        "ytick.color": "#202C3B", "figure.facecolor": "white",
        "savefig.facecolor": "white",
    })


def make_figures(clean, paired, summary, figures, demo):
    """Draw participant-level paired estimates and distributions (no pseudo-replication)."""
    configure_plot()
    suffix = " | SIMULATED EXAMPLE" if demo else ""
    paired_clean = clean[clean["participant_id"].isin(paired.index)]

    fig, ax = plt.subplots(figsize=(7.5, 5.0), layout="constrained")
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DDE4E9", linewidth=0.8)
    rng = np.random.default_rng(834)
    jitter = rng.uniform(-0.12, 0.12, len(paired))
    for (_, row), offset in zip(paired.iterrows(), jitter):
        ax.plot([0 + offset, 1 + offset], row[CONDITIONS], color="#A1ADB7", lw=0.8, alpha=0.75, zorder=1)
        for x, condition in enumerate(CONDITIONS):
            ax.scatter(x + offset, row[condition], color=COLORS[condition], s=36,
                       alpha=0.75, edgecolor="white", linewidth=0.4, zorder=2)
    for x, condition in enumerate(CONDITIONS):
        row = summary[summary["condition"].eq(condition)].iloc[0]
        mean, sem = row["mean_delayed_choice_pct"], row["se_delayed_choice_pct"]
        if pd.notna(sem):
            ax.errorbar(x, mean, yerr=sem, fmt="D", color="#111827", markersize=7,
                        capsize=5, linewidth=2, zorder=4)
        else:
            ax.plot(x, mean, "D", color="#111827", markersize=7, zorder=4)
    ax.set(xticks=[0, 1], xticklabels=[LABELS[c] for c in CONDITIONS],
           xlim=(-0.45, 1.45), ylim=(-5, 105), xlabel="Imagery condition",
           ylabel="Delayed choices (%)", title="Delayed choices by imagery condition" + suffix)
    handles = [
        Line2D([0], [0], color="#A1ADB7", marker="o", markerfacecolor="#596D86",
               label="Paired participant observations", linewidth=1),
        Line2D([0], [0], color="#111827", marker="D", label="Mean ± SEM (if n ≥ 2)", linewidth=1.5),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.19),
              frameon=False, ncol=1)
    fig.savefig(figures / "main_effect.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4.8), layout="constrained")
    bins = np.arange(0, 101, 10)
    for condition in CONDITIONS:
        ax.hist(paired[condition], bins=bins, histtype="step", linewidth=2.1,
                color=COLORS[condition], label=LABELS[condition])
        ax.hist(paired[condition], bins=bins, color=COLORS[condition], alpha=.13)
    ax.set(xlim=(0, 100), xticks=np.arange(0, 101, 20),
           xlabel="Participant delayed-choice percentage (%)",
           ylabel="Number of participants", title="Distribution of delayed choices" + suffix)
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.legend(frameon=False)
    fig.savefig(figures / "choice_distribution.png", dpi=200)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.5, 4.8), layout="constrained")
    bins = np.linspace(MIN_RT, MAX_RT, 17)
    for condition in CONDITIONS:
        rt = paired_clean.loc[paired_clean["condition"].eq(condition), "rt_s"]
        ax.hist(rt, bins=bins, color=COLORS[condition], alpha=.22)
        ax.hist(rt, bins=bins, histtype="step", lw=2, color=COLORS[condition], label=LABELS[condition])
    ax.set(xlabel="Reaction time (seconds)", ylabel="Number of valid trials",
           title="Reaction-time distribution" + suffix, xlim=(MIN_RT, MAX_RT))
    ax.legend(frameon=False)
    fig.savefig(figures / "rt_distribution.png", dpi=200)
    plt.close(fig)


def update_readme(paired, summary):
    """Replace only the marked real-results section, preserving task documentation."""
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = "<!-- REAL_RESULTS_START -->", "<!-- REAL_RESULTS_END -->"
    if start not in text or end not in text:
        print("README markers missing; figures were still saved.")
        return
    if paired.empty:
        section = ("No participant currently has valid experimental responses in both conditions. "
                   "Collect or check additional data before interpreting the main effect.")
    else:
        means = summary.set_index("condition")["mean_delayed_choice_pct"]
        difference = means["future"] - means["present"]
        interpretation = ("consistent with the hypothesized direction" if difference > 0
                          else "opposite the hypothesized direction" if difference < 0
                          else "a zero mean difference")
        spread = paired.agg(["min", "max"])
        rt_means = summary.set_index("condition")["mean_rt_s"]
        section = (
            f"**Observed classroom data:** {len(paired)} anonymous participant(s) with valid responses in both conditions. "
            "These are descriptive results; no statistical significance is claimed.\n\n"
            "![Delayed choices by condition](results/figures/main_effect.png)\n\n"
            f"Participants selected delayed rewards on average in {means['present']:.1f}% of present-imagery trials "
            f"and {means['future']:.1f}% of future-imagery trials (difference: {difference:+.1f} percentage points). "
            f"This pattern is {interpretation}, but the small classroom sample limits inference.\n\n"
            "![Distribution of delayed-choice percentages](results/figures/choice_distribution.png)\n\n"
            f"Individual present-condition delayed-choice percentages ranged from {spread.loc['min','present']:.1f}% "
            f"to {spread.loc['max','present']:.1f}%; future-condition percentages ranged from "
            f"{spread.loc['min','future']:.1f}% to {spread.loc['max','future']:.1f}%. "
            "The distribution shows variation in preferences without treating each trial as an independent person.\n\n"
            "![Distribution of reaction times](results/figures/rt_distribution.png)\n\n"
            f"Mean participant RT was {rt_means['present']:.2f} s for present imagery and "
            f"{rt_means['future']:.2f} s for future imagery. RT is a secondary descriptive outcome; "
            "it does not establish whether either cue changes decision speed."
        )
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    readme.write_text(before + start + "\n\n" + section + "\n\n" + end + after,
                      encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Analyze only clearly labeled simulated data.")
    args = parser.parse_args()
    directory = ROOT / ("demo_data" if args.demo else "data")
    output = ROOT / "results" / ("demo" if args.demo else "")
    tables, figures = output / "tables", output / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    raw = load_trials(directory, "simulated" if args.demo else "participant")
    clean, audit = clean_trials(raw)
    participant, paired, summary = summarize(clean)
    audit.to_csv(tables / "cleaning_summary.csv", index=False)
    participant.to_csv(tables / "participant_summary.csv", index=False)
    summary.to_csv(tables / "condition_summary.csv", index=False)
    if paired.empty:
        for name in ("main_effect.png", "choice_distribution.png", "rt_distribution.png"):
            (figures / name).unlink(missing_ok=True)
        print("No participants have valid data in both conditions; no paired figures created.")
    else:
        make_figures(clean, paired, summary, figures, args.demo)
    if not args.demo:
        update_readme(paired, summary)
    print(f"Input trials: {len(raw)}; retained: {len(clean)}; paired participants: {len(paired)}")
    print(f"Saved tables/figures to {output}")


if __name__ == "__main__":
    main()
