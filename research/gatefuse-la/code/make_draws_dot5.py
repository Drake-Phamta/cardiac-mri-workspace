"""Split files for round 5: two random training sets at n = 4, 16 and 36, drawn exactly as make_subsets.py
draws its two 8-volume sets (numpy default_rng(seed).choice(72, size=n, replace=False), seeds 1 and 2, sorted
indices into the main training list; val and test are the main lists unchanged).

Before writing anything it regenerates n8_draw1 / n8_draw2 with the same function and stops unless both equal the
files used in night 3 byte for byte, so the new sets come from the same rule. Existing files are never overwritten.

Writes into LA_WORK/splits/:

  python code/make_draws_dot5.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
from data import load_splits  # noqa: E402

SPL = C.WORK / "splits"
SEEDS = (1, 2)
SIZES = (4, 16, 36)


def draw(train, n, seed):
    pick = np.random.default_rng(seed).choice(len(train), size=n, replace=False)
    return [train[i] for i in sorted(pick)]


def main():
    splits = load_splits()
    train = splits["train"]
    assert len(train) == 72, len(train)
    for seed in SEEDS:  # same rule as make_subsets.py -> must reproduce the night-3 files exactly
        want = json.dumps(dict(train=draw(train, 8, seed), val=splits["val"], test=splits["test"]), indent=1)
        have = (SPL / f"n8_draw{seed}.json").read_text()
        if want != have:
            sys.exit(f"n8_draw{seed}: regenerated content differs from the existing file: stopping")
        print(f"n8_draw{seed}.json reproduced byte for byte")
    for n in SIZES:
        for seed in SEEDS:
            out = SPL / f"n{n}_draw{seed}.json"
            vols = draw(train, n, seed)
            text = json.dumps(dict(train=vols, val=splits["val"], test=splits["test"]), indent=1)
            if out.exists():
                if out.read_text() != text:
                    sys.exit(f"{out} exists with other content: stopping")
                print(f"{out.name} already there, same content")
                continue
            out.write_text(text)
            nested = set(train[:n])
            print(f"{out.name}: {len(vols)} volumes, {len(nested & set(vols))} shared with the nested n{n} set")


if __name__ == "__main__":
    main()
