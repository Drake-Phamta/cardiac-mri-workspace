import numpy as np

import triage as T


def test_oracle_order_closes_the_whole_gap():
    dice = np.array([0.9, 0.6, 0.8, 0.95, 0.7])
    assert T.gap_closed(1 - dice, 1 - dice) == 1.0


def test_reversed_order_is_worse_than_chance():
    dice = np.array([0.9, 0.6, 0.8, 0.95, 0.7])
    assert T.gap_closed(1 - dice, dice) < 0


def test_selective_risks_are_running_means():
    np.testing.assert_allclose(T.selective_risks([0.1, 0.3, 0.2], np.array([0, 1, 2])), [0.1, 0.2, 0.2])


def test_coverage_counts_the_poor_volumes_in_the_flagged_part():
    dice = np.array([0.95, 0.9, 0.8, 0.7])          # two poor volumes (< 0.85)
    score = np.array([0.0, 0.1, 0.2, 0.3])          # disagreement grows as Dice falls
    t = T.coverage_table(dice, score, coverages=(0.5,))
    assert t.poor_caught.iloc[0] == 2 and t.poor_caught_share.iloc[0] == 1.0
    assert t.mean_dice_kept.iloc[0] == np.mean([0.95, 0.9])
