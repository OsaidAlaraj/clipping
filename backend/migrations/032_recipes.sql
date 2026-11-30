-- Recipes (P11, P19; docs/specs/recipe-api.md). One row per level that can hold the owner's choices for the automatic decisions:
--   account  = the account's default Recipe        (ref_id = accounts.id)
--   project  = one video's Recipe                  (ref_id = source_assets.id)
--   clip     = one clip's override                 (ref_id = clips.id)
--   preset   = a named bundle to copy from         (name; owner null = built in: Podcast, Stream, Gaming; "Mine" is the owner's own)
-- `auto` is the master switch of the level: the system chooses everything and the level's own rows are kept but ignored.
-- `settings` is {key: {"mode": "on"|"off"|"value", "value": ...}}; a key that is missing means Auto.
-- The campaign's rules are not stored here: they come from the approved brief and always win (they are locks).

create table if not exists recipes (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  owner_operator_id uuid references operators(id) default app.operator_id(),
  level text not null check (level in ('account', 'project', 'clip', 'preset')),
  ref_id uuid,
  name text,
  auto boolean not null default true,
  settings jsonb not null default '{}',
  check ((level = 'preset' and name is not null and ref_id is null) or (level <> 'preset' and ref_id is not null and owner_operator_id is not null))
);
create unique index if not exists recipes_level_ref on recipes (level, ref_id) where level <> 'preset';
create unique index if not exists recipes_preset_name on recipes (coalesce(owner_operator_id, '00000000-0000-0000-0000-000000000000'::uuid), lower(name)) where level = 'preset';
create trigger touch before update on recipes for each row execute function app.touch_updated_at();

alter table recipes enable row level security;
alter table recipes force row level security;
grant select, insert, update, delete on recipes to app_user, app_worker;
create policy p_select on recipes for select to app_user using (
  app.role() = 'admin' or owner_operator_id = app.operator_id() or (level = 'preset' and owner_operator_id is null));
create policy p_insert on recipes for insert to app_user with check (
  app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_update on recipes for update to app_user
  using (app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()))
  with check (app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_delete on recipes for delete to app_user using (
  app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_worker on recipes for all to app_worker using (true) with check (true);

-- Built-in presets. Only the choices that differ from Auto are listed.
insert into recipes (level, name, owner_operator_id, auto, settings) values
 ('preset', 'Podcast', null, false, '{"length": {"mode": "value", "value": {"min_s": 20, "max_s": 60}}, "caption_style": {"mode": "value", "value": "speaker_label"}}'),
 ('preset', 'Stream', null, false, '{"length": {"mode": "value", "value": {"min_s": 15, "max_s": 45}}, "caption_style": {"mode": "value", "value": "bold_pop"}, "tighten": {"mode": "off"}}'),
 ('preset', 'Gaming', null, false, '{"length": {"mode": "value", "value": {"min_s": 12, "max_s": 30}}, "layout": {"mode": "value", "value": "gaming"}, "zoom": {"mode": "off"}, "caption_style": {"mode": "value", "value": "bold_pop"}}')
on conflict do nothing;

-- P19 note: these content_profiles values were edited by hand in the live database on 2026-11-29 while this file's seed
-- (012_moments.sql) kept the old ones, so a rebuilt database went back to them. Move them here. Each update only fires on the old
-- value, so the live database (already edited) and any value the owner changed later are left alone.
update content_profiles set config = config || '{"clips": 15, "min_clips": 5, "max_clips": 30, "length_min_s": 20}'::jsonb
  where name = 'podcast' and config->>'clips' = '6' and config->>'max_clips' = '12';
update content_profiles set config = config || '{"clips": 10, "min_clips": 4, "max_clips": 20, "length_min_s": 15}'::jsonb
  where name in ('stream', 'lifestyle') and config->>'clips' = '5' and config->>'max_clips' = '10';
update content_profiles set config = config || '{"clips": 10, "min_clips": 4, "max_clips": 20, "length_min_s": 12}'::jsonb
  where name = 'sports' and config->>'clips' = '5' and config->>'max_clips' = '10';
update content_profiles set config = config || '{"clips": 10, "min_clips": 4, "max_clips": 16, "length_min_s": 15}'::jsonb
  where name = 'film_tv' and config->>'clips' = '5' and config->>'max_clips' = '8';
update content_profiles set config = config || '{"clips": 8, "min_clips": 3, "max_clips": 16, "length_min_s": 12}'::jsonb
  where name in ('music', 'promo') and config->>'clips' = '4' and config->>'max_clips' = '8';
