"""Read the 6 Joey moments from the LIVE database (read-only session) and write segments.json: the words of each moment, exactly as the
hooks stage sees them (words from start-0.1 to end+0.1), plus the hook production made. Nothing is written to the database.
Usage: python build_segments.py [port]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

PORT = sys.argv[1] if len(sys.argv) > 1 else "49544"
CAMPAIGN = "ee2244d0-9833-4ca1-932e-482bff37e648"
conn = psycopg.connect(f"host=127.0.0.1 port={PORT} dbname=postgres user=postgres", options="-c default_transaction_read_only=on", row_factory=dict_row)
version = conn.execute("select v.raw_text, v.rules_json from campaigns c join campaign_versions v on v.id = c.approved_version_id where c.id = %s", (CAMPAIGN,)).fetchone()
src = conn.execute("select id from source_assets where campaign_id = %s and deleted_at is null", (CAMPAIGN,)).fetchone()
key = conn.execute("""select v.word_json_path from source_assets s join transcripts t on t.source_hash = s.file_hash and t.language = s.language
                      join transcript_versions v on v.transcript_id = t.id where s.id = %s order by v.version_no desc limit 1""", (src["id"],)).fetchone()["word_json_path"]
words = json.loads((Path(r"L:\Projects\Clipping\.data\storage") / key).read_text(encoding="utf-8"))
cols = []
cands = conn.execute("""select ca.id, ca.rank, ca.start_s, ca.end_s, (select h.text from hooks h where h.candidate_id = ca.id order by h.chosen desc, h.rank limit 1) as production_hook
                        from candidates ca where ca.source_id = %s and ca.status <> 'filtered' order by ca.rank""", (src["id"],)).fetchall()
items = [i for i in version["rules_json"]["spec"]["items"] if i["key"] in ("hook.constraints", "priority.content", "content.forbidden", "content.allowed_categories")]
out = {"campaign": {"name": "Joey x Streetbike Tommy Jet Ski Backflip", "types": ["Entertainment"],
                    "constraints": [str(i["value"]) for i in items]},
       "segments": []}
for c in cands:
    lo, hi = float(c["start_s"]) - 0.1, float(c["end_s"]) + 0.1
    seg = " ".join(w["text"] for w in words if w["start"] >= lo and w["end"] <= hi)
    out["segments"].append({"id": str(c["id"])[:8], "rank": c["rank"], "start_s": float(c["start_s"]), "end_s": float(c["end_s"]), "text": seg,
                            "production_hook": c["production_hook"]})
Path(__file__).with_name("segments.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(cols, len(out["segments"]), [len(s["text"].split()) for s in out["segments"]], [s["production_hook"] for s in out["segments"]])
