"""The hook chain ships the narrated-headline prompts (hooks-4 bake-off) and keeps the rules the owner set."""
from clipping import hook_prompts
from clipping.adapters import vendors


def test_the_chain_uses_the_narrated_headline_texts():
    assert vendors.LLM_SYSTEM["hook_brief"] is hook_prompts.BRIEF
    assert vendors.LLM_SYSTEM["hook_write"] is hook_prompts.WRITE
    assert vendors.LLM_SYSTEM["hook_edit"] is hook_prompts.EDIT


def test_the_writer_and_editor_keep_the_hook_rules():
    for text in (hook_prompts.WRITE, hook_prompts.EDIT):
        assert "third person" in text and "more than three consecutive words" in text   # an editor's headline, not a quote
        assert "not in the transcript" in text or "must be in the transcript" in text    # no invented facts
        assert "3 to 9 words" in text and "no quotation marks" in text                   # hook_rules limits
        assert "Jordanian/Levantine" in text                                             # language of the clip, Arabic house voice
        assert "language" in text


def test_the_brief_asks_for_the_story_and_the_brand_risks():
    for key in ('"story"', '"tension"', '"surprise"', '"risks"'):
        assert key in hook_prompts.BRIEF


def test_a_campaign_adds_its_brand_rules_on_top():
    assert "CAMPAIGN" in vendors.CAMPAIGN_HOOK_RULES and "never use mode 'quote'" in vendors.CAMPAIGN_HOOK_RULES
