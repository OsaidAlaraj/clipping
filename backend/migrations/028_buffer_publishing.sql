-- Posting through Buffer (CLIPPING_POSTING_ROUTE=buffer). Like the other publishing providers it stays inactive: the caller picks it
-- per call. No secret here: the access token is BUFFER_ACCESS_TOKEN in .env. due_delay_s: createPost is due this long after it is
-- sent (customScheduled); set share_mode to shareNow to publish at once. Free plan: 10 queued posts per channel, 3 channels.
insert into adapters (stage, provider, plan, config_json, fallback_provider, is_fake, active) values
  ('publishing', 'buffer', 'Buffer GraphQL API (Free plan: 3 channels, 10 queued posts per channel)',
   '{"timeout_s":60,"due_delay_s":60,"share_mode":"customScheduled","youtube_category_id":"22","queued_per_channel_limit":10,"channels_limit":3}',
   'fake', false, false)
on conflict do nothing;
