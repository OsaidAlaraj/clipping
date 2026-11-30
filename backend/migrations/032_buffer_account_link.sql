-- Each account knows its Buffer channel (2026-11-30): the service and the channel's id and name, so the system knows that
-- `clipmind.official` is the Instagram account. Set by tools/link_buffer_accounts.py (--apply); null = not linked.
alter table accounts add column if not exists buffer_service text check (buffer_service in ('instagram', 'youtube', 'tiktok'));
alter table accounts add column if not exists buffer_channel_id text;
alter table accounts add column if not exists buffer_channel_name text;
alter table accounts add column if not exists buffer_linked_at timestamptz;
create unique index if not exists accounts_buffer_channel_once on accounts (buffer_channel_id) where buffer_channel_id is not null;
