-- P3b: a job row is created long before the single worker reaches it, so (updated_at - created_at) was queue wait plus work.
-- started_at is set when a job starts running; old rows stay valid with null (the timing code falls back to the old figure).
alter table jobs add column if not exists started_at timestamptz;
