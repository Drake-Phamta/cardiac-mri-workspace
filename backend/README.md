# backend/ — API Contract 11 service (FastAPI + SQLite)

**Owner: Nguyễn Gia Đức Trung** (backend / persistence / ingestion).

The product backend: Python + FastAPI + SQLite. It runs on the team's PC (`127.0.0.1:8000`); the phone reaches it
over USB with `adb reverse tcp:8000 tcp:8000` (see "Run locally"). It serves **exactly** the version of
`contracts/api/contract.json` pinned in `app/contract.py` (`EXPECTED_VERSION`, currently 1.2.0) and refuses to start
on any other. The code stays compatible with Python 3.9 (CI runs the suite on 3.9).

**Derived patient data never lives in the repository.** Slice PNGs, masks, the review database, rendered
predictions and Contract 2 packages all live under `CARDIAC_BACKEND_DATA` (a directory outside any git work
tree); the service and the ingest CLI refuse a path inside a work tree, ignored or not (the rule of
`ml/data.py`'s `inside_git_worktree`). Host names and addresses are parameters, never committed.

## Code layout

| File | What |
|---|---|
| `app/main.py` | `create_app()`: builds the `Backend`, the FastAPI app, CORS (only if configured), the body limit, the request log, the two error handlers, then adds the routes of each module in a fixed order |
| `app/state.py` | `Backend` (the stores, built once per app: cases, experiments, metrics, meshes, SQLite storage) and the lookups several routes share (`get_case`, `get_run`, `run_case`, `variant_or_not_found`, `parse_slice`, `require_ground_truth`, `require_succeeded`) |
| `app/routes/common.py` | the `endpoint(contract, id)` guard (a route may answer only its endpoint's error codes), `ok` / `error`, request-body checks |
| `app/routes/health.py` | `/health` and the artifact bytes, `/api/v1/artifacts/<sha256>.png` and `.cmesh` |
| `app/routes/cases.py` | study, case list, case, MRI and ground-truth slices, geometry |
| `app/routes/experiments.py` | experiment list, comparison, one experiment, its metrics and per-case rows |
| `app/routes/runs.py` | analysis runs: run, run metrics, slice metrics, slice error, prediction slice, 3-D meshes, 3-D error |
| `app/routes/reviews.py` | review create / patch, working-mask upload, commit, reviewed masks, the review's history |
| `app/routes/findings.py` | finding create / list / patch |
| `app/middleware.py` | the JSONL request log (and `make_describe`, which names each request by its route template) and the body limit |
| `app/cases.py`, `experiments.py`, `metrics.py`, `meshes.py`, `storage.py`, `imaging.py`, `ingest.py`, `config.py`, `contract.py` | the data behind the routes |

Each route module has `add_routes(app, backend)` and adds its routes straight to the app, with full paths
(`/api/v1/...`). The order matters: FastAPI matches the first route that fits, so `/experiments/compare` comes before
`/experiments/{experiment_id}`. `tests/test_routes.py` pins the route table (method, path, name, position,
parameters), the middleware order and the route each request is logged under.

## What it serves

All 29 contract endpoints are routed; the 23 marked `hero_flow` are implemented against real data first.

| Area | Endpoints | Source |
|---|---|---|
| Study, cases, geometry | `study_get`, `case_list`, `case_get`, `geometry_get` | derived data cache (Contract 1 ingest) |
| Slices | `mri_slice_get`, `ground_truth_slice_get` | 8-bit PNG per slice at native resolution, content-addressed |
| Runs, predictions per variant | `analysis_run_get`, `prediction_slice_get` | Contract 2 packages under `backend/experiments/` |
| Reviews, reviewed masks | `review_create`, `review_patch`, `working_mask_put`, `review_commit`, `reviewed_masks_list`, `reviewed_mask_slice_get`, `review_history_list` | SQLite |
| Findings | `finding_create`, `findings_list`, `finding_patch` | SQLite |
| Metrics, worst slice, cohort | `analysis_run_metrics`, `analysis_slice_metrics`, `experiment_metrics`, `experiment_cases`, … | **unavailable state** (`ARTIFACT_NOT_FOUND`, reason `METRICS_NOT_INGESTED`) until saved Contract 2 metric artifacts are ingested — never an invented number |
| Mesh | `reconstruction_get`, `error_reconstruction_get` | L0 meshes derived from the served masks by `python -m backend.mesh.build_cache` into `derived_meshes/` (see "3-D meshes"); Contract 2 `RECONSTRUCTION_3D` references still honoured; the 3-D error is the FP / FN markers of the same step (`ERRGEOM_<sha256>`, see "3-D meshes") |
| Not deployable | `analysis_run_create` | `RUN_NOT_DEPLOYABLE` — precomputed runs only (PR-AN-01 is SHOULD) |

Plus `GET /health`, `GET /api/v1/artifacts/<sha256>.png` (the immutable `content_url` of every slice; its
bytes hash to the response `checksum`, `ETag` = that checksum) and `GET /api/v1/artifacts/<sha256>.cmesh` (a derived 3-D
mesh; the sha256 is the one in `mesh_artifact_id`).

### Rules the service enforces

- **Error codes**: every route answers only the codes its contract endpoint lists, in the standard envelope
  `{error: {code, message, request_id, details}}` at the contract's HTTP status.
- **Ground truth / inference-only (INT-12, PR-MODE-01)**: the INT-12 case is ingested in `INFERENCE_REVIEW`
  mode and its ground-truth file is **never opened**; every ground-truth-dependent endpoint answers
  `GROUND_TRUTH_UNAVAILABLE` for it. Predictions, reviews and findings stay available.
- **Physical units**: LASC headers are the default affine (spacing (1, 1, 1) is a placeholder), so every geometry response says
  `GEOMETRY_NOT_VALIDATED`, spacing/origin/direction are the header's voxel-index affine, and **no response
  carries an mm or mL value**.
- **Review states (FR-REV-001)**: `NOT_REVIEWED → ACCEPTED | FLAGGED | CORRECTED`, `FLAGGED → CORRECTED`,
  `ACCEPTED → FLAGGED | CORRECTED`; anything else is `INVALID_REVIEW_TRANSITION`. `CORRECTED` needs a persisted
  reviewed mask; a **commit leaves the review `CORRECTED`** (do not PATCH it afterwards). One review per
  run + source mask + variant; `review_create` must send `source_mask_id` and `prediction_variant`.
- **Revisions**: every write carries `expected_revision`; a stale one is `STALE_REVISION`. The review revision is a
  single counter advanced by every status change, working-slice upload and commit.
- **Review history (contract 1.2.0)**: `GET /api/v1/reviews/{review_id}/history` (`review_history_list`) lists every
  write of the review, oldest first: `CREATE`, `TRANSITION` (from / to status and its `reason`), `WORKING_SLICE`
  (`slice_index`) and `COMMIT` (`reviewed_mask_id`), each with `revision`, `reviewer_id` and the UTC time `at`; a
  field that does not belong to the row's action is `null`, and no checksum or mask byte is listed. `review_patch`
  takes an optional `reason` (`null`, or 1 to 500 characters once trimmed, else `VALIDATION_ERROR`); the app asks for
  one before `FLAGGED`. A request without it is valid as before.
- **Immutability**: a commit writes a new `ReviewedMask` version (`RM_<review>_V<n>`, parent = previous version,
  checksum = sha256 of the uint8 `(z, y, x)` {0, 255} volume bytes) with FR-REV-010 provenance (source mask, case,
  run, time, reviewer). The reviewer is always a project alias (spec `12` section 5): the `X-Reviewer-Id` header
  when it is letters, digits, `_`, `.` and `-` (so never an email address), else `CARDIAC_REVIEWER_ALIAS` (default
  `project-reviewer`); the phone sends no header. SQLite **triggers refuse UPDATE/DELETE and
  REPLACE** on reviewed masks, their slices and both history tables; finding evidence columns cannot be updated. The source
  prediction file is never written (its checksum is re-verified when loaded).
- **Working-mask payload**: `{encoding, data}` with `BITPACK_BASE64` (Ny·Nx bits, row-major, MSB first) or
  `PNG_BASE64` (8-bit Ny×Nx PNG, values {0, 255}); `geometry_contract_version` and `geometry_validation_status`
  must equal the case's (`GEOMETRY_NOT_VALIDATED` for the real data) or the answer is `GEOMETRY_MISMATCH`.

## Data: Contract 1 ingestion of the rule-selected cases

```powershell
$env:CARDIAC_BACKEND_DATA = "<data-root>"   # outside the repository
python -m backend.app.ingest --package-root "<LASC extracted root>"   # or set CARDIAC_PACKAGE_ROOT
```

Selection is by rule from `data/manifests/split_manifest_path_a_seed2024.json` (blob sha256 pinned): **INTEGRATION_CASE_001 = CASE_0061** (lowest validation id), all **20 validation cases**
(EVALUATION), and the **INT-12 case = CASE_0001** (lowest `final_holdout` id other than CASE_0027,
INFERENCE_REVIEW, ground truth withheld). The split's pinned dataset-manifest sha256 is checked.

**Holdout cases after the post-processing selection.** Real Contract 2 packages are `FINAL_HOLDOUT` (54 cases), and the
hero flow needs the per-case views (SCR-03 overlay, SCR-04 errors) of the evaluated cases, so the ingest can add
them, **only** when it is given the closed authorization record:

```powershell
python -m backend.app.ingest --package-root "<LASC extracted root>" `
    --include-holdout --holdout-authorization ml/records/gate_img_01/holdout_authorization.json
```

With both flags the ingest also takes **every `final_holdout` case except the INT-12 case** (CASE_0027, the case flagged by the
similarity screen, like any other) in EVALUATION mode, role `FINAL_HOLDOUT`: 20 + 1 + 53 = 74 cases. Without the
record, or with a record that is not strict JSON of format `ml-holdout-authorization/1`, gate `GATE-IMG-01`,
`gate_status` `CLOSED` and the pinned split's sha256, it refuses before anything is written. (`ml/` is not imported:
the backend runs on Python 3.9 without torch, so these four checks are written out in `ingest.py`; the record's
other fields are `ml/holdout.py`'s to validate.) The record path is repository-relative (it is committed in `ml/records/gate_img_01/`): a relative path with `..`, a drive or a leading separator is refused before anything is opened, and an absolute path is accepted for a local check and only its file name is recorded. The
cache's `index.json` records the record's own sha256 under `holdout_authorization`, with `authorized_by` and `authorized_runs`: the
record must name an approver and at least one `{experiment_id, checkpoint_sha256}` run, each experiment listed once and
named without surrounding spaces, as `ml/holdout.py` requires, and `CaseStore` refuses a
cache whose record lacks either. A cache built before that change is brought up to date by re-running the same ingest
command (every case is a NO_OP; only `index.json` is rewritten).

**Served runs against the record.** When the cache carries the record, the experiment loader compares each package with
its `authorized_runs`: a package whose `experiment_id` the record lists, but whose checkpoint
(`experiment.checkpoint.checksum`) is not the listed one, is another model's holdout results under an authorized name and
is rejected whole (`HOLDOUT_CHECKPOINT_NOT_AUTHORIZED`, listed in `/health` `rejected_experiment_packages`). An experiment
the record does **not** list is served, because this cache holds one record and the UNet redeploy authorizes `EXP-U-*` in a
second one (`ml/README.md`, "Redeploy"): "not listed" cannot be told from "authorized elsewhere" here, and the exporter
already refused those runs without their own record. Holding more than one record in the cache, and then refusing
unlisted experiments, is not done (it would change the single-record rule).

`CaseStore` keeps its lock: without that metadata a cache with more than one `final_holdout` case, or with one that
has ground truth, still refuses to start; with it, the other holdout cases are allowed in EVALUATION mode. **The
INT-12 case is `INFERENCE_REVIEW` without ground truth in every mode** - and `CASE_0001` is that case by rule: `CaseStore` refuses to
start if CASE_0001 is served with ground truth, whatever the index designates: a cache that lists it as inference-only
(`inference_only_case_ids`, which is required once a record is present) and also serves ground truth for it, or has
a malformed or mismatched record, refuses to start. Real metrics then also reach the holdout cases' run-level
endpoints, because those need the case in the cache.

Output goes to `$CARDIAC_BACKEND_DATA/data_cache/` (or `--out`); a path inside a git work tree is refused. Re-running is idempotent: identical bytes are a NO_OP, changed
source bytes are `CHECKSUM_CONFLICT`, never an overwrite. ~21 cases × 88 slices; MRI intensities are uint8 in the
package and are copied unchanged (`png8-identity/1`), masks are {0, 255}.

Contract 2 packages (experiment manifests + prediction NRRDs, as `ml/` exports them) go under
`$CARDIAC_BACKEND_DATA/experiments/<package>/`. Each is validated with
`contracts/ingestion/contract2_experiment_artifact/validate_contract2.py` before anything is served; a rejected
package is listed by code in `/health` and never partially served.

## Run locally

```powershell
pip install -r backend/requirements-dev.txt          # runtime pins + httpx/pytest
$env:CARDIAC_BACKEND_DATA = "<data-root>"            # a folder outside any git work tree
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --no-access-log
# or: powershell -ExecutionPolicy Bypass -File backend\scripts\run_local.ps1 -DataRoot "<data-root>"
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/cases/CASE_0061/slices/44/mri
```

With an empty data root the service starts and `/health` answers `"data_ready": false`; build the data cache with the
ingest above. **Phone over USB:** plug the phone in (USB debugging on) and run `adb reverse tcp:8000 tcp:8000`; the
app's `EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8000` then reaches this PC (`mobile/README.md`, "Live mode"). Bind
to `127.0.0.1` only: nothing else needs to reach the service.

Environment: `CARDIAC_BACKEND_DATA` (required; layout `data_cache/`, `experiments/`, `var/backend.sqlite3`,
`var/render_cache/`, `derived_meshes/`), per-path overrides `CARDIAC_DATA_CACHE`, `CARDIAC_EXPERIMENTS_ROOT`, `CARDIAC_DB`,
`CARDIAC_RENDER_CACHE`, `CARDIAC_DERIVED_MESHES`, plus `CARDIAC_STUDY_ID` (default `STUDY_LA_001`) and `CARDIAC_API_CONTRACT`.

## 3-D meshes (SCR-05, V2)

`reconstruction_get` serves the **undecimated L0 voxel-face surface** of a run's RAW or PROCESSED prediction
and of the case's ground truth, derived once into `<CARDIAC_BACKEND_DATA>/derived_meshes/` (patient-derived: outside
git, write-once, keyed by the sha256 of the source mask):

```powershell
python -m backend.mesh.build_cache --data "<data-root>" [--runs RUN_ID ...] [--no-ground-truth]
```

Every served mask without a mesh simply has no reconstruction (`ARTIFACT_NOT_FOUND`). A re-run is a NO_OP; a mesh that
no longer matches its sidecar is a `CHECKSUM_CONFLICT`, never overwritten. An error file is treated the same way: it is
kept only while it names the prediction's mesh as it is now, and one that names another surface (or none, because it was
built before the mesh was) is a `CHECKSUM_CONFLICT` too; move it aside and re-run to rebuild it. `CASE_0001` has no ground truth to mesh; its
predictions are meshed. The frame, the file format and the pick rule are in `backend/mesh/artifact.py`; the contract
conventions (mesh id, content route, INT-12 refusal) are in `contracts/api/README.md`, "3-D mesh content".

The same step writes the **3-D error** of each prediction of a case with ground truth: one marker per FP / FN region
with its slice range (`<pred_sha256>.<gt_sha256>.errors.json`, format `cardiac-error-geometry/1`, see
`backend/mesh/README.md`). It needs scipy (`pip install scipy`; the service itself does not), and says `SKIP` without
it. `error_reconstruction_get` then answers `error_mesh_artifact_id` = `ERRGEOM_<sha256>` and serves the bytes at
`/api/v1/artifacts/<sha256>.json`; before the step it answers `ARTIFACT_NOT_FOUND`, and `CASE_0001` (no ground truth)
answers `GROUND_TRUTH_UNAVAILABLE`.

## Tests

```powershell
python -m pytest backend/tests backend/mesh/tests -q -p no:cacheprovider
```

`test_routes.py` keeps the route table, the middleware order and the request-log route values fixed, so moving
routes between modules cannot change what the API answers.

TestClient on a synthetic package (generated NRRDs with the real package's header, a synthetic split with
CASE_0027 in the holdout and 49 filler holdout cases, a synthetic 54-case Contract 2 package with RAW + PROCESSED
predictions and one failed case that has no run and is listed in the failures, and a second package that
the validator rejects). `test_holdout.py` covers the holdout ingest: refused without a record, with gate OPEN, a wrong split
sha256 or a malformed record; accepted with a valid one (54 cases in the synthetic cache); INT-12 never served with ground
truth; the old lock when the cache has no record. **Every JSON response is validated** with
`contracts/api/validate_api_contract.validate_response` — the same function the contract test applies to the
generated fixtures. Covered: routes for all 29 endpoints, the INT-12 selection rule, slice pixels equal to the
source (rows = y, columns = x), ground truth served only in EVALUATION mode and never derived for INT-12, every
transition and refusal of the review state machine, stale revisions, working-mask geometry checks, two committed
versions with parent links, unchanged v1 and source checksums, database-level immutability (REPLACE included, on a
second connection), finding evidence immutability, no physical-unit field anywhere, ingest idempotency and
`CHECKSUM_CONFLICT`, and the request log: exact bytes, slice switches across an empty slice shared by two cases,
id-to-case resolution, the query allowlist.

## Metrics from Contract 2 experiment artifacts

Packages live under `$CARDIAC_BACKEND_DATA/experiments/`. Three layouts are discovered (a manifest is any `*.json`
whose `contract` is `contract2_experiment_artifact`): `<pkg>/<manifest>.json`, a manifest at the top, and the
exporter's own `<run>/contract2/<manifest>.json` with **the run directory as artifact root** (`ml/export_contract2.py`
output, copied as a whole run directory). Every package is checked with `validate_contract2.py` first (both gates
`ACCEPTED`; checksums of every artifact, the manifests **and the checkpoint** — so the run copy must include the
checkpoint file; and completeness: runs + listed failures = 54, every population case exactly once,
each run's artifacts carry its case and run ids, the mask kind matches the prediction variant); a rejected package
is listed by code in `/health` and never partially served. The validator reads the PER_CASE_METRICS artifact and the
population manifest, so both must be in the run copy.

Served from the saved files (`ml/evaluate.py`, `ml-eval-1.0.0` formats), never recomputed from images:

| Endpoint | Source | Notes |
|---|---|---|
| `analysis_run_metrics` | the run's `METRIC_SET` (`ml-metric-set/1`) + `PER_SLICE_METRICS` | `metric_values` via one explicit field map (`METRIC_SOURCES`: `dice_3d→dice`, `iou_3d→iou`, `fp_voxels→false_positives`, `fn_voxels→false_negatives`, `relative_volume_error_percent→relative_volume_error`, percent of the GT voxel count); `worst_slice_selection` re-ranked here by the worst-slice rule over every eligible slice, served with the contract literals (`DR-010`, `dr010-worst-slice/v1`) and cross-checked against the saved order |
| `analysis_slice_metrics` | `PER_SLICE_METRICS` | `NOT_APPLICABLE` with `null` for a both-empty slice (`07` §6) |
| `experiment_metrics` | `METRICS_SUMMARY` cohort | `n/mean/std/median/q1/q3/min/max` + the saved bootstrap CI as `ci95_low/high`. **INT-12 is hidden, not blinded:** the evaluated INT-12 case counts in `evaluation_n`, `successful_n` and every `n`, so its value can be derived from the cohort statistics; the app serves no per-case value of it |
| `experiment_cases` | `PER_CASE_METRICS` | `SUCCEEDED / FAILED / EXCLUDED / WITHHELD` rows; a failed case has no run and is a `FAILED` row from the `failures` list with `analysis_run_id` null; the INT-12 case is `WITHHELD` (no values), and WITHHELD is checked **before** FAILED and EXCLUDED; the `outlier_selection` is ranked here over `SUCCEEDED` rows only (the WITHHELD case is never an outlier) |
| `experiment_compare` | per-case records of each package | comparable = same population, split, metric version, variant, reference-mask kind and geometry policy (the last two as `per_case_metrics.json` records them; a package that does not record one is not comparable, and `compatibility_reason` names each check that failed, such as `not same geometry policy`); summaries over the common population, the INT-12 case included when it was evaluated (CIs `null`, not computed here) |

Provenance checks per request: the metric set scored exactly the run's prediction bytes (C2 checksum) and exactly
the reference file this backend ingested (sha256 of the mask NRRD bytes); the per-slice rows cover the volume;
formats and `evaluation_metric_version` agree across files. Any mismatch answers `ARTIFACT_NOT_FOUND` with a reason
(`METRICS_PROVENANCE_MISMATCH`, `METRICS_FORMAT_UNSUPPORTED`, `NO_METRICS_FOR_VARIANT`, ...). Run-level metrics need
the case in the data cache; experiment-level rows do not (holdout cases are not ingested). Real Contract 2 packages
are FINAL_HOLDOUT only, so real metrics need a cache built with `--include-holdout`; without it the endpoints answer
the unavailable state on real data. The prediction NRRDs of a 54-case run are ~2 GB; copy them with the run directory
when prediction overlays are wanted.

## Request log and the L4 measurement

Every HTTP request appends one JSON line to `$CARDIAC_BACKEND_DATA/logs/requests.jsonl`: UTC time, method, path
**template**, `case_id` / `slice_index` from the path (run, review and reviewed-mask ids are resolved to their
case), status, response **bytes** actually sent and duration. A slice view (`view` = `mri`, `gt`, `prediction`,
`reviewed`) records the `digest` its `content_url` names; a `GET /api/v1/artifacts/<sha256>.png` records the
`digest` it served and only the kind / case / slice that **every** owner of that digest shares. Identical bytes
share one digest (on the real cache the empty ground-truth slice belongs to 360 slices of 20 cases), so such a
fetch is marked `shared` with its number of `owners` and never attributed to one of them. Only allowlisted query
keys are recorded (never the free-text case search `q`), with values limited to identifier characters. No client
address, header or request body is recorded.

L4 of NFR-PERF-001 ("no full-volume transfer per slice gesture") is read from it after the phone session:

```powershell
python backend\scripts\summarize_request_log.py --log <data>\logs\requests.jsonl --data-cache <data>\data_cache --since <session start, ISO UTC>
```

A slice switch starts at a slice-view request whose `(case_id, slice_index)` differs from the current switch;
other requests of the same slice (metrics, error map) join it; an artifact fetch joins the most recent switch
that announced its digest (by sequence only when none did). It prints bytes per switch (p50 / p95 / max), the
largest single response, how the artifact fetches were attached, and the largest switch as a percentage of that
case's raw volume. The API has no volume endpoint, so a switch is bounded by one slice's metadata plus its PNG(s).

## Transport hygiene

- CORS is **off** unless `CARDIAC_CORS_ORIGINS` lists allowed origins (the React Native app needs none).
- OpenAPI/docs routes are off unless `CARDIAC_ENABLE_DOCS=1`.
- Request bodies above 1 MiB answer 413 with the contract envelope; 400/405 also answer the envelope.
- Artifact bytes are `Cache-Control: private, immutable`.
- A `REPLACE` / `INSERT OR REPLACE` cannot overwrite an immutable row either: `BEFORE INSERT` triggers on
  reviewed masks, their slices, both history tables and findings abort on an existing key on **any** connection,
  and the service's own connection also sets `PRAGMA recursive_triggers = ON`.
- The ingest pins the split blob sha256 (`c5c65a09…396d`), refuses to extend a cache built from another split or
  dataset manifest, and the service refuses a cache with more than one `final_holdout` case or a holdout case
  served with ground truth.

## Known gaps

- Metrics, worst-slice selection and cohort endpoints answer the unavailable state when no saved Contract 2 metric
  artifacts are served. Four holdout packages exist (EXP-D-025, EXP-D-050, EXP-D-100, EXP-D-PP); they are served from a
  cache built with `--include-holdout --holdout-authorization <record>`, and the API-level hero flow (`tools/e2e/`) has
  run against them. No UNet (`EXP-U-*`) package exists yet.
- The review flow is proven on real data by the hero flow's H8 / H9 and on the synthetic package by the suite. A failed
  case has no run, so the FAILED-run guards (`RUN_NOT_SUCCEEDED`, `ANALYSIS_FAILED`) cannot be reached by a
  valid package; the tests flip a loaded run to reach them.
- `successful_n` is read from the metrics artifact. The contract defines it as the SUCCEEDED rows of `experiment_cases`
  plus one for the WITHHELD (INT-12) row **when that case was evaluated**; if the ML recorded the INT-12 case as a
  failure, its row is still WITHHELD (the backend's own reason) and the artifact's `successful_n` does not
  count it. Nothing is repaired or leaked; a test pins the arithmetic.
- The validator trusts the PER_CASE_METRICS artifact and the population manifest for the population; it does not
  re-derive either from the split manifest.
- The served mesh frame is declared (voxel-index, `x=column,y=row,z=slice`, `backend/mesh/artifact.py`); the Contract 2
  `RECONSTRUCTION_3D` kind still declares none, so a package that lists its own mesh is answered with the identity
  transform only. No Contract 2 package lists one today; the meshes are derived.
- No authentication: the service listens on `127.0.0.1` only and the phone reaches it through `adb reverse`;
  `UNAUTHORIZED` is never answered. Plain HTTP.
- Python 3.9 compatibility is by construction and pinned wheels; the suite itself runs on the development
  Python (3.12).
