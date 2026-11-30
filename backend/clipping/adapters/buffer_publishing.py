"""Posting through Buffer's GraphQL API (https://api.buffer.com), used instead of the platforms' own APIs when
CLIPPING_POSTING_ROUTE=buffer. Same contract as `PlatformPublishing`: publish_video and check_status return
{state, platform_post_id, url, reason}.

It only ever runs after the owner's swipe-right confirm (the worker job is created by `confirm_post`). What it does:
1. finds the Buffer channel for the target account (service + handle),
2. puts the clip at a public https address for a short time (`media_host`),
3. calls createPost once, due about a minute from now, and returns `processing` with Buffer's post id,
4. `check_status` later turns that into `published` (with the post link), `failed` or keeps `processing`.

Rules that keep it from double-posting (same as the official-API adapter): one attempt, no retry. Before createPost is sent,
every failure is a safe `failed`. After it is sent, an unreadable or missing answer is `needs_check`, never a guess; only a
clear refusal from Buffer (a MutationError in the answer) is `failed`.

Written from Buffer's public docs (developers.buffer.com, read 2026-11-29) and tested against a fake Buffer server only; the
live shapes are unverified until the owner's first dry run. Never logs or returns the access token."""
from __future__ import annotations

import datetime as dt
import re
from decimal import Decimal

import httpx

from .. import config
from .base import Adapter, http_client, register
from .media_host import Hosted, MediaHostError, expose, release
from .oauth import PLATFORM_LABEL, PLATFORMS

API = "https://api.buffer.com"
SERVICE = {"youtube_shorts": "youtube", "instagram_reels": "instagram", "tiktok": "tiktok"}
CAPTION_MAX = {"youtube_shorts": 5000, "instagram_reels": 2200, "tiktok": 2200}
ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{3,128}$")
QUEUE_LIMIT = 10
STATES = {"sent": "published", "scheduled": "processing", "sending": "processing", "draft": "processing", "needs_approval": "processing"}
_HOSTED: dict[str, Hosted] = {}     # Buffer post id -> its public address, so it can be closed once the post is out

ORGS = "query { account { organizations { id } } }"
CHANNELS = """query Channels($input: ChannelsInput!) { channels(input: $input) {
  id name displayName service serviceId isLocked isDisconnected } }"""
CREATE = """mutation Create($input: CreatePostInput!) { createPost(input: $input) {
  ... on PostActionSuccess { post { id status dueAt } }
  ... on MutationError { message } } }"""
POST = """query One($input: PostInput!) { post(input: $input) { id status externalLink sentAt error { message } } }"""


def outcome(state: str, post_id: str | None = None, url: str | None = None, reason: str | None = None) -> dict:
    return {"state": state, "platform_post_id": post_id, "url": url, "reason": reason}


class BufferError(Exception):
    """Buffer could not be read; the message is a plain sentence for the owner."""


class _Stop(Exception):
    """An outcome that is already decided."""

    def __init__(self, result: dict):
        self.result = result


def _clean(text, limit: int = 200) -> str:
    return config.redact("".join(ch for ch in str(text) if ch.isprintable()))[:limit].strip()


def dry_run() -> bool:
    return config.env("CLIPPING_PUBLISH_DRY_RUN", "0") == "1"


@register
class BufferPublishing(Adapter):
    stage, provider = "publishing", "buffer"
    requires_env = ("BUFFER_ACCESS_TOKEN",)
    no_retry = ("publish_video",)

    def units(self, request: dict) -> Decimal:
        return Decimal(0)

    # ------------------------------------------------------------------ public interface
    def list_channels(self) -> list[dict]:
        """Every channel of the key's first organization, as Buffer reports them (read-only: a query, never a mutation).
        Raises BufferError with a plain sentence when Buffer cannot be read."""
        if not config.env("BUFFER_ACCESS_TOKEN"):
            raise BufferError("Buffer is not set up: BUFFER_ACCESS_TOKEN is missing in .env.")
        try:
            with self._client() as client:
                return self._all_channels(client)
        except _Stop as stop:
            raise BufferError(stop.result["reason"]) from None
        except httpx.HTTPError as exc:
            raise BufferError(f"Could not reach Buffer ({type(exc).__name__}).") from None

    def publish_video(self, connection_id, platform: str, file_path: str, caption: str, options: dict | None = None,
                      handle: str | None = None, buffer_channel_id: str | None = None) -> dict:
        started, hosted = False, None
        try:
            if platform not in PLATFORMS:
                raise _Stop(outcome("failed", reason="That platform is not supported for posting."))
            label = PLATFORM_LABEL[platform]
            if not isinstance(caption, str) or len(caption) > CAPTION_MAX[platform]:
                raise _Stop(outcome("failed", reason=f"The caption is too long for {label}."))
            if not config.env("BUFFER_ACCESS_TOKEN"):
                raise _Stop(outcome("failed", reason="Buffer is not set up: BUFFER_ACCESS_TOKEN is missing in .env."))
            with self._client() as client:
                channel = self._channel(client, platform, handle, buffer_channel_id)
                if dry_run():
                    raise _Stop(outcome("failed", reason=f"Dry run: found the Buffer channel '{channel['name']}' for {label}. "
                                                         "Nothing was sent to Buffer and nothing was published."))
                try:
                    hosted = expose(file_path)
                except MediaHostError as exc:
                    raise _Stop(outcome("failed", reason=str(exc))) from None
                payload = self._input(platform, channel["id"], caption, hosted.url, options or {})
                started = True
                data = self._gql(client, CREATE, {"input": payload}, after_send=True)
            result = (data.get("createPost") or {}) if isinstance(data, dict) else {}
            if "message" in result:        # Buffer said no: nothing was queued
                raise _Stop(outcome("failed", reason=self._refusal(result["message"])))
            post = result.get("post") if isinstance(result.get("post"), dict) else {}
            post_id = post.get("id")
            if not isinstance(post_id, str) or not ID_RE.match(post_id):
                raise _Stop(self._unsure("Buffer's answer had no post id"))
            _HOSTED[post_id] = hosted
            if (options or {}).get("draft"):
                return outcome("draft", post_id, None, f"Saved as a draft in Buffer for {label}. Nothing is published: send it to the campaign for "
                                                       "approval, then publish it from Buffer and paste the post link here.")
            return outcome("processing", post_id, None, None)
        except _Stop as stop:
            if stop.result["state"] == "failed":
                release(hosted)
            return stop.result
        except Exception as exc:
            if not started:
                release(hosted)
                return outcome("failed", reason=f"Could not reach Buffer ({type(exc).__name__}). Nothing was sent.")
            return self._unsure(f"unexpected {type(exc).__name__}")

    def check_status(self, connection_id, platform: str, platform_post_id: str) -> dict:
        if not isinstance(platform_post_id, str) or not ID_RE.match(platform_post_id):
            return outcome("needs_check", None, None, "The saved Buffer post id looks wrong. Check Buffer by hand.")
        try:
            with self._client() as client:
                data = self._gql(client, POST, {"input": {"id": platform_post_id}})
        except _Stop as stop:
            return outcome("processing", platform_post_id, None, None) if stop.result["state"] == "failed" else stop.result
        post = data.get("post") if isinstance(data, dict) else None
        if not isinstance(post, dict):
            return outcome("needs_check", platform_post_id, None, "Buffer has no record of this post. Check Buffer by hand.")
        status = post.get("status")
        if status == "error":
            release(_HOSTED.pop(platform_post_id, None))
            err = post.get("error") if isinstance(post.get("error"), dict) else {}
            why = _clean(err.get("message")) if err.get("message") else "Buffer could not publish it."
            return outcome("failed", platform_post_id, None, f"Buffer could not publish this post: {why}")
        state = STATES.get(status)
        if state is None:
            return outcome("needs_check", platform_post_id, None, "Buffer sent a status we do not know. Check Buffer by hand.")
        if state == "published":
            release(_HOSTED.pop(platform_post_id, None))
            link = post.get("externalLink")
            return outcome("published", platform_post_id, link if isinstance(link, str) else None, None)
        return outcome("processing", platform_post_id, None, None)

    # ------------------------------------------------------------------ pieces
    def _client(self):
        return http_client(float(self.cfg.get("timeout_s", 60)))

    def _refusal(self, message) -> str:
        text = _clean(message)
        low = text.lower()
        if "limit" in low or "queue" in low:
            return (f"Buffer's free plan holds {QUEUE_LIMIT} queued posts per channel and this channel is full. "
                    "Wait for one to publish or remove one in Buffer. " + text)[:300]
        return f"Buffer refused the post: {text or 'no reason given'}"[:300]

    def _unsure(self, reason: str) -> dict:
        return outcome("needs_check", None, None,
                       f"We could not confirm whether this reached Buffer ({reason}). Check Buffer before trying again.")

    def _gql(self, client, query: str, variables: dict | None = None, after_send: bool = False):
        """One GraphQL call. Raises _Stop: `failed` before anything was sent, `needs_check` after."""
        def stop(reason: str):
            raise _Stop(self._unsure(reason) if after_send else outcome("failed", reason=reason))

        try:
            response = client.post(self.cfg.get("api_url", API), json={"query": query, "variables": variables or {}},
                                   headers={"Authorization": f"Bearer {config.env('BUFFER_ACCESS_TOKEN', '')}",
                                            "Content-Type": "application/json"})
        except httpx.HTTPError as exc:
            stop(f"no answer from Buffer, {type(exc).__name__}")
        if response.status_code == 429:
            wait = response.headers.get("Retry-After", "")
            raise _Stop(outcome("failed", reason="Buffer's request limit is reached" + (f"; try again in {int(wait) // 60 + 1} minutes." if wait.isdigit() else "; try again later.")))
        if response.status_code in (401, 403):
            raise _Stop(outcome("failed", reason="Buffer rejected the access token. Create a new key in Buffer and put it in .env as BUFFER_ACCESS_TOKEN."))
        if response.status_code >= 400:
            stop(f"Buffer answered HTTP {response.status_code}")
        try:
            body = response.json()
        except ValueError:
            stop("Buffer's answer could not be read")
        errors = body.get("errors") if isinstance(body, dict) else None
        if errors:
            first = errors[0] if isinstance(errors[0], dict) else {}
            code = (first.get("extensions") or {}).get("code") if isinstance(first.get("extensions"), dict) else None
            if code == "RATE_LIMIT_EXCEEDED":
                raise _Stop(outcome("failed", reason="Buffer's request limit is reached; try again later."))
            if code in ("UNAUTHORIZED", "FORBIDDEN"):
                raise _Stop(outcome("failed", reason="Buffer rejected the access token. Create a new key in Buffer and put it in .env as BUFFER_ACCESS_TOKEN."))
            raise _Stop(outcome("failed", reason=f"Buffer reported an error: {_clean(first.get('message')) or 'unknown'}"))
        if not isinstance(body, dict) or not isinstance(body.get("data"), dict):
            stop("Buffer's answer could not be read")
        return body["data"]

    def _all_channels(self, client) -> list[dict]:
        orgs = ((self._gql(client, ORGS).get("account") or {}).get("organizations")) or []
        if not orgs or not isinstance(orgs[0], dict) or not orgs[0].get("id"):
            raise _Stop(outcome("failed", reason="Buffer has no organization for this key. Open Buffer once and finish its setup."))
        data = self._gql(client, CHANNELS, {"input": {"organizationId": orgs[0]["id"]}})
        return [c for c in (data.get("channels") or []) if isinstance(c, dict) and isinstance(c.get("id"), str)]

    def _channel(self, client, platform: str, handle: str | None, channel_id: str | None = None) -> dict:
        """The unlocked Buffer channel for this account: the linked one when the account has a link, else the one for this platform
        whose name matches the account handle (or the only one there is)."""
        label = PLATFORM_LABEL[platform]
        channels = [c for c in self._all_channels(client) if str(c.get("service", "")).lower() == SERVICE[platform]
                    and not c.get("isLocked") and not c.get("isDisconnected")]
        if channel_id:
            linked = [c for c in channels if c["id"] == channel_id]
            if linked:
                return linked[0]
            raise _Stop(outcome("failed", reason=f"The Buffer channel linked to this {label} account is gone, locked or disconnected. "
                                                 "Reconnect it in Buffer or run tools/link_buffer_accounts.py again."))
        if not channels:
            raise _Stop(outcome("failed", reason=f"No usable {label} channel in Buffer. Connect it in Buffer (Free allows 3 channels)."))
        want = (handle or "").strip().lstrip("@").lower()
        named = [c for c in channels if want and want in {str(c.get(k) or "").strip().lstrip("@").lower() for k in ("name", "displayName", "serviceId")}]
        if len(named) == 1 or (not named and len(channels) == 1):
            return (named or channels)[0]
        raise _Stop(outcome("failed", reason=f"Could not tell which Buffer {label} channel is @{want or 'this account'}. "
                                             "Rename the channel in Buffer to the account handle or keep one per platform."))

    def _input(self, platform: str, channel_id: str, caption: str, url: str, options: dict) -> dict:
        delay = int(self.cfg.get("due_delay_s", 60))
        mode = self.cfg.get("share_mode", "customScheduled")
        draft = bool(options.get("draft"))
        body = {"channelId": channel_id, "text": caption, "schedulingType": "automatic", "mode": "addToQueue" if draft else mode,
                "assets": [{"video": {"url": url}}]}
        if draft:       # a Buffer draft is never published until someone schedules it (CreatePostInput.saveToDraft)
            body["saveToDraft"] = True
        elif mode == "customScheduled":
            body["dueAt"] = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=delay)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        if platform == "instagram_reels":
            body["metadata"] = {"instagram": {"type": "reel", "shouldShareToFeed": True}}
        elif platform == "youtube_shorts":
            title = (caption.strip().splitlines() or [""])[0][:100] or "Clip"
            body["metadata"] = {"youtube": {"title": title, "categoryId": str(self.cfg.get("youtube_category_id", "22")),
                                            "privacy": options.get("privacy") if options.get("privacy") in ("public", "private", "unlisted") else "public",
                                            "type": "short"}}
        elif platform == "tiktok":
            body["metadata"] = {"tiktok": {"isAiGenerated": False}}
        return body
