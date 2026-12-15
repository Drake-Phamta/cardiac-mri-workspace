"""Does the GateFuse - U-Net gap depend on which volumes were labelled? (round 5, supplementary)

At n = 4, 8, 16 and 36 labelled volumes, three training sets each, seed 0, test Dice on the 20 test volumes of the
main split (raw, threshold 0.5):
  nested   runs_ml/lc_n<n>_<model>_s0 (the learning-curve set; at n = 8 night-1 runs/<model>_few_s0)
  draw1, draw2   runs_ml/lc_n<n>draw<d>_<model>_s0 (splits of make_subsets.py at n = 8, make_draws_dot5.py otherwise)

  sets.csv    per set: mean Dice of each model, gap = GateFuse - U-Net, 95 % bootstrap CI, paired Wilcoxon p
  by_n.csv    per n: the three gaps, whether they share a sign, how many CIs exclude 0 in that direction, their
              spread, and per model the spread of the mean Dice across the sets next to the seed SD of the nested
              set (3 seeds, from the learning curve)
  refit.csv   the power law of learning_curve.py refitted to the mean over the three sets at n = 4, 8, 16, 36
              (n = 72 has one set: the mean over its 3 seeds), with the crossover n* and its bootstrap

Reading rule, fixed before the runs: at a given n the direction of the gap does not depend on the draw when the three
gaps have the same sign and at least two CIs exclude 0 in that direction, depends on the draw when the signs differ,
otherwise unclear. Choosing the volumes matters more than the seed for a model when the spread of its mean Dice
across the sets exceeds twice the seed SD of the nested set.

  python code/lc_draws.py --scores LA_WORK/analysis/dot5/lc_draws/evaluate_ml/per_case.csv \
      --curve-scores LA_WORK/analysis/evaluate_ml/per_case.csv
"""
import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import learning_curve as L  # noqa: E402
import stats_ml as S  # noqa: E402

SIZES = (4, 8, 16, 36)
SETS = ("nested", "draw1", "draw2")


def set_of(r):
    """(n, set) of a seed-0 GateFuse or U-Net run with the base recipe, None for other runs."""
    if r.model not in L.MODELS or not S.is_default(r) or r.seed != 0:
        return None
    if r.split_set == "main" and r.n_train_vols == 8 and r.labels == "few":
        return 8, "nested"
    m = re.fullmatch(r"n(\d+)(?:_draw(\d))?", r.split_set)
    if m is None or int(m.group(1)) not in SIZES:
        return None
    return int(m.group(1)), f"draw{m.group(2)}" if m.group(2) else "nested"


def main(argv=None):
    ap = argparse.ArgumentParser(description="random training sets next to the nested learning-curve sets")
    ap.add_argument("--scores", default=str(C.WORK / "analysis" / "dot5" / "lc_draws" / "evaluate_ml" / "per_case.csv"))
    ap.add_argument("--curve-scores", default=str(S.SCORES), help="per_case.csv of the learning curve (all seeds)")
    ap.add_argument("--out", default=str(C.WORK / "analysis" / "dot5" / "lc_draws"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    scores = S.load_scores(a.scores, "test", "raw")
    key = [set_of(r) for r in scores.itertuples()]
    scores = scores.assign(n=[k[0] if k else None for k in key], set=[k[1] if k else None for k in key]).dropna(subset=["set"])
    scores = scores.assign(n=scores.n.astype(int), arm=scores.model + "_n" + scores.n.astype(str) + "_" + scores.set)
    table = S.per_volume(scores, "dice")

    rows = []
    for n in SIZES:
        for s in SETS:
            res = S.compare(table, [(f"gate_n{n}_{s}", f"unet_n{n}_{s}")], "set").iloc[0]
            rows.append(dict(n=n, set=s, n_vols=int(res.n_vols), gate=res.mean_a, unet=res.mean_b, gap=res["diff"],
                             ci_low=res.ci_low, ci_high=res.ci_high, gate_better=int(res.a_better), p=res.p))
    sets = pd.DataFrame(rows)
    sets.to_csv(out / "sets.csv", index=False)

    curve = S.with_arm(S.load_scores(a.curve_scores, "test", "raw"), L.lc_arm)
    seed_sd = curve.groupby(["arm", "seed"]).dice.mean().groupby("arm").std()
    by_n = []
    for n, g in sets.groupby("n", sort=False):
        sign = np.sign(g.gap.median())
        same = bool((np.sign(g.gap) == sign).all())
        excl = int(((g.ci_low > 0) if sign > 0 else (g.ci_high < 0)).sum())
        row = dict(n=n, gaps=" ".join(f"{x:+.4f}" for x in g.gap), same_sign=same, cis_excluding_0=excl,
                   gap_spread=g.gap.max() - g.gap.min(),
                   reading="does not depend on the draw" if same and excl >= 2 else
                   "depends on the draw" if not same else "unclear")
        for m in L.MODELS:
            spread = g[m].max() - g[m].min()
            sd = seed_sd[L.arm(m, n)]
            row.update({f"{m}_spread": spread, f"{m}_seed_sd": sd, f"{m}_draw_matters_more": bool(spread > 2 * sd)})
        by_n.append(row)
    pd.DataFrame(by_n).to_csv(out / "by_n.csv", index=False)

    mean_sets = scores.groupby(["vol", "model", "n"]).dice.mean().reset_index()
    dice = mean_sets.assign(arm=mean_sets.model + "_n" + mean_sets.n.astype(str)).pivot(index="vol", columns="arm",
                                                                                          values="dice")
    full = S.per_volume(curve[curve.arm.isin([L.arm(m, 72) for m in L.MODELS])], "dice")
    dice = dice.join(full)
    fit, cross, _ = L.fits(dice, L.boot_index(len(dice), S.N_BOOT))
    refit = pd.concat([fit.assign(table="fit"), cross.assign(table="crossover")], ignore_index=True)
    refit.to_csv(out / "refit.csv", index=False)
    print(sets.round(4).to_string(index=False))
    print(pd.DataFrame(by_n).round(4).to_string(index=False))
    print(refit.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
