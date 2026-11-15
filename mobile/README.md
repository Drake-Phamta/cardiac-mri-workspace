# `mobile/` — the Cardiac MRI Workspace app

React Native / Expo SDK 57 (`expo ~57.0.21`, `react 19.2.3`, `react-native 0.86.3` — the versions the 2D prototype measured
on the Galaxy A17 5G), `react-native-webview 13.16.1` for the 3D module, `react-native-svg` for overlays, and
`react-native-safe-area-context` because Android 16 draws edge-to-edge. Why this stack: `docs/DECISIONS.md`.
All of the app's code is in `src/` (layout at the end of this file).

No screen builds a URL or reads a raw response. Every screen calls `runtime.client.call(endpointId, params)`:
`src/api/` resolves the URL from `contracts/api/contract.json`, validates the response against it, and returns one
of the seven screen states. Metro bundles `../contracts/api/contract.json` **directly** (see `metro.config.js`), so
the APK carries exactly the contract that is in git and that CI tests.

## Dependencies

Runtime dependencies are exactly these; a new one is agreed in the team first (it changes the lockfile every
build installs).

| Package | Version | License | Why |
|---|---|---|---|
| `expo` | `~57.0.21` | MIT | SDK 57, the chosen stack (measured on the A17 by the 2D prototype) |
| `react` / `react-native` | `19.2.3` / `0.86.3` | MIT | the versions the 2D prototype measured |
| `react-native-webview` | `13.16.1` | MIT | the 3D module (WebGL2 inside a WebView, measured on the A17) — V2 |
| `react-native-svg` | `15.15.4` | MIT | vector mask overlays in source-pixel coordinates |
| `react-native-safe-area-context` | `~5.7.0` | MIT | Android 16 draws edge-to-edge; header and tab bar need the insets |
| `react-test-renderer` *(devDependency)* | `19.2.3` (exact) | MIT | the render-smoke harness only — deprecated upstream, test-only, run in CI only by the `mobile-render-bundle` job, never bundled. Pulls in a **nested `react-is` 19.3.0** (MIT; its own caret range `^19.2.3`, locked at `node_modules/react-test-renderer/node_modules/react-is`) next to React 19.2.3 — harmless for a test-only renderer; the top-level `react-is` 18.3.1 belongs to other packages |
| `expo-print` | `~57.0.2` | MIT | SCR-08 "Export PDF": opens Android's print dialog on the findings shown ("Save as PDF"). No dependencies, no install script; the version Expo 57 lists. A native module: it works after the next APK build; `src/screens/v4-review/pdfExport.js` loads it with `require` inside `try` (Metro treats it as optional), so an older APK, the render harness and an export without it show the button off and say why — V4 |
| `expo-screen-capture` | `~57.0.4` (locked 57.0.4) | MIT | V1 privacy mode on SCR-03 / SCR-04 (Android secure-window flag: screenshots, recording, casting and the recent-apps preview go black). A **native module**: it works only in an APK built after it was added; older APKs and the render harness read "not available in this build". Loaded only in `src/lib/screenCapture.js`, with `require` inside `try` (Metro: optional). No dependencies, no install script (`npm view expo-screen-capture@57.0.4`) |
| `fast-png` | `8.0.0` (exact) | MIT | decodes the contract's 8-bit mask PNGs (`content_url`) to pixels — the one adapter is `src/lib/maskPng.js`, shared by V1 (SCR-03, SCR-04) and V4 (SCR-06). Pulls in `fflate` 0.8.3 (MIT) and `iobuffer` 6.0.1 (MIT). Checked: `npm view fast-png version license dependencies` → 8.0.0, MIT, `{fflate ^0.8.2, iobuffer ^6.0.1}`; `test/deps.test.mjs` decodes a 2×2 grey PNG; Metro bundled it to Hermes bytecode (`expo export:embed --bytecode`, 17 modules) |

## Run it

```powershell
cd mobile
npm ci                       # once
npm start                    # fixture mode, Metro dev server; open in a dev build
npm test                     # logic tests (node --test), no device, no emulator
```

`npm start`, `npm run android` and `npm run export:android` all run `scripts/prepare.mjs` first. It writes two
**generated, gitignored** files into `src/generated/`:

| File | What | From |
|---|---|---|
| `api_bundle.json` | the fixture bundle | `contracts/api/generate_fixture.py`, checked by `createBundle` in `src/api/client.mjs` (`contracts/api/FIXTURE_FORMAT.md` rules 1–6) |
| `buildConfig.json` | mode, backend URL, study id, git sha, build time, contract version | the flags below |

Nothing in `src/generated/` is ever hand-written or committed (`fixture_rules.handwritten_fixtures_allowed = false`).

### Fixture mode (default)

```powershell
node scripts/prepare.mjs                      # = --mode fixture
```

Every call is answered from the generated bundle. The header shows a grey dot and the word **Fixture** (a live build:
a green dot and **Live**) and a notice saying the data is generated contract fixtures, not patient data and not a
backend. **Tap Fixture** to choose, per
endpoint, which generated scenario answers (`default`, `ground_truth_unavailable`, `run_running`,
`stale_revision`, …) — that is how every `10` §8 state is shown on a phone without editing code. Before the
generator emits scenarios, every call is `EMPTY_UNAVAILABLE / FIXTURE_SCENARIO_MISSING`, which is a working screen.

### Live mode

The backend runs on this PC (`backend/README.md`, `uvicorn` on `127.0.0.1:8000`). The phone reaches it over the USB
cable: `adb reverse tcp:8000 tcp:8000` makes the phone's `127.0.0.1:8000` forward to the PC (check it with
`adb reverse --list`; run it again after re-plugging the cable). Put the URL in the untracked file `mobile/.env.local`
(gitignored by `.env*.local`), or in the environment variable of the same name:

```powershell
# mobile/.env.local  - not committed
EXPO_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
CMW_STUDY_ID=STUDY_LA_001        # the backend's study id (its CARDIAC_STUDY_ID); fixture mode uses STUDY_DEMO
```

```powershell
adb reverse tcp:8000 tcp:8000
node scripts/prepare.mjs --mode live                                   # URL from the env var or .env.local
node scripts/prepare.mjs --mode live --api-base-url http://127.0.0.1:8000 --study-id STUDY_LA_001
```

Precedence: `--api-base-url`, then `EXPO_PUBLIC_API_BASE_URL` in the environment, then `mobile/.env.local`. Other
variables: `CMW_MODE`, `CMW_STUDY_ID`, `PYTHON`. The URL is `scheme://host:port` only; contract paths already start
with `/api/v1`, so a base URL ending in `/api/v1` is refused, and so is a URL that still contains a `<placeholder>`.
Plain `http://` is accepted only for this device (`127.0.0.1`, `localhost`, `[::1]`); any other host must use
`https://` (`CONFIG_CLEARTEXT_REMOTE`), so MRI slices never cross a real network in cleartext.

**Redaction rule:** the app shows and logs the backend as `http://<configured>`; the `.build.txt` sidecar records
only that a URL was set (`api_base_url     configured (not recorded)`), never the URL and no hash of it (an
unsalted SHA-256 of a private address can be reversed by hashing every candidate). Fixture builds carry no address
at all. Evidence copied from the server (logs, screenshots) is redacted to `<configured>` before it is committed, and
CI fails a change that adds a private IPv4 literal.

A live build **without** a URL does not guess one: `prepare.mjs` warns, and the app opens on a
**CONFIGURATION ERROR** screen that says what to set (`CONFIG_LIVE_URL_MISSING`) and requests nothing.
`build-release.ps1` refuses to build a live APK without a URL at all. Fixture mode needs nothing configured.

There is **no fallback** from live to fixture: an unreachable backend is `RECOVERABLE_ERROR` with Retry; the panel
says `backend http://<configured>` (the address is never shown or logged). **Live** release builds allow cleartext
HTTP (`plugins/withCleartextLocalDemo.js`) because the local backend has no TLS certificate; fixture builds do not.
The plugin reads the mode `prepare.mjs` wrote to `src/generated/buildConfig.json`, so run `prepare.mjs` before
`expo prebuild` (every build script does). Live HTTP timings go to logcat as `CMW_HTTP {"endpointId", "status", "ms"}`
— never a payload (TC-SEC-003).

## Build a release APK

```powershell
powershell -ExecutionPolicy Bypass -File mobile\scripts\build-release.ps1 -Mode fixture
powershell -ExecutionPolicy Bypass -File mobile\scripts\build-release.ps1 -Mode live      # URL from .env.local
```

It sets `JAVA_HOME` (JDK 17 — the default `java` on this machine is 1.8) and `ANDROID_HOME`, then builds a
**staging copy of the committed HEAD** at `<drive>:\cmw-build` (`-StagingDir` to change): `git archive` of `mobile/`
and `contracts/`, then `npm install`, `prepare.mjs --strict`, `expo prebuild` and `gradlew assembleRelease` for
`arm64-v8a` (the A17; `-Abis` to change). Why staging: React Native's C++ build (CMake + ninja) fails on Windows past
~250-character paths, which a deep checkout or worktree reaches; and the APK is then exactly a commit —
**commit before you build**, uncommitted edits are not in it (the script warns). Everything the build writes, prunes
or regenerates (`-Clean`) stays inside the staging directory; the script never deletes anything outside it. The
APK is copied to `mobile/release/cardiac-mri-workspace-<mode>-<yyyyMMdd-HHmmss>.apk` with `<apk>.build.txt` next to
it: build time, mode, contract version, whether a backend URL was configured (never the URL or a hash of it), git
sha, APK sha256 and the `adb install -r` line. `release/`, `android/` and every
`*.apk` are gitignored. The APK is signed with the template debug keystore — installable for device tests,
not a store build.

To check the JS bundle only (no Gradle): `npm run export:android`.

**Shared machine rule (while a GPU job runs on the same PC):** one Gradle build at a time on the PC, no
emulator. `build-release.ps1` stops the Gradle daemon after every build (`gradlew --stop`, pass or fail) and takes
`-MaxWorkers` (default 4) — lower it if memory is tight; "Gradle build daemon disappeared unexpectedly" is a daemon
the OS killed. Node tests and `expo export` are fine at any time.

## Where the code lives

| | Owner | Screens | Folder |
|---|---|---|---|
| **V1** | Phạm Tuấn Anh | SCR-02 Case List · SCR-03 Case Explorer · SCR-04 Error Inspector | `src/screens/v1-cases/` |
| **V2** | Vũ Hùng Anh | SCR-05 3D Inspector | `src/screens/v2-3d/` |
| **V3** | Bế Quốc Khánh | SCR-01 Study Overview · SCR-07 Experiment Comparison | `src/screens/v3-study/` |
| **V4** | Nguyễn Gia Đức Trung | SCR-06 Review / Correction · SCR-08 Findings | `src/screens/v4-review/` |

Each screen folder has a short README (in Vietnamese) on what its files do. In every folder the rule is the same:
a `.js` file draws (React Native), a `.mjs` file decides and never imports React or a `.js` file, so `node --test`
checks the same code Hermes runs. A screen folder never imports another screen folder (`test/registry.test.mjs` G8);
what two screens share lives in `src/api/`, `src/lib/` or `src/components/`. Tests are `mobile/test/*.test.mjs`
(CI runs all of them); `test/registry.test.mjs` also fails if a screen in `src/navigation/routes.mjs` has no file
or no default export.

The screen contract the navigator relies on:

```js
export default function CaseExplorerScreen({ runtime, nav, params }) { ... }
//   runtime.client.call(endpointId, params, options)  -> a screen state (src/api/states.mjs)
//   runtime.contract / runtime.config / runtime.mode   ('fixture' | 'live')
//   nav.push('SCR-04', { caseId, runId, variant }) · nav.pop() · nav.replace(...) · nav.reset(...)
//   params  the route params; src/navigation/routes.mjs lists what each screen REQUIRES
```

Render every non-success state with `src/components/StateView.js` (`<StateView view={view} onAction={...}>{(data) => …}</StateView>`)
so the `10` §8 state model looks and behaves the same on every screen.

### Shared pieces

| Module | What |
|---|---|
| `runtime.content` (`src/api/content.mjs`) | **the app's one binary path**: `content.uri(content_url)` → absolute URL for an `<Image>` (null in fixture mode); `content.bytes(content_url, {checksum, signal, kind})` → a screen state: SUCCESS `{bytes, size, checksum, verified}`, or `EMPTY_UNAVAILABLE` (`FIXTURE_NO_BYTES`, `NO_CONTENT_URL`, `REQUEST_ABORTED`), `TRANSPORT_UNREACHABLE` (network, timeout, 5xx), `CONTRACT_DRIFT` (not an artifact path of this backend, no `checksum` stated — nothing is fetched then — bytes that do not hash to `checksum`, an ETag that disagrees). Every response is counted in the gesture log, under the gesture open when it was sent. **No screen fetches bytes any other way.** |
| `useCall` (`src/api/RuntimeContext.js`) | `const { view, refetch } = useCall(runtime.client, endpointId, params)` — latest wins, LOADING on every refetch, the previous request aborted (its `signal` reaches the transport), aborted on unmount and when `enabled` turns false |
| `nav.setLeaveGuard(fn)` (`src/navigation/navigator.mjs`) | a screen with unsaved work registers `fn({type, screenId, params}) → true / false / Promise`; Back, the Android back button, tabs, push, replace and reset all ask it first, one prompt at a time (an action while a prompt is open is refused). **A guard must settle on every path:** a guard that returns a Promise must resolve it for each button *and* when the prompt is dismissed without one (`Alert.alert(..., { cancelable: true, onDismiss: () => resolve(false) })`); a Promise that never settles keeps the one-prompt latch closed and refuses every later Back, tab and push on that screen (SCR-06 does it, render check `V4q`). **Only the top screen is mounted**: a covered screen unmounts, its guard is dropped, and it must re-read what it needs — `nav.push(id, params, returnParams)` merges `returnParams` into the covered entry so Back reopens what was on screen |
| `src/lib/maskPng.js` | **the app's one mask PNG decoder** (fast-png): `decodeMaskPng(bytes, {width, height})` → `{width, height, data: Uint8Array of 0/1}`. Strict: 8-bit single-channel, values exactly 0/255, the expected slice size — anything else throws `MaskPngError` with code `CONTRACT_DRIFT` |
| `src/lib/mask.mjs` | a decoded mask → row runs (`maskRuns`) → one SVG path in source-pixel units (`runsToPath`), or its outline from the boundary pixels as closed loops (`maskOutlinePath`); `disagreementRuns(gt, pred)` / `disagreementMasks(gt, pred)` → TP / FP / FN |
| `src/lib/privacy.mjs` + `src/lib/screenCapture.js` | privacy mode: `usePrivacyMode(key)` blocks screen capture while a screen that shows MRI is open (on by default, kept for the session); it reports what is in force and never says ON without the native module |
| `src/lib/bytes.mjs` | `sha256Hex`, `bytesToBase64`, `base64ToBytes` — one copy each, Hermes has neither WebCrypto nor `Buffer` |
| `src/api/cache.mjs` | the per-slice response cache (`runtime.sliceClient` in live mode; the plain client in fixture mode), the MRI image store and the mask store. Keeps SUCCESS; keeps `EMPTY_UNAVAILABLE` only for `ARTIFACT_NOT_FOUND` / `GROUND_TRUTH_UNAVAILABLE`, 5 min; never errors. `clearNegative()` (SCR-03 and SCR-04 call it on open only) and `clearWhere(fn)` (one slice's keys). **Retry forgets only the slice it retries**, so a Retry cannot turn cached revisits into traffic |
| `src/lib/caseMode.mjs` | the case mode badge logic (`capabilityOf`), `PREDICTION_VARIANT`, the variant options and the variant remembered for this session |
| `src/components/tokens.mjs` (through `theme.js`) | Direction A design tokens (Clinical viewer): `color` (`bg` / `surface` / `field` / `raised`, `hair` separators, translucent `glass` over the image, text `t1` / `t2` / `t3`, `accent`, `live`, `warn`, `danger`; the older names stay as aliases), `overlay`, `errorClass`, `family` (colour + marker), `status`, `space`, `radius`, `size`, `type` (the type scale) and `font.numeric`; `test/shell.test.mjs` measures the contrast of every pair, glass over white tissue included. Which component to use for what: `src/components/README.md` |
| `nav.setContext({caseId, runId, variant})` | tells the header what the screen shows when the route params do not (SCR-03 picks its run itself); it may also report `title` / `subtitle`, `onSubtitlePress` (a run picker), icon `actions`, an `overflow` menu button and `details` sections for the Details sheet (`src/navigation/header.mjs` lists them) |
| `CHROME.VIEWER` (`src/navigation/routes.mjs`) | a full-bleed image screen opts in with `MyScreen.chrome = CHROME.VIEWER`: the app bar floats over it and the tab bar is hidden while it is on top; the screen draws `TopScrim` (`src/components/Floating.js`) over its image, under its own annotations, and keeps its content clear of the top 56 dp. Every other screen keeps the default chrome |
| `src/components/Provenance.js` | a folded row, closed by default, for artifact ids and checksums (`<Provenance title=… summary=…><IdLine>…</IdLine></Provenance>`) |
| `src/components/SessionCover.js` | covers the app after 5 min in the background or 10 min without a touch (`session.mjs`); "Clear cached images" (spec 12 §8) empties the image, mask and slice caches and reloads the open screen, unless it has unsaved work |

## V1 screens (SCR-02, SCR-03, SCR-04)

- **SCR-02 Case List** (Direction A, `A_cases.png`) — `case_list` for the configured study; de-identified ids; a
  search field, filter tabs with counts (All / Evaluation / Inference & review, the same derivation SCR-03 uses,
  TC-CASE-002); a typed id that is not on the page can be opened directly (the case screen checks it with the
  server). As a worklist: the **Dice of** picker (a sheet of the server's experiments) gives each 52 dp row its Dice
  from `experiment_cases` as a bar and three decimals; values for another variant are not shown. **Worst first**
  sorts by the rule of the server's outlier pick, whose own ranks are tagged "Outlier n/3", and lists the cases
  without a Dice under **No Dice for this experiment**, in words ("No GT", "Run failed", "Not in …"), never 0. How
  the Dice is read and sorted and the page summary are in the Details sheet behind Info; a row opens that
  experiment's run and variant.
- **SCR-03 Case Explorer** (Direction A, `A_viewer.png`) — opts in to the shell's viewer chrome: the slice fills the
  screen (opening at 1.6x fit, centred between the bar and the panel) under the floating app bar, which names the
  case and the model and experiment ("DINOv2 · EXP-D-100", a run picker when the case has several runs) and holds
  the privacy shield (accent only while the screen is really protected), Info and **more**. Over the image: corner
  annotations (mode, slice Dice), the layer chips (Ground truth, Prediction) and the draw-mode toolbar (Fill /
  Outline / Both; each solid outline on a black halo). One bottom panel holds the variant (Raw / Processed),
  **Slice 45 / 88** (`lib/sliceNumber.mjs`, 1-based, long-press for the scripted runs), the slider with a tick every
  10 slices and the transport (back 10, previous, Play / Pause, next, forward 10; hold previous / next to repeat).
  Pinch, pan and double tap (fit / 2x) as before. Built on `createCaseExplorer` (`cases.mjs`); asks for the
  variant on first use (no default). **Details** (Info): the slice with its z, the per-slice Dice exactly as the
  server sent it with variant and metric version, the MRI / prediction / ground-truth ids and checksums, the run
  line (run, model family, experiment, precomputed), the layers and why one is off, privacy. **Tools** (more): the
  entries to SCR-04 / SCR-05 / SCR-06, each disabled with its reason, outline width, fill opacity, Fit to screen
  and **Refresh this slice** (re-asks the server for the current slice only). Back from SCR-04/05/06 reopens the
  run, variant and slice that were on screen. The viewport double-buffers the picture: a new slice loads under
  the one on screen, which keeps its overlays until the new one has loaded, so Play shows no black frame. While
  the viewer shows a state instead of a slice, the corner Dice reads "—", Details reads "-" and the entries are
  disabled ("this slice did not load"). A case with **no analysis run yet** (`available_run_ids` empty) opens
  straight into the viewer with MRI + ground truth only: the app bar says "No analysis run", no run / prediction /
  metric / error request is made, and SCR-04/05/06 are disabled with "needs an analysis run" (`NO_ANALYSIS_RUN`).
  A run handed in by another screen that such a case does not list gets the same view, and every reason names it
  ("requested run … is not listed for this case"); it is never asked for.- **SCR-04 Error Inspector** (in the viewer's language) — only with ground truth: an *Inference & review* case gets a clear unavailable state,
  never an empty chart. TP / FP / FN are drawn from the two masks the server served for the slice, each class with
  a colour-blind safe colour (TP green, FP magenta with a dashed edge and swatch, FN blue) **and** a name, a pixel count and a layer chip that hides or shows it; the counts are compared with the server's FP / FN
  for that slice — only when the masks drawn are the ones the run metrics name (`reference_mask_id`,
  `prediction_mask_id`); otherwise the screen says they differ and compares nothing. The worst slice is the **server's** `worst_slice_selection`, first entry first (a button, numbered like every slice: Slice 53 / 88)
  — nothing is ranked on the phone (test V4x); an entry outside the volume is listed as such and never opened
  (no clamping). The per-slice profile places the server's entries by slice index; slices the server
  did not list are absent, not 0. Case metrics (Dice, IoU, FP, FN, RVE) exactly as the server sent them; entry to
  the 3D error view (SCR-05).
  Two gates come first. A block is listed only under the `rule_id` and `selection_version` the
  loaded contract pins; otherwise `SELECTION_RULE_UNSUPPORTED` / `SELECTION_VERSION_UNSUPPORTED` names the served
  value, with nothing listed, jumpable or profiled. A pinned block whose `slices` is not a list is
  `SELECTION_MALFORMED` (`readSelection`), not "no eligible slice". Run metrics for another
  `prediction_variant` than the one asked for get the V1 model's variant-mismatch state, with no case metric, worst
  slice, profile or server comparison.
- **Network evidence (L4, NFR-PERF-001 limb 2)** — the MRI bytes are fetched in JS and shown as a data URI (the
  path the 2D prototype measured), so every byte is counted: each slice switch writes one
  `CMW_GESTURE {"seq","kind","case","from","to","requests":[{"endpoint","bytes","ms","status"}],"cache_hit","bytes_total",…}`
  line when the slice is on screen; a request is listed under the gesture open when it was sent, never under a
  later one. After each scripted pass,
  `CMW_NET_TOTALS {"run","pass","gestures","requests","bytes","unattributed","late"}` records the requests no
  gesture line lists. No URL, host or payload is logged. Judge a capture on the laptop with
  `node mobile/scripts/l4-report.mjs <logcat.txt>` (rules R1–R8, `PASS` / `FAIL` / `CANNOT_JUDGE`; bytes per
  switch as n / p50 / p95 / max); the step-by-step session, with the rule table at the top, is
  **`tools/device/S1_L4_SCRIPT.md`**. `l4-report.mjs` does not judge `CMW_NET_TOTALS` (a design choice, the old log lines are
  unchanged): the bytes of `late` and `unattributed` requests do not count against the L4 limit, so read that line next
  to the verdict (the A9 judge, `device_judge.ps1`, does compare the two passes' totals, T3).
  Before the session, `node mobile/scripts/preflight-live.mjs --case CASE_0061` checks the live backend from the
  laptop with the app's own code: same `contract_version` as this checkout, the case, checksum-verified bytes,
  masks through `maskPng.js`, and a one-slice rehearsal of the L4 rules. The address is never printed.
- **Timing evidence (TC-PERF-001)** — every slice switch also logs
  `CMW_SLICE {"slice","ms_to_data","ms_to_image","ms_to_frame","meta_cached","image_seen_before","how","pass","dev","mode"}`.
  **Long-press the slice number** (the readout of SCR-03's bottom panel) for the scripted runs: **L4 15 + 15** (15 new slices, then the same 15 revisited)
  and **A9 30-step** (the TC-PERF-001 sequence, a warm pass then a measured pass). The phone computes
  nothing: `node mobile/scripts/slice-timing-report.mjs <logcat.txt>` prints n / p50 / p95 per pass
  (nearest-rank), and keeps DEV-build samples apart.
- **Stroke timing (TC-PERF-003, NFR-PERF-003)** — SCR-06 writes one line per stroke when its last frame has been shown:
  `CMW_STROKE {"stroke","slice","tool","px","strokes_before","runs_start","runs_end","ms_to_frame","moves","move_p50","move_p95","move_max","frames","gap_p50","gap_max","end","dev","mode"}`
  (`src/screens/v4-review/strokeTiming.mjs` says what each field is). `ms_to_frame` runs from the gesture's start in JS to the
  first `requestAnimationFrame` after the update that drew the first stamp; `move_*` is the same for each later move, `gap_*`
  the time between frames while painting, `strokes_before` and `runs_*` what the cost is read against. No case, run or review id,
  no coordinate and no pixel is logged. On the laptop: `adb logcat --pid <pid> -v threadtime > logcat.txt`, paint (about 30
  strokes on one slice, then a few on another), then `node mobile/scripts/stroke-timing-report.mjs logcat.txt` prints n / p50 /
  p95 / max by how many strokes were already committed and judges p95 <= 100 ms. The time leaves out the touch panel and ends at
  the frame callback, up to one frame before the pixels are lit.

## V2 screen (SCR-05) - a working skeleton

SCR-05 3D Inspector (`src/screens/v2-3d/`) is a **working skeleton** so that hero
steps H6 (open the 3D reconstruction, rotate / zoom / pan) and H7 (tap a region, jump to the contributing slice in
SCR-03) run end to end on real data. Vũ Hùng Anh completes, measures and defends it (TC-3D-001..005, TC-PERF-002).

- **Data.** `case_get`, `analysis_run_get`, `reconstruction_get` (the path token is `mask_id`; its value is the run's RAW
  or PROCESSED prediction mask id, or the ground-truth id from `ground_truth_slice_get`) through `useCall`; the mesh
  bytes through `runtime.content` (`/api/v1/artifacts/<sha256>.cmesh`, verified against the sha256 inside
  `mesh_artifact_id = MESH_<sha256>`). The mesh is the undecimated L0 surface in the
  voxel-index frame, format `cardiac-mesh/1` (`backend/mesh/artifact.py`); see `contracts/api/README.md`, "3-D mesh
  content". Fixture mode has no bytes, so it shows the honest unavailable state.
- **Viewer.** `viewerHtml.mjs` is one self-contained WebGL2 page for `react-native-webview` (adapted from the 3D viewer prototype in
  `prototypes/3d-viewer`, provenance in its header): orbit, pinch zoom, two-finger pan, prediction (orange) and ground-truth (cyan) layers with
  their own switch, an amber band for the selected 2D slice. The screen hands it only verified artifacts that fit the
  case's grid.
- **H7.** A tap resolves to `face_source_slice[t]` of the first triangle hit (not the floor of the hit point); the
  screen shows "slice n / total"; **Open in 2D** pushes SCR-03 at that slice for the same run and variant with
  `returnParams`, so Back reopens SCR-05 on that slice. A background tap clears the selection - nothing navigates by
  accident. SCR-03's 3D entry now passes the variant it shows.
- **Not done (owner):** error reconstruction (the 3D error representation is not decided yet; the screen says so), on-device FPS / stall / picking
  measurements, label toggles beyond the two layers, smoothing, landscape, the 3D plane as a surface (it is a band).
- **Tests.** `test/v2_inspector3d.test.mjs` (logic, golden artifact from the Python encoder, navigator round trip),
  `test/v2_viewer.test.mjs` (the viewer script in node against a stubbed canvas: decode, refusal of damaged files, the
  Python golden pick cases, tap -> slice, background tap, layers, gestures), and section 11 of the render smoke
  (the screen with the WebView mocked: references, verified bytes, handshake, H7, unavailable / error states).

## Render-smoke harness (test-only)

```powershell
cd mobile
npm ci
npm run test:render        # test/render/smoke.mjs, then test/render/touch_targets.mjs (both with ./test/render/hooks.mjs)
```

Renders the real shell and the **V1, V2, V3 and V4** screens in Node with **`react-test-renderer` 19.2.3** (exact-pinned
**devDependency**, MIT, **deprecated upstream**) and host-string stand-ins for React Native, react-native-svg,
safe-area-context and react-native-webview (`test/render/mocks/`; the WebView mock records the messages the screen sends); screens get the real runtime (`src/api/runtime.mjs`) — the generated fixture bundle, or a
fake live backend whose PNGs are encoded with `node:zlib`. It checks navigation, the state panels, the variant rule,
the slice cache, the overlay paths and the `CMW_GESTURE` byte counts. The harness prints its check count. Counts of drawn marks (overlay paths, chart dots, mask rects) leave icons out: an icon's Svg has a `testID` starting with `icon-`. `test/render/smoke.mjs` is in numbered sections:

| Section | What it renders |
|---|---|
| 1 – 4, 2b, 2c, 3b, 6 – 9 | the shell and **V1** (SCR-02, SCR-03, SCR-04): navigation, state panels, the variant rule, the slice cache, overlays and the `CMW_GESTURE` byte counts; the hardware back button and leave guards; `useCall` aborting when disabled; Back from SCR-04 (`R1`..`R3`) and from SCR-06 (`R4`, `R5`) restoring SCR-03's run, variant and slice (the SCR-05 entry's `returnParams` are held by `V2R14`); overlay styles `O1`, `O2`, error colours `C1`, Play / hold / double tap `P1`..`P3`, privacy mode `V5`; Direction A: the app bar a viewer reports, the bottom panel, chips and toolbar, the Tools sheet and the Details sheet (`A1`..`A4`), SCR-04's class chips (`C2`), no black frame between slices (`F1`) |
| 5 | **V3**: SCR-01 and SCR-07 on the fixture runtime |
| 10 | **V4**: SCR-06 Review / Correction and SCR-08 Findings against a stateful fake backend that answers like the real one (hero steps H8 / H9) — checks `V4a`..`V4q`, including the leave guard (and that dismissing its prompt is an answer, `V4q`), a stale revision, continuing a `CORRECTED` review, a slice of another mask than the run's artifact (`V4o`) and another reviewer's newer version (`V4p`); the upgrades: note privacy warning (`V4r`), source edge and Hold: source (`V4s`), sizes in px and the brush ring (`V4t`), the flag reason (`V4u`), the review history (`V4v`), findings newest first, filter tabs and chips and Export PDF without expo-print (`V4w`); the Direction A restyle: the viewer chrome and the slice row that no text can push (`V4x`, `V4xa`), Hold source that does not fade (`V4y`), the view and Undo after Save (`V4z`) |
| 11 | **V2**: SCR-05 3D Inspector (viewer chrome) on the live runtime with the WebView mocked (H6 / H7): the bottom panel, the Details the screen reports to the shell, the states, privacy, the insets — checks `V2R1`..`V2R20` (the page's own tools are pressed in `test/v2_viewer.test.mjs`, the canonical geometry fixture in `test/v2_geometry.test.mjs`) |
| 12 | **Shell**: the header (name, case, run, Back, Live / Fixture), the tab bar, the Details sheet behind Info (and that it hides under the session cover), the state panel (placeholder, code, one action, folded details), the session cover (idle, background, back button), Clear cached images, and the viewer chrome a screen can opt in to (floating app bar, no tab bar) — checks `H1`..`H9` |
| 13 | **V1**: SCR-02 as a worklist on a fake backend — search, filter tabs with counts, Dice bars, No GT, worst first with the No Dice group, the server's outlier tags, a variant mismatch — checks `W0`..`W4` |

- **Touch targets.** `test/render/touch_targets.mjs` runs after the smoke and prints `TOUCH TARGETS PASS - N checks`. It
  renders every shared component of `src/components/` (and the shell's tab bar, header and sheets) and checks that each
  touchable reaches 48 dp: its height from the styles plus its `hitSlop` (`hitSlopFor()` in `tokens.mjs`), and a
  `minWidth` where the label can be shorter than 48 dp. It also fails if a new `src/components` file with a touchable is
  not listed in it. Style arithmetic only: the phone's own check is the uiautomator dump of the device session.
- **In CI in one job only** — `mobile-render-bundle` runs `npm ci --ignore-scripts` from the lockfile, then
  `npm run test:render`, then a fixture-mode `expo export`; every other CI job runs without
  `node_modules`. Still run it locally before pushing screen changes. Each vertical adds its checks in its own
  section, next to the V1 ones.
- **A run that does not finish fails, it does not hang.** A watchdog (`test/render/watchdog.mjs`, tested without
  `node_modules` by `test/renderWatchdog.test.mjs`) ends the run after 8 minutes (it takes about one; set
  `RENDER_SMOKE_TIMEOUT_MS` to change it) with `FAIL WATCHDOG ... the last check that ran was <id>` and exit code 1:
  a request that is never aborted or a leave guard that never settles shows up as a red run naming the
  last check, not as a job that runs until the runner's own limit.
- **Evidence of logic only, never device evidence.** No frame, gesture, decode time or network on a phone is
  measured by it; that evidence is logcat from the A17.

## Layout

```text
mobile/
  App.js  index.js  app.json  metro.config.js  package.json  package-lock.json
  plugins/withCleartextLocalDemo.js    cleartext HTTP to the local backend, live builds only
  scripts/prepare.mjs                  generated inputs: fixture bundle + build config
  scripts/build-release.ps1            release APK + timestamp file
  scripts/l4-report.mjs                laptop-side L4 verdict from a logcat capture (CMW_GESTURE)
  scripts/slice-timing-report.mjs      laptop-side TC-PERF-001 percentiles from a logcat capture (CMW_SLICE)
  scripts/preflight-live.mjs           laptop-side check of the live backend before a phone session (P1-P6)
  src/config.mjs                       build mode, base URL, study id
  src/api/                             contract.mjs, states.mjs (7 screen states + error codes), client.mjs,
                                       http.mjs, content.mjs, cache.mjs, runtime.mjs, RuntimeContext.js (useCall)
  src/lib/                             bytes.mjs, mask.mjs, maskPng.js, textDecoderLatin1.mjs, viewMath.mjs, caseMode.mjs,
                                       privacy.mjs, screenCapture.js, sliceNumber.mjs (the one slice number)
  src/components/                      tokens.mjs + theme.js (design tokens), icons.js, AppHeader.js, Controls.js,
                                       ListRow.js, MetricStrip.js, Floating.js, DetailsSheet.js, StateView.js,
                                       stateCopy.mjs, CapabilityBadge.js, Provenance.js, session.mjs + SessionCover.js,
                                       README.md (which component for what)
  src/navigation/                      routes.mjs (screen table), navigator.mjs (stack, leave guards),
                                       header.mjs (header text), Navigator.js
  src/screens/v1-cases v2-3d v3-study v4-review/   the screens, one folder per owner, each with a README
  src/generated/                       written by prepare.mjs, gitignored
  test/*.test.mjs                      node --test (CI)
  test/render/                         render-smoke harness (devDependency; CI job mobile-render-bundle)
```

Phone-session tooling (device_session.ps1, the L4 and A9 procedures) lives in `tools/device/`.

Rules: product code never imports `prototypes/**` (`test/registry.test.mjs` G3), never imports from `test/` (a device
bundle has no `node:fs`; G4), no screen folder imports another (G8), and no screen invents a contract value — if the
contract does not say it, the screen says it is unavailable.
