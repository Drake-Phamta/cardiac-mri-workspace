"""Does the GateFuse model rely on each encoder, and does spatial gating matter? (round 5, supplementary)

The 15 token-gate cross-validation models (runs_ml/cv_fold{0-4}_few_gate_s{0,1,2}, width 128) are run again on their
out-of-fold volumes with the gate g forced to a constant, F = g * P_dinov3 + (1 - g) * P_mricore as in heads_ml.py;
nothing is retrained. A volume's Dice is the mean over the 3 models of its fold (raw, threshold 0.5), 80 volumes.

  learned   the gate as trained
  g1        g = 1 everywhere (DINOv3 branch only)        g0   g = 0 everywhere (MRI-CORE branch only)
  g05       g = 0.5 everywhere (equal mix, no spatial gating)
  g010 ... g040   g = 0.1 ... 0.4; gmean   g = the model's own mean learned gate

  comparisons.csv   g1, g0, g05 - learned: paired Wilcoxon, bootstrap CI, Holm over the 3, and the reading
  conditions.csv    mean Dice per condition
  constants.csv     every constant g - learned (descriptive, no Holm)
  gate_stats.csv    per model: mean, SD and share above 0.5 of the learned gate, mean token norms of the two
                    projections and of the two gated terms, and the Dice drop with g = the model's mean gate
  gmean.csv         g = mean gate - learned, and the Spearman correlation of the mean gate with that drop

Reading rule, fixed before the inference ran: the model relies on a branch when forcing the other lowers Dice by at
least 0.005 with the whole CI below 0; spatial gating matters when g = 0.5 does so, and adds nothing measurable when
the CI of g = 0.5 - learned lies inside +-0.005.

  python code/gate_forcing.py --scores LA_WORK/analysis/dot5/gate/evaluate_ml/per_case.csv \
      LA_WORK/analysis/dot5/gate_gmean/evaluate_ml/per_case.csv LA_WORK/analysis/dot5/gate_sweep/evaluate_ml/per_case.csv \
      --gmean LA_WORK/infer_dot5/gate_gmean/gmean.json
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import stats_ml as S  # noqa: E402

MARGIN = 0.005
FORCED = [("g1", "MRI-CORE"), ("g0", "DINOv3"), ("g05", None)]
CONSTANTS = {"g0": "0", "g010": "0,1", "g020": "0,2", "g030": "0,3", "g040": "0,4", "g05": "0,5",
             "gmean": "mean of the learned gate", "g1": "1"}
NORMS = ("p_dinov3", "p_mricore", "term_dinov3", "term_mricore")


def condition(run: str) -> str:
    return run.split("__")[1]


def reading(row, branch) -> str:
    drop = row.diff <= -MARGIN and row.ci_high < 0
    if branch is not None:
        return f"relies on {branch}" if drop else f"no measurable reliance on {branch}"
    if drop:
        return "spatial gating matters"
    if row.ci_low > -MARGIN and row.ci_high < MARGIN:
        return "spatial gating adds nothing measurable"
    return "not enough evidence"


def main(argv=None):
    dot5 = C.WORK / "analysis" / "dot5"
    ap = argparse.ArgumentParser(description="forced gate values of the GateFuse cross-validation models")
    ap.add_argument("--scores", nargs="+", default=[str(dot5 / p / "evaluate_ml" / "per_case.csv")
                                                    for p in ("gate", "gate_gmean", "gate_sweep")])
    ap.add_argument("--gmean", default=str(C.WORK / "infer_dot5" / "gate_gmean" / "gmean.json"))
    ap.add_argument("--out", default=str(dot5 / "gate"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    scores = pd.concat([S.load_scores(p, "test", "raw") for p in a.scores], ignore_index=True)
    scores = scores.assign(arm=scores.run.map(condition), model_run=scores.run.str.split("__").str[0])
    table = S.per_volume(scores, "dice")

    cond = pd.DataFrame([dict(condition=c, n_vols=int(table[c].notna().sum()),
                              n_models=scores[scores.arm == c].model_run.nunique(), dice=table[c].mean())
                         for c, _ in [("learned", None)] + FORCED])
    cond.to_csv(out / "conditions.csv", index=False)

    comp = S.compare(table, [(c, "learned") for c, _ in FORCED], "forced_gate")
    comp["reading"] = [reading(r, b) for r, (_, b) in zip(comp.itertuples(), FORCED)]
    comp.to_csv(out / "comparisons.csv", index=False)

    const = S.compare(table, [(c, "learned") for c in CONSTANTS], "gate_constants_descriptive")
    const = const.drop(columns=["p_holm", "family_size"])
    const["g"] = const.a.map(CONSTANTS)
    const["ci_below_0"] = const.ci_high < 0
    const["inside_margin"] = (const.ci_low > -MARGIN) & (const.ci_high < MARGIN)
    const.to_csv(out / "constants.csv", index=False)

    stats = pd.DataFrame([dict(run=m["run"], g_mean=m["g_mean"], g_sd=m["g_sd"], share_above_half=m["share_above_half"],
                               **{k: m["mean_token_norm"][k] for k in NORMS})
                          for m in json.loads(Path(a.gmean).read_text(encoding="utf-8"))])
    per_run = scores.groupby(["model_run", "arm"]).dice.mean().unstack("arm")
    stats["dice_drop"] = stats.run.map(per_run["gmean"] - per_run["learned"])
    stats.to_csv(out / "gate_stats.csv", index=False)

    rho, p = spearmanr(stats.g_mean, stats.dice_drop)
    gm = S.compare(table, [("gmean", "learned")], "gate_level_descriptive")
    gm["spearman_gmean_vs_drop"], gm["spearman_p"] = float(rho), float(p)
    gm.to_csv(out / "gmean.csv", index=False)
    print(cond.round(4).to_string(index=False))
    print(comp[["a", "b", "diff", "ci_low", "ci_high", "p_holm", "reading"]].round(4).to_string(index=False))
    print(const[["a", "diff", "ci_low", "ci_high"]].round(4).to_string(index=False))
    print(f"Spearman mean gate vs Dice drop: {rho:.3f} (p {p:.4f})")


if __name__ == "__main__":
    main()
