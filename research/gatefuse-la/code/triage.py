"""Ordering a review worklist by the disagreement of three seeds (round 5, supplementary).

Round 4 showed that the disagreement of the three seeds points at the poor volumes (Dice < 0.85) with an AUROC of
0.94 (GateFuse) and 0.97 (U-Net). This asks the practical question behind it: a reviewer who opens the volumes
with the highest disagreement first - a "worst first" order that needs no reference Dice - how much
does that order help? Added after the earlier rounds were analysed, and reported as such.

Input: analysis/cv_seeds/calibration/disagreement.csv (round 4: per volume, the 3-seed disagreement and the mean
Dice of the out-of-fold predictions, arms cv_gate_few and cv_unet_few, 80 volumes each). Nothing is re-trained.

Per arm, volumes are ordered by disagreement, most consistent first:
  coverage   for keeping 100/90/80/70/60/50 % of the volumes: the mean Dice of the kept ones and the share of the
             poor volumes that fall in the flagged rest
  aurc       area under the risk-coverage curve (risk = 1 - Dice) for this order, for a random order (= the mean
             risk) and for the oracle order (true Dice); gap closed = (random - order) / (random - oracle), with a
             95 % bootstrap CI over volumes. Reading rule fixed before the analysis ran: "useful to order a
             worklist" when the CI of the gap closed lies above 0.5, "some use" when above 0 only.

Output in --out (default LA_WORK/analysis/dot5/triage/): coverage.csv, aurc.csv, triage.png

  python code/triage.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import stats_ml as S  # noqa: E402

POOR = 0.85
COVERAGES = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5)
ARMS = {"cv_gate_few": "GateFuse", "cv_unet_few": "U-Net"}


def selective_risks(risk, order):
    """Mean risk of the first k volumes in the given order, for k = 1..n."""
    r = np.asarray(risk, dtype=float)[order]
    return np.cumsum(r) / np.arange(1, len(r) + 1)


def aurc(risk, score):
    """Area under the risk-coverage curve when volumes are kept in increasing order of score (ties keep input order)."""
    return float(selective_risks(risk, np.argsort(score, kind="stable")).mean())


def gap_closed(risk, score):
    """(random - order) / (random - oracle): 1 = as good as knowing the true Dice, 0 = no better than chance."""
    risk = np.asarray(risk, dtype=float)
    random, oracle = float(risk.mean()), aurc(risk, risk)
    if random - oracle <= 0:
        return float("nan")
    return (random - aurc(risk, score)) / (random - oracle)


def coverage_table(dice, score, coverages=COVERAGES, poor=POOR):
    """Mean Dice kept and share of the poor volumes caught in the flagged part, for each coverage."""
    dice = np.asarray(dice, dtype=float)
    order = np.argsort(score, kind="stable")
    n, n_poor = len(dice), int((dice < poor).sum())
    rows = []
    for c in coverages:
        k = int(round(c * n))
        kept, flagged = dice[order[:k]], dice[order[k:]]
        rows.append(dict(coverage=c, n_kept=k, n_flagged=n - k, mean_dice_kept=float(kept.mean()),
                         poor_caught=int((flagged < poor).sum()), n_poor=n_poor,
                         poor_caught_share=float((flagged < poor).sum() / n_poor) if n_poor else float("nan")))
    return pd.DataFrame(rows)


def bootstrap(dice, score, n_boot=S.N_BOOT, seed=0):
    """95 % percentile CIs over volumes for the gap closed and for the poor share caught when flagging 20 %."""
    dice, score = np.asarray(dice, dtype=float), np.asarray(score, dtype=float)
    rng = np.random.default_rng(seed)
    gaps, caught = [], []
    for _ in range(n_boot):
        i = rng.integers(0, len(dice), len(dice))
        gaps.append(gap_closed(1 - dice[i], score[i]))
        t = coverage_table(dice[i], score[i], coverages=(0.8,))
        caught.append(t.poor_caught_share.iloc[0])
    gaps, caught = np.asarray(gaps), np.asarray(caught)
    return (tuple(np.nanpercentile(gaps, [2.5, 97.5])), tuple(np.nanpercentile(caught, [2.5, 97.5])))


def reading(lo):
    return "useful to order a worklist" if lo > 0.5 else ("some use" if lo > 0 else "no evidence")


def plot(curves, out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, len(curves), figsize=(4.6 * len(curves), 3.6), sharey=True)
    for ax, (name, (cov, by_score, oracle, random)) in zip(np.atleast_1d(axes), curves.items()):
        ax.plot(cov, by_score, label="by disagreement", color="#1f5fbf")
        ax.plot(cov, oracle, label="ideal (true Dice)", color="#555555", ls="--")
        ax.axhline(random, label="random", color="#999999", ls=":")
        ax.set_title(name)
        ax.set_xlabel("coverage (share of volumes kept)")
        ax.invert_xaxis()
        ax.grid(alpha=0.3)
    np.atleast_1d(axes)[0].set_ylabel("mean risk (1 − Dice)")
    np.atleast_1d(axes)[0].legend(fontsize=8)
    S.save_fig(fig, out, "triage")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--disagreement", default=str(C.WORK / "analysis" / "cv_seeds" / "calibration" / "disagreement.csv"))
    ap.add_argument("--out", default=str(C.WORK / "analysis" / "dot5" / "triage"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(a.disagreement)
    cov_rows, aurc_rows, curves = [], [], {}
    for arm, name in ARMS.items():
        d = df[df.arm == arm]
        if d.empty:
            sys.exit(f"{a.disagreement}: no rows for {arm}")
        dice, score = d.mean_dice.to_numpy(), d.disagreement.to_numpy()
        risk = 1 - dice
        t = coverage_table(dice, score)
        cov_rows.append(t.assign(arm=arm))
        (g_lo, g_hi), (c_lo, c_hi) = bootstrap(dice, score)
        g = gap_closed(risk, score)
        aurc_rows.append(dict(arm=arm, n_vols=len(d), n_poor=int((dice < POOR).sum()), aurc=aurc(risk, score),
                              aurc_random=float(risk.mean()), aurc_oracle=aurc(risk, risk), gap_closed=g,
                              gap_closed_lo=g_lo, gap_closed_hi=g_hi,
                              poor_caught_at_20pct=float(t[t.coverage == 0.8].poor_caught_share.iloc[0]),
                              poor_caught_at_20pct_lo=c_lo, poor_caught_at_20pct_hi=c_hi, reading=reading(g_lo)))
        n = len(d)
        cov = np.arange(1, n + 1) / n
        curves[name] = (cov, selective_risks(risk, np.argsort(score, kind="stable")),
                        selective_risks(risk, np.argsort(risk, kind="stable")), float(risk.mean()))
    pd.concat(cov_rows).to_csv(out / "coverage.csv", index=False)
    res = pd.DataFrame(aurc_rows)
    res.to_csv(out / "aurc.csv", index=False)
    plot(curves, out)
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
