# Spec: the five-step spine and the controls model (Product owner, 2026-11-29)

Status: draft for the owner's approval. Gate: nothing is built until the owner approves. No Analyst baton existed when this was written, so numbers marked **(A)** are my assumptions, to be replaced by the Analyst's measurements.

## 1. User problem
The owner wants to click a campaign and get finished, postable clips with no steps in between. Today: no import after confirm (the brief is pasted by hand), no footage fetch, production is slow (P1: 39 min for 7 clips; OpusClip made 31 in under 10), posting has no real connection (P22), and every automatic decision is invisible (P11, P19). The Home screen leaves the owner lost (P21).

## 2. Decision
Build the **spine** as one continuous flow, and the **controls model** as the way the owner steers it. Priority order: engine speed and quality first (P1, P23), then controls, then import and fetch, then publishing. Choosing clips (step 4, the swipe feed) stays as it is, left for later by the owner.

Spine (the owner's five steps):
1. **Import** the campaign after one confirm (clipper sends the page, extractor reads it, review screen, confirm).
2. **Fetch footage** from the brief's allowed links (allowed list only; Instagram links stay manual).
3. **Produce** the clips in the background, with honest progress ("3 of 7 ready", P3).
4. **Choose**: unchanged (swipe feed).
5. **Publish** on the platforms connected to that campaign after the swipe-right confirm with 10 s undo. Never without that confirm (principle 11).

Controls model: one **Auto** master switch (the system chooses everything; manual controls greyed). Below it, one row per automatic decision: music/audio, hook, zoom, tightening, captions, layout, camera, clip length, number of clips, minimum score, caps, brand assets, and every filter that hides clips. Each row is **Auto / On / Off** (or a value) and shows the *effective value and why* ("Music: off, clip is speech-heavy"). Levels, narrowest wins: clip, campaign, account Look, project default; each row says which level set it. Filtered clips are listed with a one-line reason and can be brought back.

## 3. Scope
**In:** one entry "New project / New campaign" in one flow, no redirect (P20); the Recipe screen with Auto and per-decision rows (structure from `refs/ui/opus/notes.md`: every decision a visible toggle, one primary button, cost shown before Create); footage fetch for allowed links; parallel production and whole-run progress; Buffer publish path behind the confirm; Home redesign after the owner answers the question in the report; moving the hand-edited `content_profiles` values into a migration or a control (P19 note).
**Out:** the swipe feed's look and flow; the Discord inbox; learning from swipes (P25: too few rejects); automatic posting without confirm; TikTok and YouTube publishing (later, after Buffer); Explore's "best 5" redesign and the score-with-reasons modal (separate specs).

## 4. Success metrics (measured on the Max Amini 33-minute video unless stated)
| Metric | Today | Target | Source |
|---|---|---|---|
| Time to first clip ready | about 30 min (A) | **at most 8 min** | OpusClip total under 10 min |
| Time to full batch | 39 min for 7 | **at most 15 min for 15 or more clips** | P1; lab baton (about 18 clips per 30 min) |
| Clips per minute of processing | 0.18 | **1.0 or more** (Opus: about 3) | 7 clips in 39 min |
| Share the owner accepts of the top 10 shown | unknown (swipe labels 28 accept, 3 reject, 19 rescue are too mixed to use) | **5 of 10 or better**, and not fewer than Opus in the blind pairs (A) | blind comparison, P24 |
| Cost per clip | about 0.02 USD (A: Deepgram 0.0052 x 33 min = 0.17 USD plus gpt-5-mini, over 7 to 15 clips) | **at most 0.05 USD** | lab: about 0.05 USD per run for the moment stage |
| Taps from "found a campaign" to "production started" | 4 to 6 | **3 or fewer** (clipper: 1 click on the page plus 1 confirm) | `docs/ia-map.md` C3 |
| Automatic decisions the owner cannot see or change | at least 8 | **0** | P11 list |

## 5. Acceptance criteria (a Tester checks each by eye)
1. From a campaign page in the owner's signed-in browser, one click on the clipper opens the review screen with the brief read; one confirm creates the campaign. No page change except the review screen. The same flow works from the phone share target.
2. After confirm, the footage appears in the project without pasting a link (allowed links only). A link that is not allowed shows a plain sentence and the one thing to do.
3. The project shows "n of m clips ready" and never a time estimate that is wrong by more than 2x.
4. The 33-minute test video yields its first clip in 8 minutes or less and 15 or more clips in 15 minutes or less (stopwatch, timings per stage shown).
5. The Recipe screen shows the Auto switch. With Auto on, every row is greyed and shows its effective value and reason. With Auto off, each row can be set to Auto, On, Off.
6. Every row says where its value comes from (clip, campaign, account, default). Changing a campaign row changes the next clip only; the screen says so.
7. The "Filtered" list shows one reason sentence per clip and a Bring back action that works.
8. Swiping right shows the confirm bar with the 10 s undo; after confirm the clip appears in the Buffer queue for each platform connected to that campaign and for none other. Nothing posts before the confirm.
9. Every string in 1 to 8 exists in English and Arabic, and the screens work at phone width (375 px).
10. The swipe feed looks and feels as before (side-by-side screenshot, unchanged).

## 6. Order of work
Each item is one Builder branch, targeted tests only, then Release.
1. **Engine speed (P1, P3, P4).** Several worker threads per stage; whole-run progress. Gate: criterion 4 on the real video.
2. **Engine defaults** from the lab baton (about 18 clips per 30 min, `PER_MINUTE` 2.0, `RATE_TOP` 30) after the owner OKs them; turn the live `content_profiles` edits into a migration.
3. **Controls model, backend:** one settings resolver with levels and "why" strings (P11), Auto master. Then the Recipe screen from the UX designer's wireframes.
4. **One-flow New project (P20)**, then the browser clipper.
5. **Fetch footage** from allowed links.
6. **Publish through Buffer** once the owner's account exists (P22: his step; does not block 1 to 5).
7. **Home** after the owner's answer.
In parallel, not blocking: the blind OpusClip comparison on one new campaign (needed for the buy-versus-build decision below).

## 7. Buy versus build: OpusClip as an optional generator (the owner decides)
Option A: our engine is the only generator. Option B: OpusClip is an optional generator per campaign, our pipeline still doing compliance, Look, confirm and posting on its clips. Option C: B for every campaign.
Not decided here because the data is missing. To decide I need:
1. **Blind comparison result** on one new campaign: the owner picks the better of 5 pairs; our win share. Clips of both at 1080p (P2: ours are 540x960 today, so today's comparison is unfair).
2. **OpusClip price and access**: price per source minute on the plan the owner would use (their cost for the 33-minute video was 33 credits), whether an API or export route exists that allows automation, and whether their terms allow it for campaign work. Not verified; do not assume.
3. **Our cost and speed after step 1 of the order**, from the metrics table.
Proposed rule: buy only if Opus wins the blind pairs by 3 of 5 or more **and** our speed target is still missed after the engine work; otherwise build, because campaign rules and compliance sit on our side either way. If B is chosen it is one more row in the controls model ("Generator: Ours / OpusClip / Auto"), not a new screen.

## 8. Risks
Parallel workers may exceed the LLM quota (Azure for Students) or the machine's CPU; measure before raising the count. Platform terms limit fetch (allowed list only). New accounts need 3 to 5 days of warm-up before the first post.
