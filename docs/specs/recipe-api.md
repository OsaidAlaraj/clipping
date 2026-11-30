# Recipe API: the controls resolver (backend contract for the F1 Recipe sheet)

Built by the resolver session, 2026-11-30. Code: `backend/clipping/recipe.py`, routes in `backend/clipping/api.py`, migration `032_recipes.sql`, tests `backend/tests/test_34_recipe.py`. Spec: `docs/specs/spine-and-controls.md`, `docs/ia-map.md` D2, wireframes section 4 and 7. Closes the backend half of P11 and P19.

## 1. What it does

For a clip, a project (one video), a campaign and an account, it answers one question per automatic decision: **what value runs, why, and who decided.** The pipeline asks the same resolver, so the screen and the render never disagree.

Resolution order, strongest first:

1. **Campaign rule** (`campaign_rule`): a lock from the approved brief. It can only be narrowed, never widened.
2. **Clip** override (`clip`)
3. **Project** Recipe (`project`)
4. **Account** default Recipe (`account`)
5. **System** Auto (`system`)

Two kinds of campaign rule:
- *Fixed value* (`locked: true`): the brief requires or forbids the logo, so `brand` is on or off and nothing below can change it.
- *Limits* (`locked: false`, row has `limits`): the brief gives a clip length range. Lower levels choose inside it; a value outside is clamped and the row says so.

**Master Auto.** Each level has `auto`. When the nearest level that exists has `auto: true`, the system chooses everything: that level's own settings are kept but ignored, and so are the broader levels below it. Locks still apply, and a narrower level still counts (a clip override over an Auto project works). **No row at a level means it inherits**; `auto: true` means "system chooses". `DELETE` removes the row.

## 2. The decisions (the rows)

| key | group | kind | values | what it controls |
|---|---|---|---|---|
| `clips` | find | number 1 to 40 | int | the most clips one video gives (the cut-off can keep fewer) |
| `length` | find | range | `{min_s, max_s}` | clip length, inside the campaign's range |
| `cutoff` | find | number 0 to 90 | int | score cut-off as a percentile of the video's moments (`moment_rank.THRESHOLD_PERCENTILE`, 30 today) |
| `tighten` | edit | switch | on / off | cut dead air, trim edges |
| `zoom` | edit | switch | on / off | emphasis zooms |
| `camera` | edit | choice | `follow_speaker`, `centre`, `blur_pad` | framing |
| `layout` | edit | choice | `single`, `gaming`, `split`, `reaction` | layout |
| `music` | sound | switch | on / off | licensed bed |
| `hook` | look | switch | on / off | hook text on screen |
| `hook_style` | look | choice | `top`, `middle`, `bottom` | hook position |
| `captions` | look | switch | on / off | burned-in captions |
| `caption_style` | look | choice | the caption style names (`karaoke_clean`, `bold_pop`, `speaker_label` ...; the row's `choices` lists them) | caption look |
| `brand` | look | switch | on / off | logo, overlay, end card (locked when the brief says) |

Order of the rows is the order of the Recipe sheet; `group` is `find` / `edit` / `sound` / `look` (Look items link to Look).

## 3. Row shape (what `effective` returns)

```json
{
  "key": "music",
  "group": "sound",
  "label": "Music",
  "kind": "switch",
  "help": "A licensed bed under the voice when the clip suits one.",
  "value": false,
  "mode": "auto",
  "reason": "No bed: speech-heavy clip.",
  "source": "system",
  "locked": false
}
```

- `mode`: `auto` (nobody chose; the system decided), `on`, `off`, or `value` (a number, range or choice was set).
- `value`: the effective value. Switch: `true` / `false`. `null` means "decided when the clip is made" (music, layout before the first render); `reason` says so.
- `source`: `campaign_rule | clip | project | account | system`. UI wording: system = "auto", campaign_rule = "campaign rule", the rest "you set (clip / video / account)".
- `locked`: `true` only for a fixed campaign rule. Grey the control.
- `limits` (only when a campaign rule gives bounds): `{"min_s": 20, "max_s": 45}`. Draw the slider inside it.
- `choices` (kind `choice`): the allowed values.
- `reason` is one plain sentence, English only (the strings are the server's; F1 can map by `key` + `source` for Arabic until a string table exists).

A value the owner set is shown with `mode` `on` / `off` / `value` and `source` of its level. A value narrowed by the campaign has `source: "campaign_rule"` and `mode: "value"`.

## 4. Endpoints

All need the owner's session like every other `/api` route. `level` is `account`, `project` or `clip`; `ref_id` is the account id, the **source asset id** (a project is one video), or the clip id. Wrong level: 404.

### `GET /api/recipes/{level}/{ref_id}/effective[?campaign_id=...]`
The rows for that level's context. `campaign_id` is only for `level=account`: it shows that campaign's locks too (the New project sheet, before a video exists).

```json
{
  "auto": false,
  "counted": ["project"],
  "levels": {
    "clip": null,
    "project": {"auto": false, "settings": {"music": {"mode": "off"}, "clips": {"mode": "value", "value": 6}}},
    "account": null
  },
  "rows": [
    {"key": "clips", "group": "find", "label": "Number of clips", "kind": "number", "help": "...", "value": 6, "mode": "value",
     "reason": "You set it for this video.", "source": "project", "locked": false},
    {"key": "length", "group": "find", "label": "Clip length", "kind": "range", "help": "...", "value": {"min_s": 20.0, "max_s": 45.0},
     "mode": "value", "reason": "The brief says clips are at least 20 s and at most 45 s.", "source": "campaign_rule", "locked": false,
     "limits": {"min_s": 20.0, "max_s": 45.0}},
    {"key": "music", "group": "sound", "label": "Music", "kind": "switch", "help": "...", "value": false, "mode": "off",
     "reason": "You set it for this video.", "source": "project", "locked": false},
    {"key": "brand", "group": "look", "label": "Brand assets", "kind": "switch", "help": "...", "value": true, "mode": "on",
     "reason": "The brief requires the logo on every clip.", "source": "campaign_rule", "locked": true}
  ]
}
```
(Rows trimmed; the real answer has all 13, in the table's order.) `auto` is the master switch of the nearest existing level. `counted` lists the levels whose settings count. `levels` is the stored data, for the sheet's "reset" and "inherits" states (`null` = no row).

### `GET /api/recipes/{level}/{ref_id}`
What is stored at that level.
```json
{"level": "project", "ref_id": "9c1e...", "exists": true, "auto": false, "settings": {"music": {"mode": "off"}}}
```
`exists: false` with `auto: true` and `settings: {}` when nothing is saved (the level inherits).

### `PUT /api/recipes/{level}/{ref_id}`
Saves the whole level (a key left out goes back to Auto). Body, either:
```json
{"auto": false, "settings": {
  "music": {"mode": "off"},
  "tighten": "auto",
  "clips": {"mode": "value", "value": 12},
  "length": {"mode": "value", "value": {"min_s": 25, "max_s": 40}},
  "caption_style": {"mode": "value", "value": "bold_pop"}
}}
```
or `{"preset": "Podcast"}` (copies the preset's settings into the level and turns master Auto off). Switches take `{"mode":"on"|"off"}`; anything with a value takes `{"mode":"value","value":...}`; `"auto"` or `{"mode":"auto"}` drops the key. Returns the same body as `GET /api/recipes/{level}/{ref_id}`. After a save the next clip uses it; clips already made are not re-rendered ("changing a row changes the next clip only", acceptance criterion 6).

Refusals (HTTP 400, body `{"error": "<sentence>", "code": "bad_recipe" | "campaign_lock"}` like every other route; show the sentence):
- a value that is not valid ("Number of clips must be between 1 and 40.");
- a choice that fights a campaign lock ("Brand assets is fixed by the campaign. The brief requires the logo on every clip.");
- a clip length wider than the campaign allows ("The campaign allows clips of 20 to 45 seconds. ...").

### `DELETE /api/recipes/{level}/{ref_id}`
Removes the level's row; it inherits again. Returns the `GET` body (`exists: false`).

### `GET /api/recipes/presets`
```json
{"presets": [
  {"name": "Gaming", "builtin": true, "settings": {"layout": {"mode": "value", "value": "gaming"}, "zoom": {"mode": "off"}, "...": "..."}},
  {"name": "Podcast", "builtin": true, "settings": {"length": {"mode": "value", "value": {"min_s": 20, "max_s": 60}}, "caption_style": {"mode": "value", "value": "speaker_label"}}},
  {"name": "Stream", "builtin": true, "settings": {"...": "..."}},
  {"name": "Mine", "builtin": false, "settings": {}}
]}
```
Apply one with `PUT .../{level}/{ref_id}` and `{"preset": "Podcast"}`. "Mine" is the owner's own (always listed, empty until saved).

### `PUT /api/recipes/presets/mine`
Body `{"settings": {...}}` as above (no `auto`, no locks: a preset is just a bundle). Returns the preset `{"name": "Mine", "builtin": false, "settings": {...}}`. The built-in three are not editable.

### `GET /api/projects/{source_id}/filtered`
The moments set aside for one video.
```json
{"filtered": [
  {"id": "5d2a...", "start_s": 612.0, "end_s": 655.5, "score": 0.69, "reason": "Scored 0.69, below this episode's cut-off of 0.69.",
   "layer": 2, "engine": "own", "origin": "engine", "hard_rule": false, "can_bring_back": true},
  {"id": "77b0...", "start_s": 1203.0, "end_s": 1240.0, "score": null, "reason": "Contains a term the brief says to avoid.",
   "layer": 1, "engine": "own", "origin": "engine", "hard_rule": true, "can_bring_back": false}
]}
```
`layer`: 1 a hard rule (lock icon, no bring back), 2 the score cut-off ("Loosen the cut-off" opens the `cutoff` row), 3 the cap on the number of clips. Sorted hard rules first, then best score first. (The campaign-wide list stays in `GET /api/feed` as `filtered`.)

### `POST /api/candidates/{candidate_id}/bring-back`
Brings a filtered moment back (it is cut like any other and the engine learns from it). Refused with 400 (`code: hard_rule`) and "A rule of the campaign set this moment aside, so it cannot be brought back." for a layer 1 moment. The older `POST /api/candidates/{id}/rescue` still exists and does the same without the hard-rule check; F1 should use `bring-back`.

## 5. What runs (the pipeline obeys the same rows)

- **Find (moments stage):** `clips`, `length`, `cutoff` ride on the content profile the engine already runs with (`profiles.Profile.fixed_clips`, `length_min_s/max_s`, `cutoff_pct`). Applies when the moments are found for a video, so changing them re-runs nothing by itself; the next moment run uses them.
- **Render stage:** `tighten`, `zoom`, `caption_style` overlay the account template's flags only when the owner chose (Auto leaves the template alone); `captions: off` renders without captions (label and hook still draw); `hook: off` renders without the hook text; `hook_style`, `camera`, `layout` set the render's position, crop and layout (a clip-editor pick still wins for position and layout and counts as the clip-level choice); `music: off` skips the music stage and stores the reason; `brand: off` attaches nothing (the brief's lock overrides).
- Every render stores what it used in `clips.render_meta.recipe`: `{key: {value, mode, source}}`, for the "why" line on the review screen.

## 6. Data and migration

Table `recipes` (`level` account / project / clip / preset, `ref_id`, `name`, `auto`, `settings` jsonb), row-level security like the other owner tables. Built-in presets Podcast, Stream, Gaming are rows with no owner. Migration `032_recipes.sql` also moves the `content_profiles` values that were edited by hand on 2026-11-29 (P19 note) so a rebuilt database matches the live one: it only changes a profile that still has the old value, so the live database and later edits are untouched.

## 7. Known limits (for F1 and the owner)

- Reasons are English sentences from the server. Arabic needs a string table keyed by `key` + `source`; not built.
- `music`, `layout` and `hook` rows read "decided when the clip is made" (`value: null`) for a clip that has not been rendered yet.
- The weekly clip cap (`clips_per_campaign_per_week`) and the portfolio share are not rows; they still cut the number of clips after the moments are found.
- The account in a project's effective rows is the one the pipeline would pick for that video; it can change when accounts change.
- `GET /api/recipes/{level}/{ref_id}/effective` for a clip uses the clip's own campaign version, so a later brief change shows its locks on old clips too.
