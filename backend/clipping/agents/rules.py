"""Agent A: rules extraction (spec 12.2). It proposes a draft. It never approves, and it may not infer.

The LLM's output is not trusted. Every quote is checked word for word against the brief; anything
without a verbatim quote becomes `unclear`. Hard blocks are found by deterministic checks that the
LLM cannot remove."""
from __future__ import annotations

import re

from ..core import sha256_text

MODELS = {"cpm", "pool", "per_post", "retainer"}
PLATFORMS = {"tiktok", "instagram_reels", "youtube_shorts", "x", "facebook"}
MUSIC = {"campaign_audio_only", "licensed_only", "none", "unclear"}
PAYOUT_FIELDS = ["model", "rate_per_1k", "fee_pct", "min_views_to_qualify", "max_payout_per_clip", "budget_total", "budget_remaining"]

GAMBLING = r"casino|sportsbook|sports ?betting|\bbetting\b|gambl|\bpoker\b|roulette|wager|قمار|كازينو|مراهن"
FINANCE = r"crypto|bitcoin|ethereum|\bnft\b|\btoken sale\b|forex|\btrading\b(?!\s+cards?\b)|\binvest(?:ment|ing)?\b|\bbroker|\bloans?\b|تداول|عملات رقمية|استثمار"
NO_DISCLOSURE = (r"(?:do not|don't|never|no need to)[^.\n]{0,80}(?:#ad\b|disclos|sponsor|paid partnership|branded content)"
                 r"|without (?:any )?disclos|hide (?:that )?(?:it is|it's) (?:an ad|sponsored)")
PLATFORM_CONFLICT = (r"buy(?:ing)? views|view bots?|\bbots?\b to|engagement (?:pod|farm)|anti-?detect|fake engagement"
                     r"|remove (?:the )?(?:tiktok |platform )?watermark|same (?:video|clip) (?:on|across) (?:all|multiple) accounts")


# The shape validate() reads. The model used to get "the given schema" without one and answered in a shape of its own each run, so
# the payout figures came back empty or misfiled (P42). `min_payout` is NOT the cap: the cap is max_payout_per_clip.
RULES_SCHEMA = {
    "payout": {"model": "cpm|pool|per_post|retainer", "rate_per_1k": "USD per 1000 views", "fee_pct": "percent the marketplace keeps",
               "min_views_to_qualify": "views before payment starts", "max_payout_per_clip": "USD cap for one clip (the MAXIMUM payout, never the minimum)",
               "budget_total": "USD", "budget_remaining": "USD",
               "quotes": {"<each field above you fill>": "the sentence or line of the brief that states it, copied word for word"}},
    "platforms_allowed": ["tiktok|instagram_reels|youtube_shorts|x|facebook"], "platforms_quote": "word-for-word line",
    "languages_allowed": ["en|ar"], "languages_quote": "word-for-word line",
    "accounts": {"max_per_platform": "number", "second_account_allowed": "bool", "required_per_platform": "number or null", "quote": "line"},
    "disclosure": {"required_by_brief": "bool", "forbidden_by_brief": "bool", "quote": "line"},
    "content_rules": [{"text": "the rule", "category": "caption|content|logo|account|other", "requirement": "required|forbidden|allowed", "quote": "line"}],
    "music_policy": "campaign_audio_only|licensed_only|none|unclear", "music_quote": "line",
    "required_assets": [{"type": "logo|watermark|end_card|overlay|sponsor_tag", "quote": "line"}],
    "risk_flags": ["short text"], "deadline": "YYYY-MM-DD or null",
    "hard_blocks": [{"code": "short_code", "reason": "why", "quote": "line"}],
}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def is_verbatim(quote, brief_norm: str) -> bool:
    return isinstance(quote, str) and len(norm(quote)) >= 3 and norm(quote) in brief_norm


def _first_match(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.I)
    if not m:
        return None
    start = max(text.rfind("\n", 0, m.start()), text.rfind(". ", 0, m.start())) + 1
    end_candidates = [i for i in (text.find("\n", m.end()), text.find(". ", m.end())) if i != -1]
    end = min(end_candidates) + 1 if end_candidates else len(text)
    return norm(text[start:end])


# What the brand wants ON the clip, as typed rules (brand-supplied assets). Platform watermarks the brief wants REMOVED are a different
# thing: PLATFORM_CONFLICT above refuses them. Each pattern is tried only on sentences that ask for something (not on prohibitions).
REQUIRED_ASSETS = {
    "logo": (r"\b(?:include|add|use|put|place|show|display|feature|apply|attach|overlay|with)\b[^.\n]{0,40}\b(?:brand(?:'s)? |our |the |a )?logos?\b"
             r"|\blogos?\b[^.\n]{0,30}\b(?:is |are )?(?:required|mandatory|must be)\b"
             r"|(?:الشعار|اللوقو|لوقو|لوجو)[^.\n]{0,30}(?:مطلوب|إلزامي|لازم)"
             r"|(?:ضع|أضف|اضف|يجب|لازم)[^.\n]{0,30}(?:الشعار|اللوقو|لوقو|لوجو)"),
    "watermark": (r"\b(?:include|add|use|put|place|show|apply|with)\b[^.\n]{0,30}\b(?:brand |our |the |a )?watermarks?\b"
                  r"|\bwatermarks?\b[^.\n]{0,30}\b(?:is |are )?(?:required|mandatory|must be)\b"),
    "end_card": r"\bend(?:ing)? (?:card|screen|slate)\b|\boutro (?:card|clip|video|screen)\b|\bcall[- ]to[- ]action (?:at|on) the end\b",
    "overlay": (r"\b(?:brand|provided|supplied|sponsor|sponsored)\s+(?:video\s+)?overlay\b|\boverlay (?:video|clip|file)\b"
                r"|\bgreen[- ]?screen (?:logo|overlay|video|file|clip)\b|\bchroma[- ]?key\b"),
    "sponsor_tag": r"\bsponsor(?:ed)? (?:tag|mention|label|badge|credit|slate)\b|\bbrand (?:tag|mention|badge)\b|\bpowered by\b",
}
REQUIRED_ASSET_TYPES = tuple(REQUIRED_ASSETS)
_NEGATED = re.compile(r"\b(?:don't|do not|never|must not|mustn't|cannot|can't|no|without|not allowed|forbidden|prohibited|avoid|remove)\b|ممنوع|لا تضع|بدون", re.I)


def required_assets(brief_text: str) -> list[dict]:
    """The brand-supplied things the brief asks to be on every clip: [{type, quote}], one per type, quote word for word."""
    found = []
    for kind, pattern in REQUIRED_ASSETS.items():
        for sentence in _sentences(brief_text):
            if re.search(pattern, sentence, re.I) and not PROHIBITION.search(sentence) and not _NEGATED.search(sentence):
                found.append({"type": kind, "quote": sentence})
                break
    return found


PROHIBITION = re.compile(r"^\s*(?:you must not\b|no\b|do not\b|don't\b|never\b|avoid\b|not\b|without\b|zero\b)", re.I)


def _sentences(text: str) -> list[str]:
    return [norm(s) for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if norm(s)]


def _first_asking(pattern: str, text: str) -> str | None:
    """The first sentence that matches and is not itself a prohibition ("No bought views" forbids, it does not ask)."""
    for sentence in _sentences(text):
        if re.search(pattern, sentence, re.I) and not PROHIBITION.search(sentence):
            return sentence
    return None


def deterministic_hard_blocks(brief_text: str, rules: dict, licence_ref: str | None, max_accounts: int) -> list[dict]:
    """FR-04 and spec 12.4. These never depend on the LLM."""
    blocks: list[dict] = []
    quote = _first_match(GAMBLING, brief_text)
    if quote:
        blocks.append({"code": "gambling", "reason": "Gambling-linked campaign (hard rule 5).", "quote": quote})
    quote = _first_match(FINANCE, brief_text)
    if quote and not (licence_ref and licence_ref.strip()):
        blocks.append({"code": "finance_unlicensed",
                       "reason": "Finance or crypto campaign without a licensed-client reference and approved copy (hard rule 6).",
                       "quote": quote})
    quote = _first_match(NO_DISCLOSURE, brief_text)
    if quote or (rules.get("disclosure") or {}).get("forbidden_by_brief"):
        blocks.append({"code": "disclosure_forbidden", "reason": "The brief forbids disclosure (spec 12.3).",
                       "quote": quote or (rules.get("disclosure") or {}).get("quote")})
    quote = _first_asking(PLATFORM_CONFLICT, brief_text)
    if quote:
        blocks.append({"code": "conflicts_with_platform_rules", "reason": "The brief asks for something platform rules forbid.",
                       "quote": quote})
    required = (rules.get("accounts") or {}).get("required_per_platform")
    if isinstance(required, (int, float)) and required > max_accounts:
        blocks.append({"code": "too_many_accounts",
                       "reason": f"The brief requires {int(required)} accounts per platform; the setting allows {max_accounts}.",
                       "quote": (rules.get("accounts") or {}).get("quote")})
    return blocks


def _items(value) -> list:
    """A model answer field that should be a list: anything else is an empty list (never an exception)."""
    return value if isinstance(value, list) else []


def _in(value, allowed) -> bool:
    """Membership that cannot raise on a list or dict from the model (unhashable)."""
    return isinstance(value, str) and value in allowed


def validate(raw: dict, brief_text: str, ctx: dict) -> dict:
    """Turn raw LLM output into a rules JSON (spec 11.2) that only contains what the brief says."""
    brief_norm = norm(brief_text)
    unclear: list[str] = []
    raw = raw if isinstance(raw, dict) else {}

    raw_payout = raw.get("payout") if isinstance(raw.get("payout"), dict) else {}
    quotes = raw_payout.get("quotes") if isinstance(raw_payout.get("quotes"), dict) else {}
    payout: dict = {"currency": "USD", "quotes": {}}
    for field in PAYOUT_FIELDS:
        value = raw_payout.get(field)
        ok = value is not None and is_verbatim(quotes.get(field), brief_norm)
        if field == "model":
            ok = ok and _in(value, MODELS)
        else:
            ok = ok and isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
        payout[field] = value if ok else None
        if ok:
            payout["quotes"][field] = norm(quotes[field])
    if payout["model"] is None:
        unclear.append("payout.model")
    if payout["model"] in (None, "cpm") and payout["rate_per_1k"] is None:
        unclear.append("payout.rate_per_1k")

    platforms = [p for p in _items(raw.get("platforms_allowed")) if _in(p, PLATFORMS)]
    if not platforms or not is_verbatim(raw.get("platforms_quote"), brief_norm):
        platforms = []
        unclear.append("platforms_allowed")
    languages = [code for code in _items(raw.get("languages_allowed")) if _in(code, ("en", "ar"))]
    if not is_verbatim(raw.get("languages_quote"), brief_norm):
        languages = []   # not stated: not a required field, the owner picks per source

    raw_accounts = raw.get("accounts") if isinstance(raw.get("accounts"), dict) else {}
    accounts = {"max_per_platform": 1, "second_account_allowed": False, "required_per_platform": None, "quote": None}
    if is_verbatim(raw_accounts.get("quote"), brief_norm):
        accounts.update({k: raw_accounts.get(k) for k in ("max_per_platform", "second_account_allowed", "required_per_platform")},
                        quote=norm(raw_accounts["quote"]))

    raw_disc = raw.get("disclosure") if isinstance(raw.get("disclosure"), dict) else {}
    disclosure = {"required_by_brief": False, "forbidden_by_brief": False, "quote": None}
    if is_verbatim(raw_disc.get("quote"), brief_norm):
        disclosure = {"required_by_brief": bool(raw_disc.get("required_by_brief")),
                      "forbidden_by_brief": bool(raw_disc.get("forbidden_by_brief")), "quote": norm(raw_disc["quote"])}

    content_rules = []
    for rule in _items(raw.get("content_rules")):
        if not isinstance(rule, dict) or not rule.get("text"):
            continue
        quoted = is_verbatim(rule.get("quote"), brief_norm)
        requirement = rule.get("requirement") if _in(rule.get("requirement"), ("required", "forbidden", "allowed")) else "unclear"
        content_rules.append({"text": norm(str(rule["text"])), "category": str(rule.get("category") or "other"),
                              "requirement": requirement if quoted else "unclear",
                              "quote": norm(rule["quote"]) if quoted else None})

    music = raw.get("music_policy") if _in(raw.get("music_policy"), MUSIC) else "unclear"
    if music != "unclear" and not is_verbatim(raw.get("music_quote"), brief_norm):
        music = "unclear"
    if music == "unclear":
        unclear.append("music_policy")

    wanted = {a["type"]: a for a in required_assets(brief_text)}
    for proposed in _items(raw.get("required_assets")):    # the agent may add one, with a verbatim quote
        if isinstance(proposed, dict) and _in(proposed.get("type"), REQUIRED_ASSET_TYPES) and proposed["type"] not in wanted and is_verbatim(proposed.get("quote"), brief_norm):
            wanted[proposed["type"]] = {"type": proposed["type"], "quote": norm(proposed["quote"])}

    rules = {
        "campaign_ref": ctx.get("campaign_ref"), "marketplace": ctx.get("marketplace"), "version": ctx.get("version", 1),
        "read_at": ctx.get("read_at"), "snapshot_hash": sha256_text(brief_text),
        "payout": payout, "platforms_allowed": platforms, "languages_allowed": languages, "accounts": accounts,
        "disclosure": disclosure, "content_rules": content_rules, "music_policy": music,
        "music_quote": norm(raw["music_quote"]) if music != "unclear" else None,
        "required_assets": list(wanted.values()),
        "risk_flags": [str(f) for f in _items(raw.get("risk_flags"))][:20],
        "deadline": raw.get("deadline") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(raw.get("deadline") or "")) else None,
    }
    blocks = deterministic_hard_blocks(brief_text, rules, ctx.get("licence_ref"), int(ctx.get("max_accounts", 1)))
    seen = {b["code"] for b in blocks}
    for proposed in _items(raw.get("hard_blocks")):   # the agent may add a block, with a verbatim quote
        if not isinstance(proposed, dict):
            continue
        code = str(proposed.get("code") or "agent_flag")   # a model answer without a code used to raise KeyError and the app answered 500
        if code not in seen and is_verbatim(proposed.get("quote"), brief_norm):
            blocks.append({"code": code, "reason": str(proposed.get("reason") or "Flagged by Agent A."), "quote": norm(proposed["quote"])})
            seen.add(code)
    rules["hard_blocks"] = blocks
    status = "blocked" if blocks else "review" if unclear else "pass"
    return {"rules_json": rules, "unclear_fields": unclear, "hard_blocks": blocks, "compliance_status": status}


def run(conn, registry, brief_text: str, ctx: dict, owner_id=None) -> dict:
    """Extract and validate. If the LLM adapter is unavailable the result is an all-unclear draft for
    human entry (the declared fallback), still with deterministic hard blocks applied."""
    from ..core import AppError

    cost = 0
    try:
        raw, cost = registry.call(conn, "llm", "complete_json", {"task": "rules", "payload": {
            "brief_text": brief_text, "category_schema": ctx.get("category_schema"), "schema": RULES_SCHEMA,
            "campaign_ref": ctx.get("campaign_ref"), "marketplace": ctx.get("marketplace")}}, owner_id)
    except AppError:
        raw = {}
    result = validate(raw, brief_text, ctx)
    result["cost_usd"] = cost
    return result
