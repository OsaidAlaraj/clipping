"""Objective checks on a hook line, no taste involved. Used for every variant the same way.
 - length: words (hook_rules wants 3 to 9) and whether hook_rules accepts it
 - quote: the longest run of consecutive words copied from the transcript, as a share of the hook (a hook that is mostly a verbatim run is a quote, not an editor's headline)
 - crude: contains a word from a small crude / innuendo list (a brand cannot post it)
 - topic words: shares a content word with the campaign topic list
The model judge (run.py, `judge`) adds on_topic / crude / clear flags; those are an LLM's reading, labelled as such."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend"))
from clipping import hook_rules  # noqa: E402

CRUDE = {"boner", "sex", "sexy", "balls", "nuts", "dick", "penis", "naked", "nude", "horny", "fuck", "fucking", "shit", "ass", "piss", "pissed",
         "drunk", "high", "stoned", "weed", "cocaine", "kids", "children", "wife", "girlfriend", "gay", "retard", "retarded", "stupid", "idiot", "dumb",
         "bitch", "whore", "slut", "damn", "hell", "crap", "suck", "sucks", "cum", "porn", "tits"}
TOPIC = {"jet", "ski", "backflip", "flip", "stunt", "tommy", "joey", "wave", "water", "rider", "ride", "surgery", "spine", "boat", "engine",
         "horsepower", "record", "crash", "jump", "trick", "speed", "race", "bike", "street", "streetbike"}


def norm_words(text: str) -> list[str]:
    return re.sub(r"[^\w\s']", " ", text.lower()).replace("'", "").split()


def longest_run(hook: list[str], source: list[str]) -> int:
    best = 0
    for i in range(len(source)):
        for j in range(len(hook)):
            k = 0
            while i + k < len(source) and j + k < len(hook) and source[i + k] == hook[j + k]:
                k += 1
            best = max(best, k)
    return best


def check(hook: str, transcript: str) -> dict:
    words, source = norm_words(hook), norm_words(transcript)
    cleaned, bad = hook_rules.check(hook, language="en")
    run = longest_run(words, source)
    return {"words": len(words), "rules_ok": not bad and bool(cleaned), "run": run, "quote_share": round(run / len(words), 2) if words else 0.0,
            "quote": bool(words) and run >= 3 and run / len(words) >= 0.75, "crude_word": sorted(set(words) & CRUDE),
            "topic_words": sorted(set(words) & TOPIC)}
