# CRR by Nazmak · Living landscape

Drag the landscape, pause or replay. Focus the playback bar and use the
horizontal arrows for captions, vertical arrows for fine adjustment and
Home or End for the full range. The 38-second story opens paused when
reduced motion is requested. Explore materials opens 16 synthetic examples.

The opening follows crushed concrete from demolition to road base.
Later scenes show competing loads, a changed offer, a trial against the
revised forecast and a buyer looking for a carbon input.

## Calculation boundaries

[The projection](../../../src/crr/showcase.py) computes a single case for
the page. Engineering tests still exercise all 12 network configurations.
Each percentage is rounded once from the original decimal inputs.

| Example | Approximate result | Denominator |
| --- | ---: | --- |
| Usable aggregate | 85% | Input mass of the concrete load |
| Increase in supplier return | 38% | Current net return on the same quantity |
| Reduction in buyer cost | 20% | Purchase of equivalent new material |
| Improvement in joint gain | 8% | Joint gain from choosing the largest individual gain first |
| Trial before review and fees | 99% | Revised forecast of joint gain |
| Trial after review and fees | 96% | Same revised forecast |

These comparisons cannot be added together or used as guaranteed savings.

## Rendering and accounts

[The renderer](../../../src/crr/industrial_scene.js) uses canvas layers,
seeded sprites, contact shadows and height-derived normals and occlusion.
A procedural floating-point sky is tone-mapped into dawn and dusk layers.
These effects approximate lighting in an illustration without downloading
an HDR file, external imagery or video.

The [standalone build](PHASE-5.md) and development story are anonymous.
The developer workspace remains at `/workspace/login`. With Nazmak configured,
the header links to `/login` and `/signup`. These pages support email codes,
resending, password sign-in and optionally Google. Organization membership
is still required. Verify real email delivery and OAuth separately.

## Verification

Windows development used Python 3.12.16, uv 0.13.7, SQLite 3.53.1,
pytest 9.2.0, Ruff 0.17.6 and mypy 2.4.1. Ruff initially flagged import order,
corrected before the final checks. Run the [quality gates](PHASE-3.md)
and the [build and verification commands](PHASE-5.md).

The focused suite passed 171 tests using the Windows TestClient wakeup
shim and a simulated provider. The only warning concerned Starlette's
deprecated httpx integration. PostgreSQL checks run in CI.

```sh
uv run --locked --extra dev pytest tests/test_workspace*.py tests/test_nazmak.py tests/test_nazmak_release.py tests/test_md014_security_fixes.py tests/test_industrial_sources.py tests/test_recipient_comparison.py tests/test_recipient_discovery.py tests/test_showcase.py tests/test_md022_routes.py -q
```

Edge 159.0.4402.78 exercised the generated English and Arabic story and demo
at 320×568, 360×640, 390×844, 768×720, 844×390 and 1280×880.
Across these 24 layouts the local harness checked 384 material selections
and 336 playback positions including keyboard navigation, dialog fit,
return and replay. Physical devices and public hosting remain unverified.
