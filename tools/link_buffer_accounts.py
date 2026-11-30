"""Link the system's accounts to the owner's Buffer channels (read-only unless --apply).

    python tools/link_buffer_accounts.py              # list Buffer's channels, show what would be linked, adopted, added or removed
    python tools/link_buffer_accounts.py --apply      # do it (once the list looks right)

Reads BUFFER_ACCESS_TOKEN from .env (never printed). The only call to Buffer is the read-only channels query. Placeholder accounts
(sample_owner_ig, sample_owner_yt, j) are adopted by a channel of the same platform when there is one, else removed: deleted when
nothing uses them, retired when clips or posts do. Run it where the live database is (the app may keep running).
    --env PATH   use another .env file (default: the repository's own)."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from clipping import buffer_link, config, ops                       # noqa: E402
from clipping.adapters.buffer_publishing import BufferError, BufferPublishing   # noqa: E402
from clipping.db import Actor, get_db                              # noqa: E402


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="make the changes (default: only show them)")
    parser.add_argument("--env", type=Path, default=None, help="path of the .env file with BUFFER_ACCESS_TOKEN")
    args = parser.parse_args(argv)
    config.load_dotenv(args.env)
    try:
        channels = BufferPublishing({}).list_channels()
    except BufferError as exc:
        print(f"Could not read Buffer: {exc}")
        return 1
    print(f"Buffer channels ({len(channels)}):")
    for c in channels:
        flags = " (locked)" if c.get("isLocked") else " (disconnected)" if c.get("isDisconnected") else ""
        print(f"  - {c.get('service')}: {c.get('name')} / {c.get('displayName')}{flags}")
    db = get_db()
    owner = ops.ensure_owner(db)
    with db.session(owner) as conn:
        accounts = conn.execute("select * from accounts order by platform, handle").fetchall()
        refs = buffer_link.references_of(conn, [str(a["id"]) for a in accounts if buffer_link.is_placeholder(a)])
        planned = buffer_link.plan(channels, accounts, refs)
        print("\nWhat would change:" if not args.apply else "\nChanging:")
        for line in buffer_link.describe(planned) or ["Nothing to change."]:
            print("  " + line)
        if not args.apply:
            print("\nNothing was changed. Run again with --apply to do this.")
            return 0
        print("\nDone:", buffer_link.apply(conn, owner.operator_id, planned))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
