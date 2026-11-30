"""Mechanical checks on a hook line, same for every variant, English and Arabic. No taste involved.
 - rules_ok: hook_rules accepts it (3 to 9 words, punctuation, no AI words), in the clip's language
 - quote: longest run of consecutive words copied from the transcript, as a share of the hook: quote when run >= 3 and share >= 0.75 (hooks-3 rule)
 - copy4: the run is 4 or more words (the editor-voice rule says never more than three)
 - first_person: contains I / we / my / our (en) = the speaker's voice, not a narrator
 - risky_word: a word from the small crude list (en)
 - ungrounded: digits, or capitalised words in the middle of the line (en), that are not in the transcript (a name or number the clip never said)"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "hooks-3"))
sys.path.insert(0, str(HERE.parents[2] / "backend"))
from clipping import hook_rules  # noqa: E402
import checks as c3  # noqa: E402

FIRST = {"i", "im", "ive", "id", "ill", "we", "weve", "our", "my", "me", "us"}
STOP = {"The", "A", "An", "He", "She", "They", "His", "Her", "Is", "Are", "Why", "How", "What", "When", "Who", "This", "That", "It", "Its", "In", "On", "At",
        "After", "Before", "From", "To", "For", "And", "But"}


def check(hook: str, transcript: str, lang: str) -> dict:
    words, source = c3.norm_words(hook), c3.norm_words(transcript)
    cleaned, bad = hook_rules.check(hook, language=lang)
    run = c3.longest_run(words, source)
    src = set(source)
    nums = set(re.findall(r"\d+", hook)) - set(re.findall(r"\d+", transcript))
    caps = set()
    if lang == "en":
        toks = re.findall(r"[A-Za-z']+", hook)
        caps = {t for t in toks[1:] if t[:1].isupper() and t not in STOP and t.lower().replace("'", "") not in src}
    return {"words": len(words), "rules_ok": not bad and bool(cleaned), "run": run, "quote": bool(words) and run >= 3 and run / len(words) >= 0.75,
            "copy4": run >= 4, "first_person": lang == "en" and bool(set(words) & FIRST),
            "risky_word": sorted(set(words) & c3.CRUDE) if lang == "en" else [], "ungrounded": sorted(nums | caps)}
