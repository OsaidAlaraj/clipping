"""F2 measurement: run the real moment engine (`moments.find`) on a stored source with and without the frame look, through a connection that
only lets SELECTs through (every write is swallowed), so a live database is never changed. The AI is switched off (rating, comparison and the
scout are unavailable), so the ranking is signals-only: what is measured is the frame look's own effect on which windows are kept.

  python tools/engine_trials/f2_measure.py <pgdata dir> <data dir> <source id> <profile> [truth json]

Prints, per route: windows kept, stunts touched / the backflip G8 in a kept window (when a truth file is given), source-card seconds inside kept
windows, the funnel, and the frame-look cost."""
import json
import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
pgdata, data, source_id, profile = sys.argv[1:5]
truth = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else None
os.environ["CLIPPING_DATA_DIR"] = data
os.environ["CLIPPING_USE_FAKES"] = "1"
os.environ["TEMP"] = os.environ["TMP"] = str(ROOT / ".data" / "r2" / "tmp")
sys.path.insert(0, str(ROOT / "backend"))

import psycopg  # noqa: E402
from psycopg.rows import dict_row  # noqa: E402
import pixeltable_pgserver as pg  # noqa: E402

from clipping import moment_engines, moments, router, hook_patterns  # noqa: E402
from clipping.agents import moments_llm  # noqa: E402
from clipping.core import AppError  # noqa: E402


class ReadOnly:
    """Lets SELECT/WITH through, swallows everything else."""
    def __init__(self, conn):
        self.c = conn

    class _Nothing:
        def fetchone(self):
            return {"id": uuid.uuid4()}

        def fetchall(self):
            return []

    def execute(self, sql, params=None):
        head = sql.lstrip().lower()
        if head.startswith(("select", "with")):
            return self.c.execute(sql, params)
        return self._Nothing()


def off(*a, **k):
    raise AppError("the AI is off in this measurement", "llm_off")


moments_llm.rate = off
moments_llm.compare = off
moment_engines.moments_scout.propose = off
moments._store = lambda src, result: None
moments._record_funnel = lambda *a, **k: None
moments._alerts = lambda *a, **k: None
router.record = lambda *a, **k: None
hook_patterns.record = lambda *a, **k: None

import dataclasses  # noqa: E402
from clipping import profiles as profiles_mod  # noqa: E402

_get = profiles_mod.get


def get_with_032(conn_, name):
    """The stored profile as migration 032 would leave it (route + action weight), so the measurement does not need the live database migrated."""
    prof = _get(conn_, name)
    if prof.name in ("entertainment", "sports") and "action" in prof.weights and prof.weights["action"] == 0.0:
        k = 0.7 if prof.name == "entertainment" else 0.8
        weights = {f: round(w * k, 4) for f, w in prof.weights.items()}
        weights["action"] = 0.30 if prof.name == "entertainment" else 0.20
        prof = dataclasses.replace(prof, weights=weights, route=tuple(dict.fromkeys([*prof.route, "frames"])))
    return prof


profiles_mod.get = get_with_032
moments.profiles.get = get_with_032

server = pg.get_server(Path(pgdata), cleanup_mode=None)
raw = psycopg.connect(server.get_uri(), row_factory=dict_row, autocommit=True)
raw.execute("set default_transaction_read_only = on")
conn = ReadOnly(raw)

sponsor_truth = [(s["t0"], s["t1"]) for s in truth["sponsor_spans"]] if truth else []
stunts = [s for s in truth["stunts"] if s["kind"] == "primary"] if truth else []


def report(tag, result):
    kept = result["kept"]
    print(f"\n== {tag}: kept {len(kept)}")
    touched, card = set(), 0.0
    for c in sorted(kept, key=lambda c: c["start_s"]):
        hit = [s["id"] for s in stunts if c["start_s"] <= s["t1"] and c["end_s"] >= s["t0"]]
        touched.update(hit)
        over = sum(max(0.0, min(c["end_s"], b) - max(c["start_s"], a)) for a, b in sponsor_truth)
        card += over
        print(f"  {c['start_s']:8.1f}-{c['end_s']:8.1f} ({c['end_s'] - c['start_s']:4.1f}s) score {c['score']:.2f} {c['source']:7s} stunts {hit} card_s {over:.1f} band {bool((c.get('style') or {}).get('source_band'))}")
    if truth:
        print(f"  stunts touched {len(touched)}/8 {sorted(touched)}; backflip G8 in a clip: {'G8' in touched}; source-card seconds inside clips: {card:.1f}")
    f = result["funnel"]
    print("  funnel:", {k: f[k] for k in ("pooled", "gated", "overlap_removed", "rated", "kept", "engines", "frame_look", "sponsor") if k in f})


for tag, drop in (("without frames", True), ("with frames", False)):
    saved = {k: dict(v) for k, v in {}.items()}
    original = router.route

    def route(conn_, prof, _drop=drop, _orig=original):
        names = _orig(conn_, prof)
        return [n for n in names if not (_drop and n == "frames")] or ["own"]
    if "frames" not in [n for n in original(conn, moments.profiles.get(conn, profile))] and not drop:
        # the stored route may predate migration 032: add the engine for this run only
        route = lambda conn_, prof, _o=original: [*_o(conn_, prof), "frames"]  # noqa: E731
    router.route = route
    result = moments.find(conn, source_id, None, profile)
    report(tag, result)
    router.route = original

if os.environ.get("F2_DEBUG"):
    from clipping import moment_rank as rank
    sel = rank.select

    def spy(ranked, prof, target):
        print("\nRANKED (cutoff target %s):" % target)
        for c in ranked:
            print(f"   {c['start_s']:7.1f}-{c['end_s']:7.1f} {c['source']:7s} score {c['score']:.2f} signal {c['signal']:.2f} peak {c.get('peak_s')} feats {c['features'].get('action')}")
        return sel(ranked, prof, target)
    rank.select = spy
    moments.rank.select = spy
    router.route = lambda conn_, prof: ["own", "topic", "frames"]
    moments.find(conn, source_id, None, profile)
