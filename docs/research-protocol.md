# Research protocol (every research or "find a library" task follows this; owner rule 2026-11-30)

The owner caught first-result shopping. A claim is not a fact until checked.
1. **Candidates from at least three kinds of source**: a web search with several phrasings, GitHub search sorted by stars with a recent `pushed` filter, and one of: papers or leaderboards, awesome lists, the library's own docs or issue tracker, Hugging Face.
2. **Facts from the source, not from a snippet**: use the GitHub API (stars, licence, `pushed_at`, open issues, archived, release date), `pip index versions`/npm for the latest release, and open the README and one real source file for the capability claimed.
3. **Tag every claim** `[verified]` (checked, with how) or `[unverified]`. A table row without a tag is not allowed.
4. **Fit checks**: licence compatible with a private local tool (GPL/AGPL fine, non-commercial not), maintained (pushed in the last 6 months), runs on Windows + GTX 1660 Ti 6 GB + Python 3.14 (or says why not), Next 16 / React 19 for UI libraries, **Arabic RTL** for anything visual.
5. **Test on our own material**: define 3 to 5 measurable checks first, run the top two on the same input, show numbers. Adopt only a measurable winner (owner rule: pick the best, not what works). Prefer a mature library over building; build only what no ready piece covers.
6. **Report**: a table (name, stars, licence, last push, what it does, verified/unverified, fit), the test numbers, a recommendation with the runner-up, and what is still unknown. Put it in `docs/research/<topic>.md` and write the baton.
