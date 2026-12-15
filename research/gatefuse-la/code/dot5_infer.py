"""Round 5 inference (no training): predictions of already-trained models on other volumes or with a forced gate.

  cellB   cell B of recipe_reversal.py: the 30 fold models cv_fold{0-4}_few_{recipe,unet}_s{0,1,2} on the 20 main
          test volumes
  cellC   cell C of recipe_reversal.py: the 6 fixed-8-volume models (runs_ml/recipe_bce_dice_augon_s{0,1,2},
          runs/unet_few_s{0,1,2}) on the 64 pool volumes that are neither their training nor the main validation volumes
  gate    gate_forcing.py: the 15 token-gate fold models cv_fold{0-4}_few_gate_s{0,1,2} on their own out-of-fold
          volumes with the gate as learned and forced to g = 1, 0, 0.5 (F = g * P_dinov3 + (1 - g) * P_mricore)

Every output folder looks like a run folder (config.json copied from the source run with the evaluation set as
split_file, summary.json, pred_test.npz in the train_ml.py format) under LA_WORK/infer_dot5/<cell>/, so that
evaluate_ml.py scores it exactly like every other run. The prediction code is train_ml.py's own (predict_volumes).

Correctness check (always on): before predicting anything new, each model re-predicts the volumes of its own
pred_test.npz and the result must match the saved predictions: no voxel more than 3 grey levels (of 255) apart, and
at most 0.05 % of voxels on the other side of the 0.5 threshold (float arithmetic is not bit-reproducible across
devices: the CPU smoke test saw 1-2 levels on < 0.001 % of voxels; a wrong model, input scaling or crop would differ
by tens of levels). Otherwise the script stops. In the gate cell the "learned" condition is that same re-prediction.

  python code/dot5_infer.py cellB|cellC|gate [--device cuda] [--limit N] [--vols N]   (--limit/--vols: smoke test only)
Run from the package root with LA_WORK set; step 6 of README.md shows how the outputs are scored.
"""
import argparse
import json
import shutil
import sys
import time
import types
from pathlib import Path

import numpy as np
import torch

import config as C
from data import load_meta, load_splits
from heads_ml import FUSIONS
from models import FusionDecoder, UNet2D
from train_ml import Source, predict_volumes

W = C.WORK
OUT = W / "infer_dot5"
SPL = W / "splits"
FOLDS = range(5)
SEEDS = (0, 1, 2)


def eval_sets():
    splits = load_splits()
    n8 = json.loads((SPL / "n8.json").read_text(encoding="utf-8"))
    assert splits["test"] == n8["test"] and splits["val"] == n8["val"], "main lists differ from splits/n8.json"
    pool = sorted({v for k in FOLDS for v in json.loads((SPL / f"fold{k}_few.json").read_text())["test"]})
    assert len(pool) == 80 and not set(pool) & set(splits["test"])
    pool64 = [v for v in pool if v not in set(n8["train"]) | set(splits["val"])]
    assert len(pool64) == 64, len(pool64)
    for name, vols in (("eval_test20", splits["test"]), ("eval_pool64", pool64)):
        path = SPL / f"{name}.json"
        text = json.dumps(dict(train=[], val=[], test=vols), indent=1)
        if path.exists() and path.read_text() != text:
            sys.exit(f"{path} exists with other content")
        path.write_text(text)
    return splits["test"], pool64


def load_model(run_dir: Path, dev):
    cfg = json.loads((run_dir / "config.json").read_text(encoding="utf-8"))
    if cfg["model"] == "unet":
        model = UNet2D(base=cfg["unet_base"])
    elif cfg["model"] == "gate":
        model = FUSIONS[cfg.get("fusion", "token")](cfg["width"])
    else:
        model = FusionDecoder(cfg["model"], width=cfg["width"])
    model.load_state_dict(torch.load(run_dir / "best.pt", map_location=dev, weights_only=True))
    return model.to(dev).eval(), cfg


def force_gate(model, value):
    """Replace the learned token gate by a constant; the projections and the decoder are untouched."""
    def fuse(self, f_g, f_m):
        pg, pm = self.proj_g(f_g), self.proj_m(f_m)
        g = torch.full_like(pg[:, :1], float(value))
        return g * pg + (1 - g) * pm, g
    model.fuse = types.MethodType(fuse, model)
    return model


def to_uint8(probs):
    return {v: np.rint(p.astype(np.float32) * 255).astype(np.uint8) for v, p in probs.items()}


def check_reproduces(run_dir, model, src, meta, dev, unet, vols_limit=None):
    """Re-predict the run's own saved test volumes; stop unless they match. Returns the re-predictions."""
    saved = np.load(run_dir / "pred_test.npz")
    vols = saved.files[:vols_limit] if vols_limit else saved.files
    probs, _ = predict_volumes(model, src, meta, vols, dev, unet)
    new = to_uint8(probs)
    worst_flip, worst_diff = 0.0, 0
    for v in vols:
        d = np.abs(new[v].astype(np.int16) - saved[v].astype(np.int16))
        worst_diff = max(worst_diff, int(d.max()))
        worst_flip = max(worst_flip, float(((new[v] >= 128) != (saved[v] >= 128)).mean()))
    if worst_diff > 3 or worst_flip > 0.0005:
        sys.exit(f"{run_dir.name}: re-prediction differs from pred_test.npz (max {worst_diff} grey levels, "
                 f"{worst_flip:.4%} of voxels across the threshold): the inference path is not the training one")
    return new, worst_diff, worst_flip


def write_run(dst: Path, src_run: Path, cfg: dict, eval_name: str, preds: dict, note: dict):
    dst.mkdir(parents=True, exist_ok=True)
    out_cfg = dict(cfg, split_file=str(SPL / f"{eval_name}.json"), source_run=str(src_run), **note)
    (dst / "config.json").write_text(json.dumps(out_cfg, indent=1))
    np.savez_compressed(dst / "pred_test.npz", **preds)
    shutil.copy(src_run / "summary.json", dst / "summary.json")   # evaluate_ml.py scores finished runs only


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cell", choices=["cellB", "cellC", "gate"])
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--limit", type=int, default=None, help="smoke test: only the first N models")
    ap.add_argument("--vols", type=int, default=None, help="smoke test: only the first N volumes")
    a = ap.parse_args()
    dev = torch.device(a.device)
    test20, pool64 = eval_sets()
    meta = load_meta()
    out_dir = OUT / a.cell if not a.limit else OUT / f"_smoke_{a.cell}"
    log = []

    if a.cell == "cellB":
        jobs = [(W / "runs_ml" / f"cv_fold{k}_few_{arm}_s{s}", "eval_test20", test20)
                for arm in ("recipe", "unet") for k in FOLDS for s in SEEDS]
    elif a.cell == "cellC":
        jobs = [(W / "runs_ml" / f"recipe_bce_dice_augon_s{s}", "eval_pool64", pool64) for s in SEEDS] + \
               [(W / "runs" / f"unet_few_s{s}", "eval_pool64", pool64) for s in SEEDS]
    else:
        jobs = [(W / "runs_ml" / f"cv_fold{k}_few_gate_s{s}", None, None) for k in FOLDS for s in SEEDS]
    jobs = jobs[:a.limit] if a.limit else jobs

    sources = {}
    for i, (run_dir, eval_name, vols) in enumerate(jobs, 1):
        t0 = time.time()
        model, cfg = load_model(run_dir, dev)
        unet = cfg["model"] == "unet"
        src = sources.setdefault(cfg["model"], Source(cfg["model"]))
        own, diff, share = check_reproduces(run_dir, model, src, meta, dev, unet, a.vols)
        entry = dict(run=run_dir.name, check_max_diff=diff, check_threshold_flips=share)
        if a.cell == "gate":
            write_run(out_dir / f"{run_dir.name}__learned", run_dir, cfg, Path(cfg["split_file"]).stem + "_learned",
                      own, dict(dot5_condition="learned"))
            for value, tag in ((1.0, "g1"), (0.0, "g0"), (0.5, "g05")):
                m2, _ = load_model(run_dir, dev)
                probs, _ = predict_volumes(force_gate(m2, value), src, meta, list(own), dev, False)
                write_run(out_dir / f"{run_dir.name}__{tag}", run_dir, cfg, Path(cfg["split_file"]).stem + f"_{tag}",
                          to_uint8(probs), dict(dot5_condition=tag, forced_gate=value))
        else:
            target = vols[:a.vols] if a.vols else vols
            probs, _ = predict_volumes(model, src, meta, target, dev, unet)
            write_run(out_dir / f"{run_dir.name}__{eval_name}", run_dir, cfg, eval_name, to_uint8(probs),
                      dict(dot5_cell=a.cell))
        entry["sec"] = round(time.time() - t0, 1)
        log.append(entry)
        print(f"[{i}/{len(jobs)}] {run_dir.name}: own predictions reproduced (max {diff} grey level, "
              f"{share:.4%} of voxels across 0.5), {entry['sec']} s", flush=True)
    (out_dir / "infer_log.json").write_text(json.dumps(log, indent=1))
    print("done", out_dir)


if __name__ == "__main__":
    main()
