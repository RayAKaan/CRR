# Handoff - CRR landing page transformation

For a new session that receives the "CRR - Complete Landing Page Experience Engineering &
Visual Transformation Directive". Read this before touching code.

## 1. Identity and location

| | |
|---|---|
| Repo | `H:\CRR` (branch `eng/md020-integrated-product`) |
| HEAD at handoff | `93e3e299126bc9bb4ef2f2ffbb100810a4a2e320` (tree `5d0b6e7b…`) |
| Landing page source | `H:\CRR\src\crr\routing_web.py` + `H:\CRR\src\crr\static\routing\` |
| Original handoff zip | `C:\Users\Rayyan Khan\Downloads\CRR-Routing-OpenCode.zip` (extracted to `H:\CRR\.tmp\crr-routing\works\`) |

The landing page is the supplied "CRR · Follow a load" routing experience. It is NOT in a
separate repository - it lives in this repo under `src/crr/static/routing/`.

## 2. File roles (`src/crr/static/routing/`)

| File | Role |
|---|---|
| `index.html` | shell; loads catalog.js, district.js, motion.js, experience.js, design.css |
| `experience.js` (543 lines) | content, navigation, chapters, slider, workspace, edit form, results, report, i18n, click handler, `boot()` |
| `district.js` | canvas industrial-district illustration |
| `motion.js` | canvas motion plates, colour reveal, vehicle on path |
| `catalog.js` | fictional data (6 materials x 2 uses) + `evaluate()` |
| `design.css` (2015 lines) | responsive + print styles; TWO `:root` blocks - the ACTIVE palette is the later one (~line 974) |
| `assets/` | woff2 fonts (ar, mono, sans, serif) |

Model (`catalog.js evaluate`): `net = t*(p - k) - f` per route; current `= t*baseline`;
route excluded as `"spec"` (requirements unconfirmed), `"capacity"` (cap < t) or `"quote"`
(freight null). Winners = all values equal to the max (index 0 = current).

Other UIs in the app (do not confuse them):
- `/value-scan` and `/workspace/value-scan` - the HDPE Value Scan SPA (`src/crr/static/value_scan/`,
  `value_scan_workspace.py`). Preserve it.
- `/workspace` - the INTERNAL dashboard (17 sections), pinned by tests. Do NOT replace it.

## 3. Run and validate

Serve the app:
```
cd H:\CRR
$env:CRR_DATABASE_URL="sqlite:///./crr-demo.db"
.venv\Scripts\python.exe -m uvicorn crr.api:app --host 127.0.0.1 --port 8390
```
Landing: http://127.0.0.1:8390/  (`/routing` too)

Frontend harnesses (in `H:\CRR\.tmp\crr-routing\works\`; re-extract the zip under
`H:\CRR\.tmp` if `.tmp` was cleared):
```
node check.cjs                                   # 25 model assertions
$env:CRR_CHROME="C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$env:CRR_PAGE="H:/CRR/src/crr/static/routing/index.html"
python smoke.py                                   # full route/tonnage/save/print/RTL/responsive flow
python touch.py                                   # mobile touch, reduced motion, offline, no external requests
```
Note: `smoke.py`/`touch.py` resolve `CRR_PAGE` as a FILE path (`as_uri()`), so point it at the
static `index.html`, not the HTTP URL. Playwright is installed in SYSTEM Python, not `.venv`.

Backend regression (only needed if Python changes):
```
$env:CRR_TEST_POSTGRES_URL="postgresql+psycopg://postgres:crr@127.0.0.1:5432/crr_test"
$env:CRR_PG_CONTAINER="crr-pg-verify"
.venv\Scripts\python.exe -m pytest tests/ -q
```
Baseline at `d7f2e46`: 743 passed, 2 skipped, 0 failed. PostgreSQL = Docker `crr-pg-verify`
(postgres:16) on 127.0.0.1:5432, user `postgres`, password `crr`, database `crr_test`.

## 4. Already done (continue from here)

Commit history relevant to the landing:
- `d7f2e46` - served the supplied routing experience as the entry (`/`, `/routing`); static
  mount `/routing-static`; `routing_web.py`.
- `93e3e29` - **(latest)** added semantic state tokens to `design.css` (`--c-infra`,
  `--c-baseline`, `--c-opportunity`, `--c-selected`, `--c-processing`, `--c-constraint`,
  `--c-text`, `--c-text-2`), coloured winning rate/row with the selected treatment, and added an
  explicit state legend (`.ratekey`) to the Net value comparison via `ratekey()` in
  `experience.js`.

Verified at `93e3e29`: `check.cjs` 25/25, `smoke.py` routes OK (no page errors), `touch.py`
no errors / no external requests.

## 5. Not done yet (the bulk of the directive)

Map the directive sections to the work:
- §4 colour system: tokens exist; still need consistent SEMANTIC application across map, material,
  route lines, trucks (district.js/motion.js) and every label paired with colour.
- §5 industrial world: persistent factory anchor, source always identifiable, material visual
  identity, trucks with real direction along routes, distinct destination ROLES (buyer vs
  processor vs manufacturer), coherent network.
- §6 motion system: ambient / functional / narrative categories.
- §7 monochrome-to-colour staged reveal (marker -> building -> line draw -> label).
- §8 camera / spatial storytelling (continuous, attention-directing).
- §9 opening experience; §10 current-state explanation; §11 branching "New uses" exploration.
- §12 Net value: slider drives physical + economic view; capacity states; full economic
  breakdown; ONE coherent state model (never show selected buyer A while highlighting route B).
- §13 dark chapter continuity; §14 material detail interface; §15 typography scale pass.
- §16 chapter-aware navigation (current/total/description); §17 interaction feedback.
- §18 map labels; §19 shared experience state across sections.
- §20 global pause/resume affecting ALL motion + prefers-reduced-motion.
- §21 scroll behaviour; §22 responsive composition (mobile = deliberate vertical journey).
- §23 performance/rendering; §24 accessibility/browser correctness (+ Arabic RTL).
- §25 CRR factual integrity (Potential / Candidate / Feasible / Selected / Agreed / Executed /
  Verified - never imply a transaction or verified outcome).
- §26 generate missing vector assets in the same art direction.
- §28 validation: full journey, screenshots at 1920x1080, 1440x900, 1024x768, 768x1024, 390x844,
  360x800, before AND after, plus animation states.

## 6. Constraints and gotchas

- NEVER work in `H:\creator-network` (user directive). Keep all temp under `H:\CRR\.tmp`
  (gitignored).
- PowerShell 5.1: no `&&`, `||`, `head`, `tail`. Use `;` and `Select-Object`.
- Port 8390: stop any server you started before handing back:
  `Get-NetTCPConnection -LocalPort 8390 -State Listen | % { Stop-Process -Id $_.OwningProcess -Force }`
- Do not weaken tests. `check.cjs`/`smoke.py`/`touch.py` must stay green after every change.
  `smoke.py` asserts exact strings (e.g. `.rates .best` contains `8,565`, `Charcoal`, `7,500`;
  `#returns .rates>div` count == 3; RTL no-overflow at 320-1440). Keep those selectors/text intact.
- Keep B1-B6 held, synthetic-only data, advisory-only AI, loopback only, no production, no public
  deployment, local commits only.
- `design.css` has two `:root` blocks; edit the ACTIVE (later) palette.

## 7. Exact next steps

1. Confirm baseline: run `check.cjs`, `smoke.py`, `touch.py` at `93e3e29`.
2. Capture BEFORE screenshots at all six viewports (Playwright, served URL or file).
3. Work in verified increments, highest-impact first: §7 colour reveal -> §5/§6 illustration
   motion -> §12 Net value -> §16 nav -> §22 mobile. Keep harnesses green.
4. Commit each increment locally with what changed and what was verified.
5. Finish with the full journey test, AFTER screenshots, and - only if Python changed - the
   backend regression.
