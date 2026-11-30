# Hooks bake-off 4: narrated headline vs quote (2026-11-30)

12 segments (6 Joey, English, campaign rules; 3 English and 3 Arabic from the hooks-2 test data), 1 sample each, real Azure gpt-5-mini through the project adapter. No stronger deployment exists (gpt-5, gpt-5-chat, gpt-4.1, gpt-4o, gpt-5.1, gpt-5-nano, gpt-4.1-mini, o4-mini all 404, `probe.py`), so "stronger" = the same model at reasoning_effort high. Cost per clip stays far under 0.05 USD (3 calls of about 1.5k tokens in and 2 to 4k out on gpt-5-mini, order of 0.01 USD; not metered per call here).

| variant | quote | copies 4+ words | first person | ungrounded name/number | judge: narrated | judge: invented | judge: off-topic | mean s |
|---|---|---|---|---|---|---|---|---|
| base (today) | 2 | 3 | 2 | 2 | 3 | 0 | 2 | 43 |
| narrate (3 calls, new texts) | 0 | 0 | 0 | 3 | 11 | 0 | 3 | 58 |
| high (same, effort high) | 0 | 0 | 0 | 1 | 9 | 0 | 2 | 236 |
| one (1 call) | 0 | 0 | 0 | 2 | 7 | 2 | 4 | 28 |

All 12 lines pass `hook_rules` in every variant. Judge columns are gpt-5-mini's own reading (low effort), not taste. Off-topic for the Joey rows counts "not about the campaign story"; two of the three narrate cases are clips that are mostly a product/chat segment.

Reading: the new texts remove quotes, 4-word copies and first-person lines; high effort is 4x slower for no mechanical gain; one-call is fastest but the judge flags 2 invented lines. **Adopted: `narrate`** (`hook_prompts.py`, wired in `vendors.py`). Known weak spots: "650 pound boat" has a number not in the 160-char view the check saw (to verify against the full clip), and 3 lines are judged off-topic. The owner's blind pick on `blind.html` is the real test; if it does not beat the old lines, revert the three texts in `vendors.py`.

Note: the `narrate` rows were re-run once after adding "never call anyone 'the speaker'" (first run had "Can the speaker assume success in AI?"). Other variants ran before that one-line rule.
