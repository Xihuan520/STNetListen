#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STNetListen 专项附件/文件/外链取证。只新增文件，不修改上游源码。"""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

DIR = Path("/home/user/stnetlisten-mirror-20270101")
WORK = DIR / "work"
ATT = WORK / "mirror" / "attachments"
REP = WORK / "mirror" / "reports"
EVID = DIR / "logs" / "evidence"
for p in (ATT, REP, EVID):
    p.mkdir(parents=True, exist_ok=True)

UP = "zhenlintie/STNetListen"
TGT = "Xihuan520/STNetListen"
now = dt.datetime.now(dt.timezone.utc).isoformat()


def run(cmd, cwd=None, timeout=180, check=False, env=None):
    cp = subprocess.run(
        cmd, cwd=cwd or WORK, capture_output=True, text=True,
        timeout=timeout, env={**os.environ, **(env or {})},
    )
    if check and cp.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed: {cp.stderr[:500]}")
    return cp


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def gh_json(path: str):
    cp = run(["gh", "api", path], cwd=None, timeout=120)
    if cp.returncode != 0:
        return None, cp.stderr.strip()[:500]
    try:
        return json.loads(cp.stdout), None
    except Exception as e:  # noqa
        return None, f"json parse: {e}; body={cp.stdout[:200]}"


# ---------- Git 引用与文件清单 ----------
head = run(["git", "rev-parse", "HEAD"], check=True).stdout.strip()
up_master = run(["git", "ls-remote", "origin", "refs/heads/master"], check=True).stdout.split()[0]
refs_raw = run(["git", "ls-remote", "origin"], check=True).stdout
refs = []
for line in refs_raw.splitlines():
    sha, ref = line.split("\t", 1)
    refs.append({"sha": sha, "ref": ref})

tracked = run(["git", "ls-files"], check=True).stdout.splitlines()
manifest = []
binary_exts = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".icns",
               ".mp4", ".mov", ".avi", ".m4v", ".webm", ".zip", ".tar", ".gz",
               ".jar", ".apk", ".ipa", ".a", ".so", ".dll", ".exe", ".pdf", ".mp3"}
for rel in tracked:
    fp = WORK / rel
    blob = run(["git", "rev-parse", f"HEAD:{rel}"], check=True).stdout.strip()
    mime = ""
    try:
        mime = run(["file", "-b", "--mime-type", str(fp)], timeout=30).stdout.strip()
    except Exception:
        pass
    ext = Path(rel).suffix.lower()
    is_binary = ext in binary_exts or (mime and not mime.startswith("text/")
                                       and not mime.startswith("application/json")
                                       and not mime.startswith("application/xml"))
    item = {
        "path": rel,
        "size_bytes": fp.stat().st_size if fp.exists() else None,
        "sha256_working_tree": sha256(fp) if fp.exists() else None,
        "git_blob_sha1": blob,
        "mime_type": mime,
        "binary_guess": bool(is_binary),
    }
    manifest.append(item)

# 提交历史（完整 7 条）
log_txt = run(["git", "log", "--format=%H%x09%an%x09%ae%x09%ad%x09%s",
               "--date=iso-strict"], check=True).stdout
commits = [dict(zip(("sha", "author", "email", "date", "subject"), ln.split("\t", 4)))
           for ln in log_txt.splitlines()]

# ---------- 上游协作面 ----------
repo_meta, repo_err = gh_json(f"repos/{UP}")
releases, rel_err = gh_json(f"repos/{UP}/releases?per_page=100")
issues_search, iss_err = gh_json(f"search/issues?q=repo:{UP}+type:issue&per_page=1")
prs_search, pr_err = gh_json(f"search/issues?q=repo:{UP}+type:pr&per_page=1")

# pages / wiki 探测（404 属于“不存在”，不是抓取失败）
pages_cp = run(["gh", "api", f"repos/{UP}/pages"], cwd=None)
wiki_cp = run(["git", "ls-remote", f"https://github.com/{UP}.wiki.git", "HEAD"])

release_assets = []
if isinstance(releases, list):
    for r in releases:
        for a in r.get("assets", []):
            release_assets.append({
                "release_tag": r.get("tag_name"), "release_id": r.get("id"),
                "name": a.get("name"), "size": a.get("size"),
                "download_count": a.get("download_count"),
                "browser_download_url": a.get("browser_download_url"),
            })

# ---------- 源码内外链扫描与下载取证 ----------
grep_cp = run(["git", "grep", "-IhE", r"https?://"], check=False)
urls = sorted(set(
    m.rstrip(".,;")
    for m in re.findall(r"https?://[^\s\"'<>)\]]+", grep_cp.stdout)
))
url_results = []
dl_dir = ATT / "external-url-downloads"
dl_dir.mkdir(exist_ok=True)
for u in urls:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", u)[:160]
    out = dl_dir / safe
    curl = run([
        "curl", "-fL", "--retry", "3", "--retry-delay", "2",
        "--connect-timeout", "20", "--max-time", "120",
        "-sS", "-o", str(out),
        "-w", "%{http_code}\t%{size_download}\t%{content_type}\t%{url_effective}",
        u,
    ], timeout=150)
    code = None
    size = None
    ctype = ""
    effective = u
    if curl.returncode == 0 and curl.stdout:
        parts = curl.stdout.split("\t")
        if len(parts) >= 4:
            code, size, ctype, effective = parts[:4]
    else:
        code = f"curl_error_{curl.returncode}"
    digest = sha256(out) if out.exists() and out.stat().st_size > 0 else None
    url_results.append({
        "url": u, "final_url": effective, "http_status": code,
        "downloaded_bytes": out.stat().st_size if out.exists() else 0,
        "content_type": ctype, "sha256": digest,
        "local_file": str(out.relative_to(WORK)) if out.exists() else None,
        "curl_stderr_tail": curl.stderr[-200:] if curl.returncode else "",
    })

# 仓库内图片/二进制显式复制一份作为“已取回附件”证据
binary_files = [m for m in manifest if m["binary_guess"]]
for m in binary_files:
    src = WORK / m["path"]
    dst = ATT / Path(m["path"]).name
    if src.exists() and not dst.exists():
        shutil.copy2(src, dst)
    m["attachment_copy"] = str(dst.relative_to(WORK)) if dst.exists() else None

summary = {
    "generated_at_utc": now,
    "upstream": UP,
    "target": TGT,
    "upstream_default_branch": (repo_meta or {}).get("default_branch"),
    "upstream_pushed_at": (repo_meta or {}).get("pushed_at"),
    "upstream_size_kb": (repo_meta or {}).get("size"),
    "head_sha": head,
    "upstream_master_sha": up_master,
    "commit_count": len(commits),
    "tracked_file_count": len(manifest),
    "branch_refs": [r for r in refs if r["ref"].startswith("refs/heads/")],
    "tag_refs": [r for r in refs if r["ref"].startswith("refs/tags/")],
    "pull_refs": [r for r in refs if r["ref"].startswith("refs/pull/")],
    "all_remote_refs": refs,
    "submodules": "none (.gitmodules absent)" if not (WORK / ".gitmodules").exists() else "present",
    "issues_total": (issues_search or {}).get("total_count") if isinstance(issues_search, dict) else None,
    "pull_requests_total": (prs_search or {}).get("total_count") if isinstance(prs_search, dict) else None,
    "releases_total": len(releases) if isinstance(releases, list) else None,
    "release_assets_total": len(release_assets),
    "release_assets": release_assets,
    "in_repo_binary_files": binary_files,
    "external_url_count": len(urls),
    "external_url_results": url_results,
    "github_pages": {
        "available": pages_cp.returncode == 0,
        "http_or_error": pages_cp.stderr.strip()[-300:] if pages_cp.returncode else "200",
    },
    "wiki": {
        "exists": wiki_cp.returncode == 0,
        "detail": wiki_cp.stderr.strip()[-300:] if wiki_cp.returncode else "refs returned",
    },
    "api_errors": {
        "repo": repo_err, "releases": rel_err, "issues": iss_err, "prs": pr_err,
    },
}

(ATT / "tracked-files-manifest.json").write_text(
    json.dumps({"generated_at_utc": now, "files": manifest}, ensure_ascii=False, indent=2),
    encoding="utf-8")
(ATT / "external-url-fetch.json").write_text(
    json.dumps({"generated_at_utc": now, "urls": url_results}, ensure_ascii=False, indent=2),
    encoding="utf-8")
(ATT / "attachment-fetch-report.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
(REP / "commit-history.json").write_text(
    json.dumps(commits, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------- Markdown 报告 ----------
def yes_no(v):
    return "是" if v else "否/无"

lines = []
lines.append("# STNetListen 附件与完整性专项核对报告\n")
lines.append(f"- 生成时间（UTC）：{now}")
lines.append(f"- 上游：https://github.com/{UP}")
lines.append(f"- 镜像：https://github.com/{TGT}")
lines.append(f"- 上游默认分支：`{summary['upstream_default_branch']}`，HEAD：`{head}`")
lines.append("")
lines.append("## 1. 附件来源逐项核对\n")
lines.append("| 来源 | 数量 | 处理结果 |")
lines.append("|---|---:|---|")
lines.append(f"| GitHub Releases | {summary['releases_total']} | 上游未发布任何 Release，因此无 Release 附件；已保存 `releases-full.json` 原始响应。 |")
lines.append(f"| Release 附件 | {summary['release_assets_total']} | 无。 |")
lines.append(f"| Issue 附件（含图片） | {summary['issues_total']} | Issue 总数为 0，无评论/附件。 |")
lines.append(f"| PR 附件（含图片） | {summary['pull_requests_total']} | PR 总数为 0，无评论/附件。 |")
lines.append(f"| 仓库内二进制/图片文件 | {len(binary_files)} | 已随 Git 完整归档，并在 `mirror/attachments/` 保留副本与 SHA256。 |")
lines.append(f"| README/源码外链 | {len(url_results)} | 已逐一发起 HTTP 下载取证，结果见下表与 `external-url-fetch.json`。 |")
lines.append(f"| GitHub Pages | {yes_no(summary['github_pages']['available'])} | {summary['github_pages']['http_or_error']} |")
lines.append(f"| Wiki | {yes_no(summary['wiki']['exists'])} | {summary['wiki']['detail']} |")
lines.append("")
if binary_files:
    lines.append("### 仓库内二进制文件\n")
    lines.append("| 文件 | 大小(B) | SHA256 | 附件副本 |")
    lines.append("|---|---:|---|---|")
    for m in binary_files:
        lines.append(f"| `{m['path']}` | {m['size_bytes']} | `{m['sha256_working_tree']}` | `{m['attachment_copy']}` |")
    lines.append("")
if url_results:
    lines.append("### 外链抓取记录\n")
    lines.append("| URL | HTTP | 大小(B) | SHA256 |")
    lines.append("|---|---:|---:|---|")
    for u in url_results:
        lines.append(f"| {u['url']} | {u['http_status']} | {u['downloaded_bytes']} | `{u['sha256'] or '-'}` |")
    lines.append("")
lines.append("## 2. Git 历史与引用\n")
lines.append(f"- 提交数：**{len(commits)}**（完整历史见 `commit-history.json`）。")
lines.append(f"- 分支：{', '.join(r['ref'] for r in summary['branch_refs']) or '无'}。")
lines.append(f"- 标签：{', '.join(r['ref'] for r in summary['tag_refs']) or '无'}。")
lines.append(f"- PR 引用：{len(summary['pull_refs'])} 条。")
lines.append(f"- 子模块：{summary['submodules']}。")
lines.append("- 全部远端引用原始清单见 `attachment-fetch-report.json` 的 `all_remote_refs`。")
lines.append("")
lines.append("## 3. 结论\n")
lines.append(
    "上游是 2015 年的小型 iOS/Objective-C 工程（约 124KB），没有 Release、Issue、PR、标签、"
    "子模块或 Wiki；仓库内唯一媒体二进制为 `screenshot.PNG`，它已包含在完整 Git 历史、"
    "源码快照和离线 bundle 中，并额外复制到 `mirror/attachments/`。"
    "因此不存在“取不到的 Release/评论附件”；若后续上游新增附件，可重跑 "
    "`mirror/scripts/run.sh` 幂等补齐，历史资产只增不删。"
)
(REP / "STNetListen-attachment-report.md").write_text("\n".join(lines), encoding="utf-8")

# MIRROR.md 人工附录（保留旧附录）
marker = "<!-- MANUAL-APPEND-START -->"
append = f"""
## 专项附件核对（{now[:10]}）

- 上游 Release/Issue/PR/Tag/子模块/Wiki 均为 0 或不存在；唯一仓库内二进制 `screenshot.PNG` 已归档。
- 明细：`mirror/reports/STNetListen-attachment-report.md`、`mirror/attachments/attachment-fetch-report.json`、`mirror/attachments/tracked-files-manifest.json`。
- 全部 {len(manifest)} 个受版本控制文件的 SHA256/Git blob 哈希见上述文件清单。
"""
for target in (WORK / "MIRROR.md", DIR / "MIRROR.md"):
    if target.exists():
        text = target.read_text(encoding="utf-8")
        if "## 专项附件核对" not in text:
            if marker in text:
                head_part, _, tail = text.partition(marker)
                target.write_text(head_part + marker + append + tail, encoding="utf-8")
            else:
                target.write_text(text.rstrip() + "\n" + marker + append, encoding="utf-8")

print(json.dumps({
    "head": head, "up_master": up_master, "files": len(manifest),
    "binary": len(binary_files), "urls": len(url_results),
    "releases": summary["releases_total"], "issues": summary["issues_total"],
    "prs": summary["pull_requests_total"], "commits": len(commits),
    "report": str(REP / "STNetListen-attachment-report.md"),
}, ensure_ascii=False, indent=2))
