"""Read-only dump of a source's candidates (incl. filtered, with reasons) from the local DB: dump_source.py <source-id-prefix> <out.json>"""
import json, sys
from pathlib import Path
sys.path.insert(0, r"L:\Projects\Clipping\.claude\worktrees\owner-notes-7eaac2\backend")
from clipping import config
config.load_dotenv(Path(r"L:\Projects\Clipping\.env"))
import psycopg
from psycopg.rows import dict_row
import pixeltable_pgserver as pgserver
uri = pgserver.get_server(Path(r"L:\Projects\Clipping\.data\pg"), cleanup_mode=None).get_uri()   # attach only; never stop the owner's server
with psycopg.connect(uri, row_factory=dict_row) as c:
    c.read_only = True
    cols = [r["column_name"] for r in c.execute("select column_name from information_schema.columns where table_name='candidates'").fetchall()]
    print("cols", cols)
    src = c.execute("select id from source_assets where id::text like %s", (sys.argv[1] + "%",)).fetchall()
    print("sources", src)
    rows = c.execute("select * from candidates where source_id = %s order by start_s", (src[0]["id"],)).fetchall()
    json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), default=str, ensure_ascii=False)
    print(len(rows))
