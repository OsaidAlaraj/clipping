# Hook patterns: what a narrated headline looks like (2026-11-30)

Goal (P13, P49): an on-screen line in an editor's third-person voice about the tension or surprise of the story, not a quote of the speaker. Every example below has a tag: **[verified]** = read by me or the owner from the real source, with where; **[unverified]** = a claim from a page I could not check against real output.

## The 24 examples studied

| # | Line | Source | Tag |
|---|---|---|---|
| 1 | THIS PROPOSAL CAME WITH UNEXPECTED CONDITIONS | OpusClip headline on Max Amini clip, read in Chrome 2026-11-29 (docs/problems.md, "Round 1") | [verified] |
| 2 | A MOUNTAIN MEAL BECAME A MARRIAGE | same | [verified] |
| 3 | IS HE HER DATE, DAD, OR FUTURE HUSBAND? | same | [verified] |
| 4 | HER JEALOUSY EXPOSES THE JUST-FRIENDS ACT | same | [verified] |
| 5 | A Surprise Proposal Takes an Unexpected Turn on Stage (clip title) | same | [verified] |
| 6 | Backflip seven weeks after major spine surgery | our own Joey hook the owner called good (P49) | [verified] |
| 7 | What if you learned backflips on a Jet Ski? | our Joey hook the owner called ok (P49) | [verified] |
| 8 to 24 | the highest outlier real Shorts titles per channel, below | `.data/market/shorts_all.jsonl` (1,200 real Shorts titles, views / channel median, collected 2026-11-25) | [verified] |

Market lines used (outlier score in brackets): "CHOOSING THE RIGHT LIFE PARTNER" [24.5], "People Who Do Prenuptial Contracts Stay Together Longer" [14.4], "THREE PREDICTIONS THAT WILL SHAKE THE WORLD" [8.9], "THE GOVERNMENT DOESN'T WANT YOU TO KNOW THIS" [6.2], "$5 BILLION NVIDIA SPY OPERATION" [1.2], "HOW SPIES ARE TRAINED TO HONEYTRAP" [0.5], "ORANGE JUICE HAS MORE SUGAR THAN YOU THINK!" [0.9], "He tried warning us in 2008" [4.3], "He did NOT expect this answer..." [4.3], "What It Actually Costs to Live Like the 1%" [3.9], "Kai Cenat Explains Why He Never Signs With Blue Markers" [22.9], "Bro has generational beef" [12.4], "Where Does Darth Maul get his shoes" [9.4], Arabic: "قصة طالب بلع لسانه!" [11.8], "أصعب موقف عشته كمسعف" [5.7], "محاولة احتيال لبيع قطعة ذهب مغشوشة!" [3.4], "الغوص أسهل من البلايستيشن" [2.5].

Caveat: market lines are video titles, not on-screen overlays, and views depend on the channel; they show wording that works, not the overlay itself. The pattern rules below are my reading of these lines (a judgment, not a measurement).

Public guidance read (not output of the tool): OpusClip's help page says its "Auto headline" is a one-line text overlay at the start of a clip, applied to the top clips [verified from the search result text, page not opened]. OpusClip's blog templates ("This AI tool just edited an entire week of TikToks in 3 minutes", "Stop scrolling if you're trying to [outcome]") and the claim "34,635 clips" are marketing copy [unverified]; I did not copy from them.

## The pattern rules (what the examples share)

1. **Narrator voice, third person.** Someone else tells the story: "This proposal came with unexpected conditions", never "I proposed with conditions". Lines 1 to 5. A quote of the speaker is the exception, and only when the quote alone is a surprise.
2. **Name the tension in one move.** Five working shapes:
   - *Turn*: X became Y / X takes an unexpected turn ("A mountain meal became a marriage").
   - *Stakes*: the unlikely feat plus what it risks ("Backflip seven weeks after major spine surgery").
   - *Open question*: a question about a person in the story that the clip answers ("Is he her date, dad, or future husband?").
   - *Exposure*: a thing reveals another thing ("Her jealousy exposes the just-friends act").
   - *Plain claim with a name or number*: "Orange juice has more sugar than you think".
3. **A concrete subject a stranger can picture** (a person, an object, a number, a place). Not a topic label ("How do lawyers choose cases") and not a pronoun with no one behind it.
4. **Every fact comes from the clip.** Names, numbers and events must be in the transcript; the headline may say what the clip means, never add what it does not show. (The old angle arm invented claims and was dropped: P13.)
5. **5 to 9 words**, understood in one glance, no colon, dash, quote marks, emoji or hashtags (project rule, `hook_rules.py`).
6. **No empty teaser** ("Wait for the end", "You won't believe", "Bet you miss..."): a line must be worth reading even if the clip is never watched.
7. **Brand-safe and on the campaign's topic** when a campaign is given: nothing crude, no off-topic joke, no product claim.
8. **Language of the clip.** English plain; Arabic simple Jordanian/Levantine (house voice), and only facts that are certainly in the garbled transcript.

## What fails (measured on the owner's six Joey clips, P49)
Quote fragments ("A horsepower per pound", "Squeeze the pole come back up"), an off-topic crude joke ("Now I know why he has so many children"), a plain quote of the title idea ("I tried to backflip a Jet Ski"). The one line the owner liked has rule 2 (stakes) and rule 3.
