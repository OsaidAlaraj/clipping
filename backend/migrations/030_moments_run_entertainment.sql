-- P45: the last moment run of a source (profile and why it was chosen, the funnel of how many moments each stage removed),
-- and a profile for entertainment campaigns (stunts, comedy, reactions) so they do not fall back to the podcast default.
alter table source_assets add column if not exists moments_run jsonb;

insert into content_profiles (name, niches, config) values
 ('entertainment', '{entertainment,comedy,stunt,stunts,challenge,prank}', '{
   "label":"Entertainment, stunts and comedy","clips":10,"min_clips":2,"max_clips":20,"full_episode_min":30,"length_min_s":15,"length_max_s":45,
   "weights":{"hook":0.14,"standalone":0.14,"payoff":0.18,"emotion":0.16,"value":0.0,"energy":0.10,"peaks":0.10,"laughter":0.12,"length_fit":0.06},
   "moments":["the stunt or the big moment with its setup","a funny story with a payoff","a surprising reveal","a loud reaction"],
   "crop":"follow_speaker","audio":"natural","edit":"quiet_parts_kept","route":["own","topic","scout"],"needs_speech":false,"info_ok":false}')
on conflict (name) do nothing;
