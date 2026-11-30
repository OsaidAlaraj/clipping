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
