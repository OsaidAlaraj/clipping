# What is wrong on the current screens (UX designer, 2026-11-29)

Seen in the running app on a phone-width window, read-only, signed in through the owner's Chrome (the built-in browser only reaches the sign-in page). Screenshots are in `docs/design/current/`. Nothing was clicked that changes data.

| # | Screen | What is wrong (plain words) | Picture |
|---|---|---|---|
| 1 | Home | The first screen says "14 clips are waiting" (good) but under it come five different blocks that all say "something needs you": story rings (Practice, AWWAL MARRA, $20,000 S..., BEN LAM...), "Needs you" (20 clips ready, 5 alerts, a campaign to approve), "Your videos", "Net pay per hour", "Campaigns". The same campaign appears as a ring, as a card and as a row. There is no list of *projects* (a video and its clips), so you cannot answer "what did I send, where is it". That is why the owner feels lost. | `home-top.jpg`, `home-lower.jpg` |
| 2 | Home | "20 clips ready to post" and "14 clips" in the hero are two different numbers for nearly the same thing (ready vs. waiting for review). No explanation. | `home-top.jpg` |
| 3 | Home | "Your videos" shows four step pills with the last one black ("Ready"), a full black bar and "Ready — 15 clips". The pills repeat the status three times (badge, pill, text). Nothing says "3 of 7 clips ready" while it is working (P3). | `home-lower.jpg` |
| 4 | Home | "Net pay per hour $0.00, Confidence: low" sits above the campaigns. A zero with "low confidence" is noise on a main screen; it should appear only when it has a number worth showing. | `home-lower.jpg` |
| 5 | Add (`/new`) | Two tabs "Add video / Add campaign". To make a *project* you must already have a campaign, so the creation of the campaign is a different tab (the owner: "weird"). The campaign chips mix real campaigns and the practice one with the same weight. Language is a drop-down in the middle of the form. No Recipe, no summary of what will happen, no cost or result preview. Create is below the fold. | `add-page.jpg` |
| 6 | Explore | Before any campaign the screen asks "Which niches do you want to clip?" with nine chips and a disabled "Save my niches" button (a form, not an answer). Then search, Filters, four sort chips, Cards/Table, "1 hidden..." and the list. That is seven controls before the first result. | `explore-top.jpg` |
| 7 | Explore | The cards show the rate ($2.00) as the biggest thing, but the owner's real question is "what pays best *for my time*". Net pay per hour (principle 1) is not on any card. Two cards have a "Brief B" tag with no meaning for the user. Lines like "pays from 2,000 counted views" and "no audience country rule: fits Arabic clips" are small grey text; the one that decides (does it fit me, how much per hour) is not there. | `explore-cards.jpg` |
| 8 | Videos (review) | This is the bar: full-bleed video, a single top row of chips (Rules OK, Mute, 1 of 14, Filtered 40, Shuffle, Stop here), a right rail of round actions, a hook line and a "Why this moment" sentence. It works. What is missing: there is no score, the reason is one free sentence, the earnings expectation is only "No view minimum on this campaign", and the chip row is wider than the screen (scrolls sideways, "Stop here" cut). | `review-videos.jpg` |
| 9 | All | No screen shows *what ran automatically and why* (music off, zoom, tightening). The only automatic-decision explanation lives in one sentence per clip. The settings page has global rows only (P11, P19). | (code and P11) |
| 10 | All | Every screen has its own words for the same state: "Ready", "Approve →", "Review", "Accepted", "waiting". One word per state is needed. | all |

## What is good and must stay
- The bottom bar (Home, Explore, big lime plus, Videos with a count, You). The plus is already the one entry for adding.
- The Videos screen as a whole; the lime single primary action; the dark ink + lime + warm grey identity (tokens in `web/app/globals.css`).
- Rules chip, Filtered sheet with rescue, swipe confirm bar with undo.
