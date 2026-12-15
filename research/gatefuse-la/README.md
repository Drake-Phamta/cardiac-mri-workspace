# GateFuse-LA: left atrium segmentation with few labels

Source code and results of the Machine Learning course project, class E23TTNT01, group 04, topic “The Effect of the
Amount of Labelled Data on Left Atrium Segmentation Models for Cardiac MRI”. The overall question: when only a few
volumes are labelled, does GateFuse segment the left atrium on LGE-MRI better than a 2D U-Net trained from scratch, and
why?

GateFuse is a model the group built earlier. Two frozen ViT-B/16 encoders (DINOv3, trained on natural images, and
MRI-CORE, trained on MRI) give two 32 × 32 feature maps for each axial slice. A learned gate, computed per token, mixes
the two maps: F = g · P_DINOv3 + (1 − g) · P_MRI-CORE; a lightweight decoder produces the mask, and morphological
post-processing cleans the 3D mask. The baselines are a 2D U-Net trained from scratch and a classical method (Otsu
threshold with morphology).

## Four questions

The data split is fixed: 72 training, 8 validation and 20 test volumes (`prep/splits.json`, called `main` in the code
and in the result tables). `few` is the first 8 volumes of the training list, `full` is all 72. The 5-fold
cross-validation uses the 80 volumes outside the test set. The base recipe is the `train_ml.py` default: `bce_dice`
loss, no data augmentation, token gate, head width 128.

In the code and in `results/`, the crossover point that the report calls n_c is named `n*` (`n_star`).

| Part (member) | Question | Code (`code/`) | Results (`results/`) |
|---|---|---|---|
| 1. Learning curve and post-processing vs n (Nguyen Gia Duc Trung) | How does the GateFuse − U-Net gap change as the number of labelled volumes n grows (4, 8, 16, 36, 72), and does it depend on which volumes are chosen for labelling? Does post-processing help less when n is large? | `make_subsets.py`, `make_draws_dot5.py`, `learning_curve.py`, `pp_vs_n.py`, `lc_draws.py` | `learning_curve/`, `pp_vs_n/`, `lc_draws/` |
| 2. U-Net training recipes (Be Quoc Khanh) | Do the loss function and data augmentation narrow the gap between U-Net and GateFuse at 8 volumes? Why does the conclusion reverse between the 20-volume test set and the 80 out-of-fold volumes? | `losses.py`, `augment.py`, `recipe_report.py`, `recipe_reversal.py`, `dot5_infer.py` | `recipe_report/`, `recipe_reversal/` |
| 3. Gate type and head width (Vu Hung Anh) | Is the 32 × 32 token gate better than a scalar gate (one value per image) or a channel gate? Does the head width (32 to 256) matter? Which encoder does the model rely on when the gate is forced to a constant? | `heads_ml.py`, `gate_analysis.py`, `gate_forcing.py`, `dot5_infer.py`, `dot5_gmean.py`, `dot5_gsweep.py` | `gate_analysis/`, `gate_forcing/` |
| 4. Cross-validation, calibration and seed disagreement (Pham Tuan Anh) | On the 80 out-of-fold volumes, does the 95% confidence interval of the GateFuse − U-Net difference exclude 0? Are the predicted probabilities well calibrated, and does the disagreement between seeds flag poor volumes in advance? | `make_folds.py`, `evaluate_ml.py`, `stats_ml.py`, `calibration.py`, `cv_seeds.py`, `triage.py` | `evaluate_ml/`, `stats_ml/`, `calibration/`, `cv_seeds/`, `triage/` |

`train_ml.py` is shared by all four parts; it loads `losses.py`, `augment.py` and `heads_ml.py`. Every analysis script
uses `stats_ml.py`: Wilcoxon tests paired by volume, Holm correction within each family of comparisons, bootstrap
confidence intervals with 10,000 resamples (seed 0), and the Friedman test with Kendall's W.

The runs were done in five rounds, called night 1 to night 5 in the code and in `plans/`; names containing `dot5` belong
to Round 5. Round 1 consists of the runs of the original model (`runs/`), Rounds 2 and 3 are the main experiments of the
four parts, Round 4 (`cv_seeds/`) repeats every 8-volume comparison on the 80 out-of-fold volumes with 3 seeds, and
Round 5 consists of four supplementary analyses (`lc_draws/`, `recipe_reversal/`, `gate_forcing/`, `triage/`). Rounds 4
and 5 were added after the results of the earlier rounds were known and are reported as supplementary analyses. The run
lists of Rounds 2 to 5 were written before the runs started and are in `plans/`; the plans of Rounds 4 and 5 also record
the analysis method and the reading rule (key `analysis_plan`).

## Folder structure

```
code/
  original GateFuse code:
    config.py, data.py, data_prep.py, encoders.py, extract_features.py, models.py, train.py, classical.py,
    postprocess.py, metrics.py, evaluate.py, analysis.py, benchmark.py, figures.py, make_tables.py,
    make_samples.py, demo.py, make_video.py, make_pptx.py
  Machine Learning course experiments:
    train_ml.py          copy of train.py with --split-file, --loss, --aug and --fusion added; --out is required
    make_subsets.py      split files for the learning curve (n = 4, 8, 16, 36, 72 and two random draws of 8 volumes)
    make_draws_dot5.py   two random draws at n = 4, 16, 36 (Round 5), by the same rule as make_subsets.py
    make_folds.py        split files for the 5-fold cross-validation
    losses.py            loss functions by name: bce_dice, soft_dice, focal_tversky
    augment.py           data augmentation for U-Net, run on the training device
    heads_ml.py          gate types by name: token, scalar, channel
    evaluate_ml.py       scores every run after each post-processing variant
    stats_ml.py          paired tests, Holm, bootstrap, Friedman; the cross-validation question
    calibration.py       ECE, Brier score, temperature scaling, disagreement between seeds
    learning_curve.py    learning curve, gap by n, power-law fits and the crossover point
    pp_vs_n.py           gain from post-processing by n
    recipe_report.py     six U-Net training recipes at 8 volumes, the chosen recipe at 72 volumes
    gate_analysis.py     gate type, head width, gate values by region
    cv_seeds.py          Round 4: every 8-volume comparison on the 80 out-of-fold volumes, 3 seeds
    lc_draws.py          Round 5: three training sets at each n, power laws refitted
    recipe_reversal.py   Round 5: 2 × 2 design separating the effect of the training set from that of the evaluation set
    gate_forcing.py      Round 5: gate forced to a constant in the 15 cross-validation models
    dot5_infer.py        Round 5: new predictions from trained models (cell B, cell C, gate forced to 1, 0 and 0.5)
    dot5_gmean.py        Round 5: gate forced to the model's own mean value
    dot5_gsweep.py       Round 5: gate forced to values from 0.1 to 0.4
    triage.py            Round 5: orders the list of volumes to review by seed disagreement
tests/      CPU tests on small fake data
results/    aggregated tables and figures (CSV, JSON, TXT, PNG; no MRI images)
plans/      run lists of Rounds 2 to 5, with the analysis plans of Rounds 4 and 5 (JSON)
requirements.txt      package versions used for the original model (Apple M2 Pro)
requirements-ml.txt   package versions used for the Machine Learning course experiments
```

`lc_draws.py`, `recipe_reversal.py` and `gate_forcing.py` are rewrites of the scripts used at the time; on the same
inputs they reproduce the tables in `results/lc_draws/`, `results/recipe_reversal/` and `results/gate_forcing/`
exactly.

## Data and weights

None of the following is in the code package. Everything lives in the working folder `LA_WORK` (an environment
variable; the default is `work/` next to `code/`).

* **Data**: the 100 labelled volumes of the *2018 Left Atrium Segmentation Challenge* (Xiong et al., Medical Image
  Analysis, 2021), in the `.h5` version cropped around the atrium and distributed by the UA-MT repository, commit
  `88ed29ad794f877122e542a7fa9505a76fa83515` of <https://github.com/yulequan/UA-MT>. For study and research use only,
  under the challenge organisers' terms.
* **DINOv3 ViT-B/16**: downloaded automatically through `timm` (`vit_base_patch16_dinov3.lvd1689m`, Hugging Face
  `timm/vit_base_patch16_dinov3.lvd1689m`, revision `c6a5fb7d12bbd3cf3b0079253141c3332aaed7da`, `model.safetensors`
  342,579,728 bytes, SHA-256 `1f9ed8a2378d65e24bb710ba522ac9fa7be4e036d7aefb4384ce022833926332`), under Meta's DINOv3
  licence.
* **MRI-CORE ViT-B/16** (Apache-2.0, <https://github.com/mazurowski-lab/mri_foundation>): file `MRI_CORE_vitb.pth`,
  435,830,190 bytes, SHA-256 `0ca90aeba09568f2e10a2e9851d2f2e22b21796067f5dfc7d65548e1a3078276`, downloaded from Google
  Drive with `gdown`.
* The processed slices (`prep/`, about 1.1 GB), the extracted features (`features/`, about 28 GB in float16), and the
  checkpoints and predictions of every run (`runs/`, `runs_ml/`) are all produced by the commands below.

```powershell
$env:LA_WORK = "<working folder with about 35 GB free>"
git clone --filter=blob:none --sparse https://github.com/yulequan/UA-MT.git "$env:LA_WORK/data/uamt_src"
git -C "$env:LA_WORK/data/uamt_src" sparse-checkout set data
git -C "$env:LA_WORK/data/uamt_src" checkout 88ed29ad794f877122e542a7fa9505a76fa83515
New-Item -ItemType Directory -Force "$env:LA_WORK/weights/mricore" | Out-Null
gdown 1nPkTI3H0vsujlzwY8jxjKwAbOCTJv4yW -O "$env:LA_WORK/weights/mricore/MRI_CORE_vitb.pth"
```

On Linux or macOS, replace the first line with `export LA_WORK=<folder>` and the paths with `$LA_WORK/...`.

## Environment

Python 3.12.6. The experiments ran on Windows 11 with an NVIDIA RTX 3050 Ti Laptop GPU (4 GB) and PyTorch 2.5.1 built
for CUDA 12.1, one run on the GPU at a time. The package versions are in `requirements-ml.txt`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r requirements-ml.txt
```

The code picks `cuda`, `mps` or `cpu` by itself. On Windows, set `HF_HUB_DISABLE_SYMLINKS_WARNING=1` to silence a
Hugging Face warning.

## How to run

Run from the root of the package (`gatefuse-la/`), with `LA_WORK` set as above.

**1. Prepare the data and the features.**

```powershell
python code/data_prep.py --raw "$env:LA_WORK/data/uamt_src/data"   # 8,800 slices -> prep/ (images.npy, labels.npy, meta.csv, splits.json)
python code/extract_features.py --encoder dinov3                   # -> features/dinov3.npy
python code/extract_features.py --encoder mricore                  # -> features/mricore.npy
```

**2. Round 1: the 24 runs of the original model with `train.py`**, results in `runs/`; then the classical baseline:

```powershell
foreach ($lab in 'full','few') { foreach ($m in 'gate','unet') { foreach ($s in 0,1,2) {
    python code/train.py --model $m --labels $lab --seed $s } } }
foreach ($m in 'dinov3','mricore','concat') { foreach ($s in 0,1,2) { python code/train.py --model $m --labels few --seed $s } }
foreach ($s in 0,1,2) { python code/train.py --model concat --labels full --seed $s }
python code/classical.py
```

**3. Split files** (deterministic, generated from `prep/splits.json`, written to `LA_WORK/splits/`):

```powershell
python code/make_subsets.py      # n4, n8, n16, n36, n72, n8_draw1, n8_draw2
python code/make_folds.py        # fold0_full ... fold4_few
python code/make_draws_dot5.py   # n4_draw1 ... n36_draw2 (Round 5)
```

**4. Rounds 2 and 3 with `train_ml.py`**, results in `runs_ml/<name>` (`--out` is required). With the default options,
`train_ml.py` trains exactly like `train.py`. When `--split-file` is given, `--labels` only selects the training
schedule: `few` is 2,000 iterations, `full` is 4,000. Each row below is run with seeds 0, 1 and 2 (the two random draws
and the cross-validation use seed 0 only). The analysis scripts recognise a run by its `config.json`, not by its folder
name; the full name of every run is in `plans/night2_plan.json` and `plans/night3_plan.json`.

| Group | Command (shortened; add `--seed S --device cuda --out $env:LA_WORK/runs_ml/<name>_sS`) | Runs |
|---|---|---|
| Scalar and channel gates (8 volumes) | `--model gate --labels few --fusion scalar` or `--fusion channel` | 6 |
| Head width 32, 64, 256 (8 volumes) | `--model gate --labels few --width 32` | 9 |
| Scalar and channel gates (72 volumes) | `--model gate --labels full --fusion scalar` or `--fusion channel` | 6 |
| Learning curve, n = 4 | `--model gate` or `unet`, `--labels few --split-file $env:LA_WORK/splits/n4.json` | 6 |
| Learning curve, n = 16 and 36 | `--model gate` or `unet`, `--labels full --split-file $env:LA_WORK/splits/n16.json` | 12 |
| Two random draws of 8 volumes (seed 0) | `--labels few --split-file $env:LA_WORK/splits/n8_draw1.json` | 4 |
| 4,000-iteration schedule control at 8 volumes | `--labels full --split-file $env:LA_WORK/splits/n8.json` | 6 |
| U-Net recipes (8 volumes) | `--model unet --labels few` with `--loss soft_dice` or `focal_tversky` and `--aug none`, and with `--loss bce_dice`, `soft_dice` or `focal_tversky` and `--aug on` | 15 |
| Best recipe at 72 volumes | `--model unet --labels full --loss <loss> --aug <aug>` (chosen by `recipe_report.py`) | 3 |
| 5-fold cross-validation | `--model gate` or `unet`, `--labels full` or `few`, `--split-file $env:LA_WORK/splits/fold0_full.json` | 20 |

The n = 8 and n = 72 points of the learning curve, the token gate, `dinov3`, `mricore`, `concat` and U-Net with the
base recipe come from the Round 1 runs.

**5. Rounds 4 and 5.** Round 4 has 96 runs and Round 5 has 12; the full command of every run (field `args`) is in
`plans/night4_plan.json` and `plans/night5_plan.json`, with all paths relative to `LA_WORK`.

Each finished run leaves a `summary.json`; when the whole list is run again, skip every run that already has this file
(`evaluate_ml.py` skips unfinished runs, those without a `summary.json`, and lists them). Mean time per run on the
machine described under “Environment”: GateFuse 4.8 min at 8 volumes and 17.6 min at 72 volumes; U-Net 8.0 and
15.9 min.

**6. Scoring and analysis** (on the CPU, written to `LA_WORK/analysis/`):

```powershell
python code/evaluate_ml.py       # every run in runs/ and runs_ml/ -> analysis/evaluate_ml/per_case.csv, summary.csv
python code/recipe_report.py     # picks the best recipe by validation Dice -> best_recipe.json
```

Then train that recipe at 72 volumes (the command is under the key `night3_args` of `best_recipe.json`; this is not
needed if the chosen recipe is the base recipe, because `runs/unet_full_s*` already exist), run `evaluate_ml.py` again
for the new runs, and run the remaining analyses:

```powershell
python code/recipe_report.py
python code/stats_ml.py
python code/gate_analysis.py
python code/learning_curve.py
python code/pp_vs_n.py
python code/calibration.py
```

Round 4: score the runs `runs_ml/cv_fold*_few_*` (pass the path of each run) with `evaluate_ml.py`, using
`--out $env:LA_WORK/analysis/cv_seeds/evaluate_ml`, run `calibration.py` on those GateFuse and U-Net runs with
`--out $env:LA_WORK/analysis/cv_seeds/calibration`, then `python code/cv_seeds.py`.

Round 5: `recipe_reversal.py` and `gate_forcing.py` need an extra inference step, with no further training. The
commands below (using the GPU if available) make the trained models predict again and write the predictions to
`LA_WORK/infer_dot5/` as run folders. Before predicting, each model must reproduce its own `pred_test.npz` exactly;
otherwise the script stops.

```powershell
python code/dot5_infer.py cellB   # cell B: the 30 fold models, on the 20 main test volumes
python code/dot5_infer.py cellC   # cell C: the 6 models trained on the fixed 8 volumes, on 64 volumes of the 80-volume pool
python code/dot5_infer.py gate    # the 15 GateFuse fold models: learned gate, gate forced to 1, 0 and 0.5
python code/dot5_gmean.py         # gate forced to the model's own mean value
python code/dot5_gsweep.py        # gate forced to 0.1, 0.2, 0.3 and 0.4
```

Score them with `evaluate_ml.py <folder> --splits test --pp raw --out $env:LA_WORK/analysis/dot5/<name>/evaluate_ml`:

| `<name>` | Folders scored |
|---|---|
| `recipe_reversal` | `infer_dot5/cellB`, `infer_dot5/cellC`, `runs_ml/recipe_bce_dice_augon_s0` to `_s2`, `runs/unet_few_s0` to `_s2` |
| `gate`, `gate_gmean`, `gate_sweep` | the folders with the same name in `infer_dot5/` |
| `lc_draws` | the runs `runs_ml/lc_n*_s0`, `runs/gate_few_s0`, `runs/unet_few_s0` |

Then run `lc_draws.py`, `recipe_reversal.py`, `gate_forcing.py` and `triage.py`; `triage.py` only reads
`analysis/cv_seeds/calibration/disagreement.csv`. The default paths and an example command are at the top of each
script.

## Results

`results/` is a copy of the small files of the `analysis/` folders above:

```
evaluate_ml/      summary.csv: mean scores of every run (Dice, Jaccard, HD95, ASD, volume error) by set and post-processing variant
stats_ml/         GateFuse − U-Net on the main test set and on the 80 out-of-fold volumes; ci_width.png
calibration/      ECE, Brier score, temperature scaling, reliability curves, AUROC of the seed disagreement
learning_curve/   learning-curve points, gap by n, power-law fits, crossover n*, the two random draws, the 4,000-iteration schedule
pp_vs_n/          gain from each post-processing variant by n, Spearman correlation
recipe_report/    six U-Net recipes, the recipe chosen on the validation set (best_recipe.json), comparison at 72 volumes
gate_analysis/    gate type, head width, computational efficiency, gate values by region
cv_seeds/         Round 4: 8-volume comparisons on the 80 out-of-fold volumes, 3 seeds; calibration/ of these runs;
                  evaluate_chk/: check that re-extracted features give the same results as the original features
lc_draws/         Round 5: gap for each training set and by n, refitted power laws
recipe_reversal/  Round 5: the four cells of the 2 × 2 design, decomposition of the difference, each fold of cell B, single-volume influence
gate_forcing/     Round 5: learned gate versus gates forced to a constant, gate statistics of the 15 models
triage/           Round 5: coverage and AURC when volumes are ordered by disagreement; triage.png
```

`per_case.csv` (one row per volume, run and post-processing variant) and `per_run/` are not included; `evaluate_ml.py`
regenerates them. In `results/recipe_report/best_recipe.json`, paths are relative to `LA_WORK`.

## Tests

```powershell
python -m pip install -r requirements-ml.txt
python -m pytest tests -q
```

The tests run on the CPU with a very small fake `LA_WORK` (a few slices and random features) and need no real data.
They include a check that `train_ml.py` with the default options trains bit-for-bit identically to `train.py`.
