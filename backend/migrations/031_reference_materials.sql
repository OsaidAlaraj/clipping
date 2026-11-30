-- Reference materials of a campaign (2026-11-30): a logo that comes in variants (black and white versions of one logo) is ONE brand
-- asset with its variants listed; example clips are style references (never footage, never reposted).
alter table brand_assets add column if not exists variants jsonb not null default '[]';   -- [{file_key, filename, tone: dark|light|unknown, primary}]
alter table brand_assets add column if not exists origin text;                             -- null = uploaded by the owner, 'reference_zip' = found by the system

create table if not exists style_references (
  id uuid primary key default gen_random_uuid(),
  created_at timestamptz not null default now(),
  owner_operator_id uuid not null default app.operator_id() references operators(id),
  campaign_id uuid not null references campaigns(id) on delete cascade,
  url text not null,
  title text,
  kind text not null default 'example_clip',
  status text not null default 'link_only' check (status in ('link_only', 'downloaded')),
  file_key text,
  unique (campaign_id, url)
);
alter table style_references enable row level security;
alter table style_references force row level security;
grant select, insert, update, delete on style_references to app_user, app_worker;
create policy p_select on style_references for select to app_user using (app.role() = 'admin' or owner_operator_id = app.operator_id());
create policy p_write on style_references for all to app_user
  using (app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()))
  with check (app.role() in ('admin', 'operator') and (app.role() = 'admin' or owner_operator_id = app.operator_id()));
create policy p_worker on style_references for all to app_worker using (true) with check (true);
