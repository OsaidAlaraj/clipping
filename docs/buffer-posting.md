# Posting through Buffer (owner steps)

Swipe right is the only trigger: the 10 s Undo bar runs first, then the worker sends each platform's post to Buffer (due about a minute later). Nothing is posted by anything else. With `CLIPPING_USE_FAKES=1` nothing real happens.

## One-time setup
1. Buffer: your new free account on osaid@clipmind.app, connect Instagram `clipmind.official` (Creator). Name each channel like its account handle, or keep one channel per platform. YouTube and TikTok later, after their 3 to 5 day warm-up.
2. Buffer > https://publish.buffer.com/settings/api > create a key. Type it into `L:\Projects\Clipping\.env` as `BUFFER_ACCESS_TOKEN=...` (never paste it in chat).
3. In `.env` set: `CLIPPING_POSTING_ROUTE=buffer`, `CLIPPING_USE_FAKES=0`, `CLIPPING_PUBLISH_DRY_RUN=1`, `CLIPPING_FUNNEL_ORIGIN=https://osaids-laptop.taile058ba.ts.net`.
4. Video host (Buffer fetches the video from a public https link). One command, once, in a terminal on this laptop. It makes ONLY local port 8788 public; the app serves nothing there except one clip at a time under a random address that expires:
   ```
   & "C:\Program Files\Tailscale\tailscale.exe" funnel --bg 8788
   ```
   If it says Funnel is not allowed, Tailscale admin console > Access controls: enable Funnel for this device (the command prints the link). Turn it off any time: `tailscale funnel --https=443 off`.
   Alternative (no Funnel): Cloudflare R2. Set `CLIPPING_MEDIA_HOST=r2` and `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`, `R2_PUBLIC_BASE` (the bucket's public r2.dev or custom-domain address); add a bucket lifecycle rule "delete after 1 day".
5. Restart the app, swipe right on a clip. With the dry run on, each platform card says "Dry run: found the Buffer channel ... Nothing was sent". Check the channel names it found are right.
6. Remove `CLIPPING_PUBLISH_DRY_RUN` (or set 0), restart, swipe right: the post shows "processing", then "published" with the link.

## Limits and failures (all shown as plain sentences on the post card)
Free plan: 3 channels, 10 queued posts per channel, 600 API calls per day. A full queue, a wrong token, a missing channel or Buffer being unreachable each end that platform's post as failed or needs-check; the other platforms still go. A post that may have reached Buffer is never sent twice: it is marked "needs check".

## Linking accounts to Buffer channels (P1, 2026-11-30)
Each account stores its Buffer channel (service, channel id, channel name; migration 032). The worker sends to that channel; an account with no link falls back to matching the channel by name (or the only channel of that platform). `GET /api/reference` shows `accounts[].buffer` = `{linked, service, channel_id, channel_name, linked_at, sentence}`, and `GET /api/clips/{id}/post-options` shows it per platform.

`python tools/link_buffer_accounts.py` (read-only) lists Buffer's channels with the token from `.env` (never printed) and shows what it would change; `--apply` does it. Placeholder accounts (`sample_*`, `j`): a placeholder of the same platform as an unmatched channel is renamed to the channel's handle and linked (it keeps its clips, niche, language); other placeholders are deleted when nothing uses them and retired when clips or posts do. Running it again changes nothing.

## What the system checks by itself on a swipe (P1)
Only failed checks come back, each with one sentence (`checks` = cannot post, `alerts` = a rule problem, post goes ahead):
- cannot post (the swipe is refused, HTTP 400, code `checks_failed`, `checks` lists them): not your active account on that platform; the file is not the version you accepted (hash); the brief changed since you accepted (the approved version moved, or the system re-read a readable brief source and found a change). A platform the campaign does not allow is simply not offered.
- alerts with a choice, never a lock: outside the account's posting window (default: scheduled inside the window; choices `now` / `window`; `POST /api/clips/{id}/post-timing {"timing":"now"}` moves the waiting posts, never before the 10 s undo; the swipe also takes `timing`); daily cap reached; compliance says "review"; the caption cannot carry what the brief requires (no disclosure text for the language, longer than the platform allows).
- The old manual sheet (`POST /api/clips/{id}/post` with ticks) is kept as a fallback only; the new UI should use the swipe. `ticks` are optional in the body.

## Drafts that need pre-approval (P1)
If the brief says drafts must be approved before posting (`submission.drafts_preapproval`), the swipe creates a Buffer **draft** (`createPost` with `saveToDraft: true`, `mode: addToQueue`, no `dueAt`) and the response says so (`notice`, and `targets[].draft_only`). The target ends as `draft`, an alert "Saved as a draft in Buffer..." tells the owner to send it to the campaign, publish from Buffer once approved and paste the link. Nothing is published directly. A route that cannot save drafts (the official platform APIs) cancels such a post with a sentence instead of posting.

Verified by read-only introspection of Buffer's GraphQL schema with the owner's token (2026-11-30): `PostStatus` = draft, scheduled, sending, sent, error, needs_approval. `CreatePostInput` has `saveToDraft` (draft, posting limits not checked, never published until scheduled) and `needsApproval` (default false; "only valid when your posting policy on the target channel requires approval", i.e. Buffer's team approval workflow, not on the Free plan). `ShareMode` = addToQueue, shareNext, shareNow, customScheduled. `MutationError` is an interface (LimitReachedError, InvalidInputError, ...), so the existing `... on MutationError` fragment is valid. Not verified live: that a draft created with `mode: addToQueue` is accepted for a video asset on Instagram (no real post was created).

## Caption (P1)
The caption sent is the stored caption plus what the brief requires and it lacks: the disclosure first (only when the brief requires one), then missing required mentions, then missing required hashtags. Hashtags are never invented: vague words (little, around, start...) are never turned into tags. `post-options` returns the full caption per platform (`caption.text`, `added`, `editable`, `limit`); `PUT /api/clips/{id}/caption {"text": ...}` saves the owner's own text in place (the video and its accepted hash are untouched).
