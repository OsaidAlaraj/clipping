"""Links each account to its Buffer channel (service + channel id + name), so the system knows which account is which channel.

`plan()` is pure: given Buffer's channels and the accounts, it says what to link, what to create, which placeholder accounts to adopt
or remove, and what it leaves alone. `apply()` carries the plan out. tools/link_buffer_accounts.py prints the plan and applies it
only with --apply. Matching is by platform and handle, never by guess: a channel that matches no account is only created as one when
no placeholder of that platform can take it over."""
from __future__ import annotations

from .adapters.buffer_publishing import SERVICE as PLATFORM_SERVICE
from .core import audit

SERVICE_PLATFORM = {service: platform for platform, service in PLATFORM_SERVICE.items()}
PLACEHOLDER_HANDLES = {"j"}


def is_placeholder(account: dict) -> bool:
    """The sample accounts the system started with (@sample_owner_ig, @sample_owner_yt, @j)."""
    handle = str(account["handle"]).lstrip("@").lower()
    return handle.startswith("sample_") or handle in PLACEHOLDER_HANDLES


def _norm(value) -> str:
    return str(value or "").strip().lstrip("@").lower()


def _names(channel: dict) -> set[str]:
    return {n for n in (_norm(channel.get(k)) for k in ("name", "displayName", "serviceId")) if n}


def link_state(account: dict) -> dict:
    """What the API shows for an account: whether it is linked and to which channel."""
    linked = bool(account.get("buffer_channel_id"))
    return {"linked": linked, "service": account.get("buffer_service"), "channel_id": account.get("buffer_channel_id"),
            "channel_name": account.get("buffer_channel_name"), "linked_at": account.get("buffer_linked_at"),
            "sentence": (f"Linked to the Buffer channel {account.get('buffer_channel_name') or account.get('buffer_channel_id')}."
                         if linked else "Not linked to a Buffer channel yet. Run tools/link_buffer_accounts.py.")}


def plan(channels: list[dict], accounts: list[dict], references: dict[str, int] | None = None) -> dict:
    """What linking would do. `references` maps account id -> how many rows use it (clips, posts, ...), so a removal can say whether the
    account is deleted or retired. Usable channels only: locked or disconnected ones are listed under `skipped`."""
    references = references or {}
    result = {"link": [], "adopt": [], "create": [], "remove": [], "skipped": [], "already": []}
    taken: set[str] = set()
    free_accounts = []
    for account in accounts:
        if account.get("buffer_channel_id"):
            result["already"].append({"account": account["handle"], "platform": account["platform"], "channel": account.get("buffer_channel_name")})
            taken.add(account["buffer_channel_id"])
        else:
            free_accounts.append(account)
    usable = []
    for channel in channels:
        service = str(channel.get("service", "")).lower()
        if service not in SERVICE_PLATFORM:
            result["skipped"].append({"channel": channel.get("name"), "service": service, "why": "The system posts to Instagram, YouTube and TikTok only."})
        elif channel.get("isLocked") or channel.get("isDisconnected"):
            result["skipped"].append({"channel": channel.get("name"), "service": service, "why": "The channel is locked or disconnected in Buffer."})
        elif channel["id"] not in taken:
            usable.append(channel)
    used_accounts: set[str] = set()
    leftovers = []
    for channel in usable:
        platform = SERVICE_PLATFORM[str(channel["service"]).lower()]
        match = [a for a in free_accounts if a["platform"] == platform and str(a["id"]) not in used_accounts and _norm(a["handle"]) in _names(channel)]
        if len(match) == 1:
            used_accounts.add(str(match[0]["id"]))
            result["link"].append({"account_id": str(match[0]["id"]), "account": match[0]["handle"], "platform": platform,
                                   "channel_id": channel["id"], "channel": channel.get("name"), "service": channel["service"]})
        else:
            leftovers.append((channel, platform))
    for channel, platform in leftovers:
        placeholders = [a for a in free_accounts if a["platform"] == platform and str(a["id"]) not in used_accounts and is_placeholder(a)]
        handle = _norm(channel.get("name")) or _norm(channel.get("displayName"))
        entry = {"platform": platform, "channel_id": channel["id"], "channel": channel.get("name"), "service": channel["service"], "handle": handle}
        if len(placeholders) == 1:       # the placeholder becomes this account (keeps its clips, niche and language)
            used_accounts.add(str(placeholders[0]["id"]))
            result["adopt"].append({**entry, "account_id": str(placeholders[0]["id"]), "account": placeholders[0]["handle"]})
        else:
            result["create"].append(entry)
    for account in free_accounts:
        if is_placeholder(account) and str(account["id"]) not in used_accounts:
            used = references.get(str(account["id"]), 0)
            result["remove"].append({"account_id": str(account["id"]), "account": account["handle"], "platform": account["platform"],
                                     "how": "retired (it is used by existing clips or posts)" if used else "deleted", "used_by": used})
    return result


def describe(planned: dict) -> list[str]:
    """The plan as plain sentences, one per line."""
    lines = []
    for x in planned["already"]:
        lines.append(f"Already linked: @{x['account']} ({x['platform']}) -> {x['channel']}.")
    for x in planned["link"]:
        lines.append(f"Link @{x['account']} ({x['platform']}) to the {x['service']} channel '{x['channel']}'.")
    for x in planned["adopt"]:
        lines.append(f"Turn the placeholder @{x['account']} into @{x['handle']} and link it to the {x['service']} channel '{x['channel']}'.")
    for x in planned["create"]:
        lines.append(f"Add the account @{x['handle']} ({x['platform']}) and link it to the {x['service']} channel '{x['channel']}'.")
    for x in planned["remove"]:
        lines.append(f"Remove the placeholder @{x['account']} ({x['platform']}): {x['how']}.")
    for x in planned["skipped"]:
        lines.append(f"Skip the channel '{x['channel']}' ({x['service']}): {x['why']}")
    return lines


def references_of(conn, account_ids: list[str]) -> dict[str, int]:
    """How many rows in other tables point at each account (found from the database's own foreign keys, so a new table is counted too)."""
    if not account_ids:
        return {}
    fks = conn.execute(
        """select c.conrelid::regclass::text as tbl, a.attname as col
           from pg_constraint c join pg_attribute a on a.attrelid = c.conrelid and a.attnum = c.conkey[1]
           where c.contype = 'f' and c.confrelid = 'accounts'::regclass""").fetchall()
    counts = {i: 0 for i in account_ids}
    for fk in fks:
        for row in conn.execute(f'select "{fk["col"]}"::text as id, count(*) as n from {fk["tbl"]} where "{fk["col"]}" = any(%s::uuid[]) group by 1', (account_ids,)).fetchall():
            counts[row["id"]] = counts.get(row["id"], 0) + row["n"]
    return counts


def apply(conn, owner_id, planned: dict) -> dict:
    """Carry out a plan. Idempotent: running it again changes nothing once everything is linked."""
    done = {"linked": 0, "adopted": 0, "created": 0, "deleted": 0, "retired": 0}
    for x in planned["link"] + planned["adopt"]:
        sets, args = "buffer_service = %s, buffer_channel_id = %s, buffer_channel_name = %s, buffer_linked_at = now()", \
                     [x["service"].lower(), x["channel_id"], x["channel"]]
        if "handle" in x:                                        # an adopted placeholder takes the channel's handle
            sets += ", handle = %s"
            args.append(x["handle"])
        conn.execute(f"update accounts set {sets} where id = %s", (*args, x["account_id"]))
        done["adopted" if "handle" in x else "linked"] += 1
        audit(conn, "account.buffer_linked", "accounts", x["account_id"], {"channel": x["channel"], "service": x["service"]})
    for x in planned["create"]:
        row = conn.execute(
            """insert into accounts (platform, handle, owner_operator_id, buffer_service, buffer_channel_id, buffer_channel_name, buffer_linked_at)
               values (%s, %s, %s, %s, %s, %s, now()) returning id""",
            (x["platform"], x["handle"], owner_id, x["service"].lower(), x["channel_id"], x["channel"])).fetchone()
        done["created"] += 1
        audit(conn, "account.buffer_linked", "accounts", row["id"], {"channel": x["channel"], "service": x["service"], "created": True})
    for x in planned["remove"]:
        if x["used_by"]:
            conn.execute("update accounts set status = 'retired', status_note = 'Placeholder account, replaced by the Buffer channel.' where id = %s", (x["account_id"],))
            done["retired"] += 1
        else:
            conn.execute("delete from accounts where id = %s", (x["account_id"],))
            done["deleted"] += 1
        audit(conn, "account.placeholder_removed", "accounts", x["account_id"], {"handle": x["account"], "how": x["how"]})
    return done
