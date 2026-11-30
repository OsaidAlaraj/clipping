# Baton: developer (footage) -> next role (2026-11-30)

**Branch / commit:** claude/b2-footage-fa8c74 (merged with feature/phase-e-posting). Not pushed.
**Task in one line:** robust footage fetch (P44), auto fetch from the brief, reference-zip logos with variants, example clips as style references.
**Done:**
- `fetch.py`: single ranged stream (parallel measured useless, P56), resume, drop handling, true page causes; `core.Deferred` + worker parking: quota/drops wait and retry (3 h x 8), alert `footage_waiting`; progress `fetch` object in /api/progress.
- Permission: backend fills "From the campaign brief" for links on the brief's own list (`brief_refs`, `brief_wiring.on_list`); everything else still `no_permission`.
- `campaigns.approve` calls `reference_intake.start` (never blocks approval): footage -> fetch_source jobs, zip and Vimeo examples -> `fetch_reference` jobs. `ref_zip.py` safe zip (size/count/ratio caps, zip-slip, image/video only). Logo group -> ONE brand asset, `variants` (tone dark/light by luminance), `origin='reference_zip'`; alert `reference_logo` for none/several. Example clips -> `style_references` (link only). Migration 031.
- Tests: test_32_footage_fetch, test_33_reference_intake (real Joey zip, real HTTP servers). Real run: real Drive file, 12 MB downloaded and resumed; real Joey zip opened -> 1 logo, 2 variants (dark + light).
**Verified how / not verified:** see the last test run noted in the final message; no full suite. Not run against the live app or DB.
**Decisions (reversible):** primary logo file = light version; example clips not downloaded; parallel downloads dropped; language of auto footage = brief language else en.
**Open risks / owner:** alert action buttons need the alerts UI (P53); render must choose logo variant by brightness (not built); the zip URL in P36 is truncated, the saved copy `.data/joey-ref/ref.zip` was served from a local test server; restart the app to use any of this.
**Anything NOT to redo:** the parallel-download experiment; line endings are mixed per file (preserve them).
