-- Scout engine joins the default route of the speech profiles (2026-11-28). Evidence: docs/bakeoff/shots/README.md
-- (blind judge 73 % over 28 pairs vs the old route; local-peak replay hits above the old route on 4 of 5 episodes).
-- Stream/gaming is left as it was (mixed result). Idempotent: only adds "scout" when it is missing.
update content_profiles
   set config = jsonb_set(config, '{route}', (config->'route') || '["scout"]'::jsonb)
 where name in ('podcast', 'lifestyle', 'general')
   and config ? 'route' and not (config->'route') ? 'scout';
