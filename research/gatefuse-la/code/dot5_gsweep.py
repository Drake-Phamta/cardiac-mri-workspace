"""Descriptive check added after the round-5 results were known (NOT in night5_plan.json): more constant gates.

The plan forced g = 1, 0 and 0.5; dot5_gmean.py added g = each model's mean learned value. The best of those (g = 0)
still lost Dice, but no constant near the gate value inside the atrium (about 0.1 in section 4.3, measured on other
models) was tried. This sweeps g = 0.1, 0.2, 0.3, 0.4 so that the whole curve of Dice against the constant is known
before saying that no constant can replace the learned map. Same models, volumes and checks as dot5_infer.py.

Writes infer_dot5/gate_sweep/<run>__g010 ... __g040 (scored like the other cells).
  python code/dot5_gsweep.py [--device cuda] [--limit N]
Run from the package root with LA_WORK set.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import torch

from data import load_meta
from train_ml import Source, predict_volumes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dot5_infer import FOLDS, OUT, SEEDS, W, check_reproduces, force_gate, load_model, to_uint8, write_run  # noqa: E402

VALUES = (0.1, 0.2, 0.3, 0.4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--limit", type=int, default=None, help="smoke test: only the first N models")
    a = ap.parse_args()
    dev = torch.device(a.device)
    meta = load_meta()
    out_dir = OUT / ("gate_sweep" if not a.limit else "_smoke_gate_sweep")
    jobs = [W / "runs_ml" / f"cv_fold{k}_few_gate_s{s}" for k in FOLDS for s in SEEDS][:a.limit]
    src, log = None, []
    for i, run_dir in enumerate(jobs, 1):
        t0 = time.time()
        model, cfg = load_model(run_dir, dev)
        src = src or Source(cfg["model"])
        own, diff, share = check_reproduces(run_dir, model, src, meta, dev, False)
        for value in VALUES:
            m2, _ = load_model(run_dir, dev)
            probs, _ = predict_volumes(force_gate(m2, value), src, meta, list(own), dev, False)
            tag = f"g{int(round(value * 100)):03d}"
            write_run(out_dir / f"{run_dir.name}__{tag}", run_dir, cfg, Path(cfg["split_file"]).stem + f"_{tag}",
                      to_uint8(probs), dict(dot5_condition=tag, forced_gate=value))
        log.append(dict(run=run_dir.name, check_max_diff=diff, check_threshold_flips=share,
                        sec=round(time.time() - t0, 1)))
        print(f"[{i}/{len(jobs)}] {run_dir.name}: reproduced (max {diff} grey level), "
              f"{len(VALUES)} constants, {log[-1]['sec']} s", flush=True)
    (out_dir / "sweep_log.json").write_text(json.dumps(log, indent=1))
    print("done", out_dir)


if __name__ == "__main__":
    main()
