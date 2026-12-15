"""Descriptive check added after seeing the round-5c result (NOT in night5_plan.json): the gate fixed at the model's
own mean learned value, to tell the level of g from its variation over positions in the g = 0.5 result.

g = 0.5 differs from the learned gate in two ways: its average level and the lack of variation over positions. This
script keeps the level and removes only the variation. For each of the 15 token-gate fold models
(runs_ml/cv_fold{0-4}_few_gate_s{0,1,2}):
  1. predict its own out-of-fold volumes with the learned gate; the prediction must match pred_test.npz as in
     dot5_infer.py (else stop);
  2. g_mean = mean of the learned g over every token of every slice of those volumes (no labels are used);
  3. predict again with g fixed to g_mean everywhere (projections and decoder untouched, as in dot5_infer.py).
Writes infer_dot5/gate_gmean/<run>__gmean (scored like the other cells) and infer_dot5/gate_gmean/gmean.json (per
model: g_mean, SD of g over tokens, share of tokens with g > 0.5, per-volume mean g, and the mean per-token L2 norm of
the two projections P_dinov3, P_mricore and of the two terms g * P_dinov3, (1 - g) * P_mricore that the decoder sums).
The learned pass computes the gate exactly as models.FusionDecoder.fuse (mode "gate") does, only recording the norms;
the check against pred_test.npz confirms that.

  python code/dot5_gmean.py [--device cuda] [--limit N]
Run from the package root with LA_WORK set.
"""
import argparse
import json
import sys
import time
import types
from pathlib import Path

import numpy as np
import torch

from data import load_meta
from train_ml import Source, predict_volumes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dot5_infer import FOLDS, OUT, SEEDS, W, force_gate, load_model, to_uint8, write_run  # noqa: E402


def recording(model, rec):
    """The learned token gate as in models.FusionDecoder.fuse (mode 'gate'), recording per-token L2 norms."""
    def fuse(self, f_g, f_m):
        pg, pm = self.proj_g(f_g), self.proj_m(f_m)
        g = torch.sigmoid(self.gate(torch.cat([pg, pm], 1)))
        for key, t in (("p_dinov3", pg), ("p_mricore", pm), ("term_dinov3", g * pg), ("term_mricore", (1 - g) * pm)):
            n = t.float().norm(dim=1)
            rec[key][0] += float(n.sum())
            rec[key][1] += n.numel()
        return g * pg + (1 - g) * pm, g
    model.fuse = types.MethodType(fuse, model)
    return model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--limit", type=int, default=None, help="smoke test: only the first N models")
    a = ap.parse_args()
    dev = torch.device(a.device)
    meta = load_meta()
    out_dir = OUT / ("gate_gmean" if not a.limit else "_smoke_gate_gmean")
    jobs = [W / "runs_ml" / f"cv_fold{k}_few_gate_s{s}" for k in FOLDS for s in SEEDS][:a.limit]
    src, stats = None, []
    for i, run_dir in enumerate(jobs, 1):
        t0 = time.time()
        model, cfg = load_model(run_dir, dev)
        src = src or Source(cfg["model"])
        saved = np.load(run_dir / "pred_test.npz")
        vols = list(saved.files)
        rec = {k: [0.0, 0] for k in ("p_dinov3", "p_mricore", "term_dinov3", "term_mricore")}
        probs, gates = predict_volumes(recording(model, rec), src, meta, vols, dev, False)
        norms = {k: s / max(c, 1) for k, (s, c) in rec.items()}
        new = to_uint8(probs)
        worst_diff = max(int(np.abs(new[v].astype(np.int16) - saved[v].astype(np.int16)).max()) for v in vols)
        worst_flip = max(float(((new[v] >= 128) != (saved[v] >= 128)).mean()) for v in vols)
        if worst_diff > 3 or worst_flip > 0.0005:
            sys.exit(f"{run_dir.name}: re-prediction differs from pred_test.npz ({worst_diff} grey levels, "
                     f"{worst_flip:.4%} flips)")
        allg = np.concatenate([gates[v].astype(np.float32).ravel() for v in vols])
        g_mean = float(allg.mean())
        m2, _ = load_model(run_dir, dev)
        forced, _ = predict_volumes(force_gate(m2, g_mean), src, meta, vols, dev, False)
        write_run(out_dir / f"{run_dir.name}__gmean", run_dir, cfg, Path(cfg["split_file"]).stem + "_gmean",
                  to_uint8(forced), dict(dot5_condition="gmean", forced_gate=g_mean))
        stats.append(dict(run=run_dir.name, g_mean=g_mean, g_sd=float(allg.std()), share_above_half=float((allg > 0.5).mean()),
                          per_volume={v: float(gates[v].astype(np.float32).mean()) for v in vols},
                          mean_token_norm=norms,
                          check_max_diff=worst_diff, check_threshold_flips=worst_flip, sec=round(time.time() - t0, 1)))
        print(f"[{i}/{len(jobs)}] {run_dir.name}: reproduced (max {worst_diff} grey level), g_mean {g_mean:.4f}, "
              f"sd {allg.std():.4f}, share > 0.5 {(allg > 0.5).mean():.3f}, norms "
              + ", ".join(f"{k} {v:.3f}" for k, v in norms.items()) + f", {stats[-1]['sec']} s", flush=True)
    (out_dir / "gmean.json").write_text(json.dumps(stats, indent=1))
    print("done", out_dir)


if __name__ == "__main__":
    main()
