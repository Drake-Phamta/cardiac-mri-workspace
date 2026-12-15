from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import cv_seeds as V


def run(**kw):
    base = dict(split_set="fold2_few", seed=1, model="gate", fusion="token", width=128, loss="bce_dice", aug="none")
    return SimpleNamespace(**dict(base, **kw))


def test_arms_of_the_fold_runs():
    assert V.cv8_arm(run()) == "gate"
    assert V.cv8_arm(run(model="unet", fusion="none")) == "unet"
    assert V.cv8_arm(run(model="unet", fusion="none", aug="on")) == "recipe"
    assert V.cv8_arm(run(fusion="scalar")) == "scalar"
    assert V.cv8_arm(run(width=32)) == "w32" and V.cv8_arm(run(width=256)) == "w256"


def test_runs_outside_the_block_have_no_arm():
    assert V.cv8_arm(run(split_set="main")) is None
    assert V.cv8_arm(run(split_set="fold2_full")) is None
    assert V.cv8_arm(run(seed=3)) is None
    assert V.cv8_arm(run(fusion="channel")) is None
    assert V.cv8_arm(run(model="unet", fusion="none", loss="soft_dice")) is None
    assert V.cv8_arm(run(fusion="scalar", width=64)) is None


def scores(arm_shift, seeds=(0, 1, 2), n_vols=10):
    rng = np.random.default_rng(0)
    base = rng.uniform(0.75, 0.9, n_vols)
    rows = []
    for arm, shift in arm_shift.items():
        for s in seeds:
            for i, b in enumerate(base):
                rows.append(dict(arm=arm, run=f"{arm}_s{s}", seed=s, vol=f"v{i}", dice=b + shift, hd95=10 - 100 * shift))
    return pd.DataFrame(rows)


def test_volumes_missing_a_seed_are_left_out():
    df = scores({"gate": 0.03})
    df = df[~((df.seed == 2) & (df.vol == "v3"))]
    kept = V.complete_volumes(df)
    assert "v3" not in set(kept.vol) and kept.vol.nunique() == 9
    assert V.complete_volumes(df, need=2).vol.nunique() == 10


def test_gap_closed_is_the_ratio_of_mean_differences():
    gc = V.gap_closed(scores({"unet": 0.0, "gate": 0.04, "recipe": 0.01})).iloc[0]
    assert gc.gap_closed == pytest.approx(0.25)
    assert gc.ci_low == pytest.approx(0.25) and gc.ci_high == pytest.approx(0.25)
    assert gc.share_boot_at_least_half == 0.0


def test_comparisons_cover_every_declared_family():
    res = V.comparisons(scores({"unet": 0.0, "gate": 0.04, "recipe": 0.01, "scalar": 0.035,
                                "w32": 0.038, "w64": 0.041, "w256": 0.04}))
    assert set(res.family) == {"gate_vs_unet_dice", "gate_vs_unet_hd95", "recipe_vs_unet", "fusion", "fusion_hd95", "width"}
    width = res[res.family == "width"]
    assert len(width) == 3 and (width.family_size == 3).all()
    gate = res[res.family == "gate_vs_unet_dice"].iloc[0]
    assert gate["diff"] == pytest.approx(0.04) and gate.a_better == 10


def test_per_fold_splits_each_comparison_by_the_fold_of_the_volume():
    df = scores({"unet": 0.0, "gate": 0.04, "recipe": 0.01})
    df["split_set"] = ["fold0_few" if int(v[1:]) < 5 else "fold1_few" for v in df.vol]
    df.loc[(df.arm == "recipe") & (df.split_set == "fold1_few"), "dice"] += 0.02     # recipe better on fold 1 only
    pf = V.per_fold(df)
    rec = pf[(pf.a == "recipe") & (pf.b == "unet")].set_index("fold")
    assert list(rec.n_vols) == [5, 5]
    assert rec.loc[0, "diff"] == pytest.approx(0.01) and rec.loc[1, "diff"] == pytest.approx(0.03)
    assert rec.loc[0, "gap_closed"] == pytest.approx(0.25) and rec.loc[1, "gap_closed"] == pytest.approx(0.75)
    gate = pf[(pf.a == "gate") & (pf.b == "unet")]
    assert len(gate) == 2 and np.allclose(gate["diff"], 0.04)
