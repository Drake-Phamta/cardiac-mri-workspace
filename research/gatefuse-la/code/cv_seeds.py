"""The supplementary cross-validation block: every 8-volume comparison again on the 80 out-of-fold volumes, 3 seeds.

The first three rounds left four hypotheses at "not enough evidence", mostly because the main test set has 20
volumes. This block was added after those results were known, and is reported as such. It reuses the 5 folds of
make_folds.py (fold{k}_few: 8 training volumes, 8 validation volumes, 16 test volumes) and trains every 8-volume arm
with seeds 0, 1, 2. A volume's score is the mean over the seeds of its out-of-fold prediction (raw, threshold 0.5).

Arms (all on fold{k}_few):
  gate    GateFuse, token gate, width 128 (the base recipe)
  unet    U-Net with the base recipe
  recipe  U-Net, BCE + Dice with augmentation (the recipe chosen on validation in recipe_report.py)
  scalar  GateFuse head with one gate value per image
  w32, w64, w256   GateFuse token gate with another head width

Families (Holm inside each): gate_vs_unet (Dice; HD95), recipe_vs_unet, fusion (token - scalar),
width (w32, w64, w256 - w128). Friedman + Kendall's W over the four widths.
recipe gap closed = (recipe - unet) / (gate - unet), with a bootstrap CI over volumes.

Output in --out (default LA_WORK/analysis/cv_seeds/):
  coverage.csv      volumes and seeds per arm (80 x 3 when the block is complete)
  arms.csv          mean Dice / HD95 per arm with a 95 % bootstrap CI
  comparisons.csv   the paired comparisons
  friedman.csv      the width family
  gap_closed.csv    the recipe question
  folds.csv         descriptive, added after the results were known: every comparison one fold at a time (the
                    volume bootstrap treats the five training sets as fixed; these show how much a result moves
                    from one training set to the next), with the recipe gap closed per fold

  python code/cv_seeds.py --scores LA_WORK/analysis/cv_seeds/evaluate_ml/per_case.csv
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import stats_ml as S  # noqa: E402

SEEDS = (0, 1, 2)
WIDTHS = {32: "w32", 64: "w64", 256: "w256"}


def cv8_arm(r):
    """The arm of a fold{k}_few run, or None for every other run."""
    if not str(r.split_set).startswith("fold") or not str(r.split_set).endswith("_few") or r.seed not in SEEDS:
        return None
    if r.model == "unet" and r.fusion in ("token", "none"):
        if r.loss == "bce_dice" and r.aug == "none":
            return "unet"
        if r.loss == "bce_dice" and r.aug == "on":
            return "recipe"
        return None
    if r.model == "gate" and r.loss == "bce_dice" and r.aug == "none":
        if r.fusion == "token":
            return "gate" if r.width == 128 else WIDTHS.get(int(r.width))
        if r.fusion == "scalar" and r.width == 128:
            return "scalar"
    return None


def coverage(scores: pd.DataFrame) -> pd.DataFrame:
    return (scores.groupby("arm").agg(n_vols=("vol", "nunique"), n_seeds=("seed", "nunique"), n_runs=("run", "nunique"))
            .reset_index())


def complete_volumes(scores: pd.DataFrame, need=len(SEEDS)) -> pd.DataFrame:
    """Keep, per arm, only the volumes scored by `need` seeds, so a missing run cannot tilt a mean."""
    n = scores.groupby(["arm", "vol"]).seed.nunique().rename("n_seeds_vol")
    scores = scores.join(n, on=["arm", "vol"])
    return scores[scores.n_seeds_vol >= need].drop(columns="n_seeds_vol")


def arm_means(scores: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for metric in ("dice", "hd95"):
        table = S.per_volume(scores, metric)
        for arm in table:
            v = table[arm].dropna()
            idx = np.random.default_rng(0).integers(0, len(v), size=(S.N_BOOT, len(v)))
            lo, hi = np.percentile(v.to_numpy()[idx].mean(axis=1), [2.5, 97.5])
            rows.append(dict(arm=arm, metric=metric, n_vols=len(v), mean=v.mean(), ci_low=lo, ci_high=hi))
    return pd.DataFrame(rows)


def comparisons(scores: pd.DataFrame) -> pd.DataFrame:
    dice, hd = S.per_volume(scores, "dice"), S.per_volume(scores, "hd95")
    parts = [
        S.compare(dice, [("gate", "unet")], "gate_vs_unet_dice").assign(metric="dice"),
        S.compare(hd, [("gate", "unet")], "gate_vs_unet_hd95", higher_is_better=False).assign(metric="hd95"),
        S.compare(dice, [("recipe", "unet")], "recipe_vs_unet").assign(metric="dice"),
        S.compare(dice, [("gate", "scalar")], "fusion").assign(metric="dice"),
        S.compare(hd, [("gate", "scalar")], "fusion_hd95", higher_is_better=False).assign(metric="hd95"),
        S.compare(dice, [(w, "gate") for w in WIDTHS.values()], "width").assign(metric="dice"),
    ]
    return S.concat(parts)


def gap_closed(scores: pd.DataFrame, n_boot=S.N_BOOT, seed=0) -> pd.DataFrame:
    """(recipe - unet) / (gate - unet) on the volumes all three arms have; the CI resamples volumes."""
    t = S.per_volume(scores, "dice")
    if not {"recipe", "unet", "gate"} <= set(t):
        return pd.DataFrame()
    t = t[["recipe", "unet", "gate"]].dropna()
    num, den = (t.recipe - t.unet).to_numpy(), (t.gate - t.unet).to_numpy()
    idx = np.random.default_rng(seed).integers(0, len(t), size=(n_boot, len(t)))
    ratios = num[idx].mean(axis=1) / den[idx].mean(axis=1)
    lo, hi = np.percentile(ratios, [2.5, 97.5])
    return pd.DataFrame([dict(n_vols=len(t), recipe_minus_unet=num.mean(), gate_minus_unet=den.mean(),
                              gap_closed=num.mean() / den.mean(), ci_low=lo, ci_high=hi,
                              share_boot_at_least_half=float((ratios >= 0.5).mean()))])


PAIRS = [("gate", "unet"), ("recipe", "unet"), ("gate", "scalar")] + [(w, "gate") for w in WIDTHS.values()]


def per_fold(scores: pd.DataFrame) -> pd.DataFrame:
    """Descriptive: each Dice comparison on one fold's out-of-fold volumes at a time (mean of the per-volume differences,
    a volume's Dice being the mean of its seeds), and the recipe gap closed per fold."""
    t = S.per_volume(scores, "dice")
    fold = scores.groupby("vol").split_set.first().str.extract(r"fold(\d)", expand=False).astype(int)
    t = t.join(fold.rename("fold"))
    rows = []
    for a, b in PAIRS:
        if not {a, b} <= set(t):
            continue
        for k, g in t.dropna(subset=[a, b]).groupby("fold"):
            row = dict(a=a, b=b, fold=int(k), n_vols=len(g), diff=float((g[a] - g[b]).mean()))
            if (a, b) == ("recipe", "unet") and "gate" in g:
                h = g.dropna(subset=["gate"])
                row["gap_closed"] = float((h.recipe - h.unet).mean() / (h.gate - h.unet).mean())
            rows.append(row)
    return pd.DataFrame(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description="supplementary 5-fold cross-validation at 8 volumes, 3 seeds")
    ap.add_argument("--scores", default=str(C.WORK / "analysis" / "cv_seeds" / "evaluate_ml" / "per_case.csv"))
    ap.add_argument("--out", default=str(C.WORK / "analysis" / "cv_seeds"))
    ap.add_argument("--min-seeds", type=int, default=len(SEEDS), help="volumes with fewer seeds are left out (checks only)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    scores = S.with_arm(S.load_scores(a.scores, "test", "raw"), cv8_arm)
    cov = coverage(scores)
    cov.to_csv(out / "coverage.csv", index=False)
    print(cov.to_string(index=False))
    scores = complete_volumes(scores, a.min_seeds)
    arm_means(scores).to_csv(out / "arms.csv", index=False)
    res = comparisons(scores)
    res.to_csv(out / "comparisons.csv", index=False)
    if len(res):
        print(res[["family", "a", "b", "n_vols", "diff", "ci_low", "ci_high", "a_better", "p", "p_holm"]]
              .round(4).to_string(index=False))
    widths = S.per_volume(scores, "dice")
    fr = S.friedman(widths[[c for c in ("w32", "w64", "gate", "w256") if c in widths]], "width")
    pd.DataFrame([fr] if fr else []).to_csv(out / "friedman.csv", index=False)
    gc = gap_closed(scores)
    gc.to_csv(out / "gap_closed.csv", index=False)
    if len(gc):
        print(gc.round(4).to_string(index=False))
    pf = per_fold(scores)
    pf.to_csv(out / "folds.csv", index=False)
    if len(pf):
        print(pf.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
