-- F2: the frame look (engine "frames") joins the route of the profiles whose best moments are seen, not said (2026-11-30).
-- Evidence: docs/research/engine-oss.md section 3 and docs/handoffs/2026-11-30-developer-framing.md. The engine only proposes moments whose
-- pictures clear the prompt set's min_score, and the "action" feature exists only when it ran. Weights stay summing to 1: the old weights are
-- scaled down to make room. Idempotent: route and weight are added only when missing.
update content_profiles
   set config = jsonb_set(config, '{route}', (config->'route') || '["frames"]'::jsonb)
 where name in ('entertainment', 'sports')
   and config ? 'route' and not (config->'route') ? 'frames';

update content_profiles
   set config = jsonb_set(config, '{weights}',
         (select jsonb_object_agg(k, round(v::numeric * 0.7, 4)) from jsonb_each_text(config->'weights') as t(k, v)) || '{"action": 0.30}'::jsonb)
 where name = 'entertainment' and config ? 'weights' and not (config->'weights') ? 'action';

update content_profiles
   set config = jsonb_set(config, '{weights}',
         (select jsonb_object_agg(k, round(v::numeric * 0.8, 4)) from jsonb_each_text(config->'weights') as t(k, v)) || '{"action": 0.20}'::jsonb)
 where name = 'sports' and config ? 'weights' and not (config->'weights') ? 'action';
