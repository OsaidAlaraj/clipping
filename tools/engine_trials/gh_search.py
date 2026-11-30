"""GitHub repo search sorted by stars with a recent pushed filter. Usage: gh_search.py "query" [min_pushed]"""
import json, subprocess, sys
q = sys.argv[1]; pushed = sys.argv[2] if len(sys.argv) > 2 else "2026-05-30"
r = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", f"q={q} pushed:>{pushed}", "-f", "sort=stars", "-f", "per_page=8"],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
for i in json.loads(r.stdout or "{}").get("items", []):
    print(f'{i["stargazers_count"]:>6} {str((i.get("license") or {}).get("spdx_id")):<12} {i["pushed_at"][:10]} {i["full_name"]} - {(i.get("description") or "")[:70]}')
