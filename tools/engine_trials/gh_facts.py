"""Pull repo facts from the GitHub API (stars, licence, pushed_at, archived, open issues, latest release).
Usage: python gh_facts.py owner/repo [owner/repo ...]  -> markdown-ish rows on stdout, JSON in --json file."""
import json, subprocess, sys

def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return json.loads(r.stdout) if r.returncode == 0 and (r.stdout or "").strip() else {"_err": (r.stderr or "").strip()[:120]}

def facts(repo):
    d = gh(f"repos/{repo}")
    if "_err" in d:
        return {"repo": repo, "error": d["_err"]}
    rel = gh(f"repos/{repo}/releases/latest")
    return {"repo": d["full_name"], "stars": d["stargazers_count"], "license": (d.get("license") or {}).get("spdx_id"),
            "pushed": d["pushed_at"][:10], "archived": d["archived"], "issues": d["open_issues_count"],
            "release": (rel.get("published_at") or "none")[:10], "lang": d.get("language"), "desc": (d.get("description") or "")[:90]}

if __name__ == "__main__":
    for r in sys.argv[1:]:
        f = facts(r)
        print(json.dumps(f, ensure_ascii=False))
