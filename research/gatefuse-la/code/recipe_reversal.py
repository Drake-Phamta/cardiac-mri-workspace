"""Why did the U-Net recipe lose on the old test volumes and win over the CV folds? (round 5, supplementary)

The recipe (U-Net, BCE + Dice, augmentation on) lost to the base U-Net on the 20 test volumes of the main split and won
on the 80 out-of-fold volumes of round 4. A 2 x 2 design separates the training set from the evaluation set:

  A  fixed 8 volumes (runs_ml/recipe_bce_dice_augon_s*, runs/unet_few_s*), old 20 test volumes, 3 models per arm
  B  each fold's 8 volumes (runs_ml/cv_fold{0-4}_few_{recipe,unet}_s*), old 20 test volumes, 15 models per arm
  C  fixed 8 volumes (as A), the 64 volumes of the 80-volume pool that are neither its training nor its
     validation volumes, 3 models per arm
  D  each fold's 8 volumes, the 80 out-of-fold volumes (round 4), 15 models per arm

A volume's Dice is the mean over the models of an arm (raw, threshold 0.5). Per cell: recipe - U-Net over volumes,
95 % bootstrap CI, paired Wilcoxon; "better" when the CI lies above 0, "worse" below 0, otherwise no clear difference.

  cells.csv          the four cells
  decomposition.csv  B - A, D(64) - C (training set) and C - A, D(64) - B (evaluation set); D(64) = D on C's 64 volumes
  folds_B.csv        cell B one fold at a time (3 models per arm)
  one_volume.csv     the volume with the largest loss in A, and each difference without it
  reading.txt        the reading rule, fixed before the inference ran: training-set explanation when A and C are not
                     better while B and D are; evaluation-set explanation when A and B are not better while C and D are

  python code/recipe_reversal.py --scores LA_WORK/analysis/dot5/recipe_reversal/evaluate_ml/per_case.csv \
      --cv-scores LA_WORK/analysis/cv_seeds/evaluate_ml/per_case.csv
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
import stats_ml as S  # noqa: E402

CELLS = {"A": ("fixed 8 volumes", "old 20 test volumes"), "B": ("each fold's 8 volumes", "old 20 test volumes"),
         "C": ("fixed 8 volumes", "64 pool volumes"), "D": ("each fold's 8 volumes", "80 out-of-fold volumes")}


def arm(r):
    return "recipe" if r.aug == "on" else "unet"


def unet_rows(scores):
    s = scores[(scores.model == "unet") & (scores.loss == "bce_dice") & (scores.unet_base == 16)]
    return s.assign(arm=[arm(r) for r in s.itertuples()])


def verdict(row) -> str:
    return "better" if row.ci_low > 0 else "worse" if row.ci_high < 0 else "no clear difference"


def cell(rows):
    """recipe vs unet on one set of rows: the compare row with the model counts and the verdict."""
    table = S.per_volume(rows, "dice")
    res = S.compare(table, [("recipe", "unet")], "cell").iloc[0]
    models = rows.groupby("arm").run.nunique()
    return dict(n_vols=int(res.n_vols), models_recipe=int(models["recipe"]), models_unet=int(models["unet"]),
                recipe=res.mean_a, unet=res.mean_b, diff=res["diff"], ci_low=res.ci_low, ci_high=res.ci_high,
                recipe_better=int(res.a_better), p=res.p, verdict=verdict(res)), table


def reading(v) -> str:
    good = {k: v[k] == "better" for k in v}
    if not good["A"] and not good["C"] and good["B"] and good["D"]:
        return "training set: the fixed 8 volumes are unfavourable to the recipe on both evaluation sets"
    if not good["A"] and not good["B"] and good["C"] and good["D"]:
        return "evaluation set: the recipe is better on the larger evaluation set whatever it was trained on"
    return "mixed: " + ", ".join(f"{k} {v[k]}" for k in sorted(v))


def main(argv=None):
    ap = argparse.ArgumentParser(description="the 2 x 2 design behind the recipe reversal")
    dot5 = C.WORK / "analysis" / "dot5"
    ap.add_argument("--scores", default=str(dot5 / "recipe_reversal" / "evaluate_ml" / "per_case.csv"))
    ap.add_argument("--cv-scores", default=str(C.WORK / "analysis" / "cv_seeds" / "evaluate_ml" / "per_case.csv"))
    ap.add_argument("--out", default=str(dot5 / "recipe_reversal"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    s = unet_rows(S.load_scores(a.scores, "test", "raw"))
    cv = unet_rows(S.load_scores(a.cv_scores, "test", "raw"))
    rows = {"A": s[s.split_set == "main"], "B": s[s.split_set == "eval_test20"],
            "C": s[s.split_set == "eval_pool64"], "D": cv[cv.split_set.str.startswith("fold")]}
    cells, tables = [], {}
    for name, r in rows.items():
        res, tables[name] = cell(r)
        cells.append(dict(cell=name, train=CELLS[name][0], evaluate=CELLS[name][1], **res))
    cells = pd.DataFrame(cells)
    cells.to_csv(out / "cells.csv", index=False)
    diff = cells.set_index("cell")["diff"]

    d64 = S.compare(tables["D"].loc[tables["D"].index.isin(tables["C"].index)], [("recipe", "unet")], "d64").iloc[0]
    parts = [("training set, old 20 volumes", "B - A", diff["B"] - diff["A"]),
             ("training set, 64 volumes", "D(64) - C", d64["diff"] - diff["C"]),
             ("evaluation set, fixed 8 volumes", "C - A", diff["C"] - diff["A"]),
             ("evaluation set, each fold's 8 volumes", "D(64) - B", d64["diff"] - diff["B"])]
    pd.DataFrame([dict(part=p, formula=f, value=v, d64_n_vols=int(d64.n_vols), d64_diff=d64["diff"],
                       d64_ci_low=d64.ci_low, d64_ci_high=d64.ci_high) for p, f, v in parts]) \
        .to_csv(out / "decomposition.csv", index=False)

    b = rows["B"].assign(fold=rows["B"].run.str.extract(r"cv_fold(\d)_", expand=False).astype(int))
    folds, fold_tables = [], {}
    for k, r in b.groupby("fold"):
        res, fold_tables[k] = cell(r)
        folds.append(dict(fold=k, **res))
    pd.DataFrame(folds).to_csv(out / "folds_B.csv", index=False)

    d_a = tables["A"]["recipe"] - tables["A"]["unet"]
    vol = d_a.idxmin()
    one = []
    for name, t in [("A", tables["A"])] + [(f"B fold {k}", t) for k, t in fold_tables.items()]:
        d = t["recipe"] - t["unet"]
        one.append(dict(cell=name, vol=vol, vol_diff=d[vol], diff_all=d.mean(), diff_without=d.drop(vol).mean()))
    pd.DataFrame(one).to_csv(out / "one_volume.csv", index=False)

    text = reading(dict(zip(cells.cell, cells.verdict)))
    (out / "reading.txt").write_text(text + "\n", encoding="utf-8")
    print(cells[["cell", "n_vols", "recipe", "unet", "diff", "ci_low", "ci_high", "verdict"]].round(4).to_string(index=False))
    print(text)


if __name__ == "__main__":
    main()
