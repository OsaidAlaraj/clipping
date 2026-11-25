-- Brand-supplied assets a campaign wants on every clip (2026-11-26): the brand's logo or overlay video (often shot on a green
-- screen), an end card, or a line of mandatory text. The file lives in storage under brand-assets/<campaign>/; the detected key
-- colour, the chroma settings and the placement are stored here and are applied inside the render's one encode.
create table if not exists brand_assets (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  created_by uuid default app.operator_id(),
  owner_operator_id uuid not null default app.operator_id() references operators(id),
  campaign_id uuid not null references campaigns(id) on delete cascade,
  kind text not null check (kind in ('logo', 'overlay_video', 'end_card', 'text')),
  label text,
  file_key text,                       -- storage key; null for a text asset
  filename text,
  media_kind text check (media_kind in ('image', 'video')),
  bytes bigint,
  width int, height int, duration_s numeric,
  has_audio boolean not null default false,       -- a video with its own sound (dropped unless keep_audio)
  has_alpha boolean not null default false,       -- the file already carries transparency: it is never keyed
  key_color text check (key_color is null or key_color ~ '^#[0-9A-Fa-f]{6}$'),   -- detected solid background, null when none
  chroma_on boolean not null default false,       -- key out key_color
  similarity numeric not null default 0.18 check (similarity between 0.01 and 0.6),
  blend numeric not null default 0.08 check (blend between 0 and 0.5),
  despill boolean not null default true,
  corner text not null default 'top_right' check (corner in ('top_left', 'top_center', 'top_right', 'middle_left', 'center', 'middle_right', 'bottom_left', 'bottom_center', 'bottom_right')),
  size_pct int not null default 22 check (size_pct between 5 and 100),   -- share of the clip's width
  margin_pct int not null default 4 check (margin_pct between 0 and 20),
  mode text not null default 'whole' check (mode in ('whole', 'intro', 'end_card', 'first_n', 'last_n', 'every_n')),
  seconds numeric check (seconds is null or seconds > 0),                -- N of first_n / last_n / every_n, length of intro / end card
  loop_mode text not null default 'loop' check (loop_mode in ('loop', 'hold', 'once')),
  keep_audio boolean not null default false,
  body_text text,                      -- the words of a text asset
  required boolean not null default true,
  sort_order int not null default 0
);
create index if not exists brand_assets_campaign on brand_assets (campaign_id, sort_order);

create trigger touch before update on brand_assets for each row execute function app.touch_updated_at();
create trigger audit after insert or update or delete on brand_assets for each row execute function app.audit_row();

alter table brand_assets enable row level security;
alter table brand_assets force row level security;
grant select, insert, update, delete on brand_assets to app_user, app_worker;
create policy p_select on brand_assets for select to app_user using (
  app.role() = 'admin' or owner_operator_id = app.operator_id());
create policy p_insert on brand_assets for insert to app_user with check (
  app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_update on brand_assets for update to app_user
  using (app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()))
  with check (app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_delete on brand_assets for delete to app_user using (
  app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_worker on brand_assets for all to app_worker using (true) with check (true);
