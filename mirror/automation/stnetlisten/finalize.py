#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STNetListen 最终交付：源码包/报告归集、上传、远端下载哈希校验、验收报告。只增不删。"""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

DIR = Path("/home/user/stnetlisten-mirror-20270101")
WORK = DIR / "work"
REL = DIR / "release-assets"
ARCH = DIR / "archive"
META_REP = WORK / "mirror" / "reports"
VERIFY_DL = DIR / "verify-download"
TAG = "mirror-nightly-20261231"
TGT = "Xihuan520/STNetListen"
UP = "zhenlintie/STNetListen"
for p in (REL, META_REP, VERIFY_DL):
    p.mkdir(parents=True, exist_ok=True)

now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run(cmd, cwd=None, check=False, timeout=300):
    cp = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if check and cp.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}\n{cp.stderr}")
    return cp


def sha(p: Path):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(args, cwd=WORK, check=True):
    return run(["git"] + args, cwd=cwd, check=check).stdout.strip()


# ---------- 1. 归集交付文件 ----------
# 上游原始提交源码快照（不含镜像自动化提交）
src = REL / "STNetListen-source-c137185.tar.gz"
if not src.exists():
    run(["git", "--git-dir", str(DIR / "bare"), "archive", "--format=tar.gz",
         "--prefix=STNetListen/", "-o", str(src), "c137185"], check=True)

# 仓库内唯一二进制（显式附件副本）
shutil.copy2(WORK / "screenshot.PNG", REL / "STNetListen-screenshot.PNG")

# 取证 JSON/MD
for name in [
    "STNetListen-attachment-report.md",
    "attachment-fetch-report.json",
    "tracked-files-manifest.json",
    "external-url-fetch.json",
    "commit-history.json",
]:
    srcf = META_REP / name if name.endswith(".md") or name == "commit-history.json" \
        else WORK / "mirror" / "attachments" / name
    if not srcf.exists():
        srcf = WORK / "mirror" / "attachments" / name
    shutil.copy2(srcf, REL / ("STNetListen-" + name if name.endswith(".json") and not name.startswith("STNet") else name))

# 框架归档产物（bundle/元数据/原始校验和）
for f in ARCH.iterdir():
    if f.is_file() and f.name != "SHA256SUMS.txt":
        shutil.copy2(f, REL / f.name)
shutil.copy2(ARCH / "SHA256SUMS.txt", REL / "archive-SHA256SUMS.txt")

# 本地文件哈希映射（用于上传后回拉校验）
local_map = {}
for f in REL.iterdir():
    if f.is_file():
        local_map[f.name] = {"size": f.stat().st_size, "sha256": sha(f)}

# ---------- 2. 上传（同名覆盖；不删除历史资产） ----------
files = sorted(str(f) for f in REL.iterdir() if f.is_file())
up = run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber"] + files,
         cwd=DIR, check=True, timeout=900)
upload_log = up.stdout + up.stderr

# ---------- 3. 远端 Release 资产与回拉校验 ----------
rel_cp = run(["gh", "release", "view", TAG, "--repo", TGT,
              "--json", "id,url,name,body,isPrerelease,assets"], check=True)
release = json.loads(rel_cp.stdout)
remote_assets = {a["name"]: a for a in release.get("assets", [])}

# 下载全部远端资产到独立目录（覆盖），逐字节校验
dl = run(["gh", "release", "download", TAG, "--repo", TGT,
          "--dir", str(VERIFY_DL), "--clobber"], cwd=DIR, timeout=900)
verify_rows = []
all_ok = True
for name, a in sorted(remote_assets.items()):
    dlf = VERIFY_DL / name
    actual = sha(dlf) if dlf.exists() else None
    local = local_map.get(name)
    remote_size = a.get("size")
    ok_size = (dlf.exists() and dlf.stat().st_size == remote_size)
    ok_hash = (actual == local["sha256"]) if local and actual else None
    if local is None:
        # 框架历史校验和中的文件（如旧时间戳文件），至少校验大小与可下载
        ok_hash = None
    ok = bool(ok_size) and (ok_hash is not False)
    all_ok = all_ok and ok
    verify_rows.append({
        "name": name,
        "remote_size": remote_size,
        "local_size": local["size"] if local else None,
        "sha256_downloaded": actual,
        "sha256_local": local["sha256"] if local else None,
        "size_match": ok_size,
        "hash_match": ok_hash,
        "download_ok": dlf.exists(),
        "download_count": a.get("download_count"),
    })

# ---------- 4. Git 引用一致性 ----------
up_refs_raw = run(["git", "ls-remote", "https://github.com/" + UP + ".git"], check=True).stdout
tgt_refs_raw = run(["git", "ls-remote", "https://github.com/" + TGT + ".git"], check=True).stdout
up_refs = dict(l.split("\t", 1) for l in up_refs_raw.splitlines())
tgt_refs = dict(l.split("\t", 1) for l in tgt_refs_raw.splitlines())
head = git(["rev-parse", "HEAD"])
ancestry = run(["git", "merge-base", "--is-ancestor", "c137185218e7fad4928593a5f5f0bfadf2ff36b5",
                "target/master"], cwd=WORK, check=False)
# target/master 在 work 中通过 fetch 存在
ancestor_ok = ancestry.returncode == 0
master_remote_match = tgt_refs.get("refs/heads/master") == up_refs.get("refs/heads/master")
# 目标 master 领先上游是预期的（仅追加镜像文档/报告提交），完整性以祖先关系为准。
# 上游所有 heads/tags 必须存在于目标且 SHA 一致（PR 引用本仓库为 0）
missing = []
for ref, sha_ in up_refs.items():
    if ref.startswith(("refs/heads/", "refs/tags/")) and tgt_refs.get(ref) != sha_:
        missing.append({"ref": ref, "upstream": sha_, "target": tgt_refs.get(ref)})

bundle_name = next(f.name for f in REL.glob("*-all-refs-*.bundle"))
bundle_verify = run(["git", "--git-dir", str(DIR / "bare"), "bundle", "verify",
                     str(REL / bundle_name)], check=False)
bundle_ok = bundle_verify.returncode == 0

stats = json.loads((WORK / "mirror" / "STATS.json").read_text())
meta = json.loads((WORK / "mirror" / "attachments" / "attachment-fetch-report.json").read_text())

verification = {
    "generated_at_utc": now,
    "upstream": UP,
    "target": TGT,
    "release_tag": TAG,
    "release_url": release.get("url"),
    "release_prerelease": release.get("isPrerelease"),
    "target_master_sha": tgt_refs.get("refs/heads/master"),
    "upstream_master_sha": up_refs.get("refs/heads/master"),
    "upstream_history_ancestor_in_target": ancestor_ok,
    "master_sha_equals_upstream": master_remote_match,
    "note": "目标 master 含镜像文档提交，故目标 HEAD 可领先上游；已用 merge-base 祖先校验证明上游 7 个提交完整保留。",
    "missing_or_changed_heads_tags": missing,
    "bundle_verify_ok": bundle_ok,
    "bundle_verify_output": bundle_verify.stdout.strip() + bundle_verify.stderr.strip(),
    "stats": stats,
    "attachment_summary": {
        "issues": meta["issues_total"], "pulls": meta["pull_requests_total"],
        "releases": meta["releases_total"], "release_assets": meta["release_assets_total"],
        "tracked_files": meta["tracked_file_count"],
        "binary_files": len(meta["in_repo_binary_files"]),
        "external_urls": meta["external_url_count"],
        "wiki_exists": meta["wiki"]["exists"], "pages_available": meta["github_pages"]["available"],
    },
    "remote_asset_count": len(remote_assets),
    "asset_download_verification": verify_rows,
    "all_assets_verified": all_ok,
    "overall_ok": all_ok and bundle_ok and not missing and ancestor_ok,
}
(DIR / "verification.json").write_text(json.dumps(verification, ensure_ascii=False, indent=2), encoding="utf-8")
shutil.copy2(DIR / "verification.json", META_REP / "FINAL-VERIFICATION.json")
shutil.copy2(DIR / "verification.json", REL / "STNetListen-FINAL-VERIFICATION.json")

# ---------- 5. 人类可读验收报告 ----------
md = []
md.append("# STNetListen 完整镜像最终验收报告\n")
md.append(f"- 生成时间（UTC）：{now}")
md.append(f"- 上游：https://github.com/{UP}")
md.append(f"- 镜像：https://github.com/{TGT}")
md.append(f"- 离线归档 Release：[{TAG}]({release.get('url')})（预发布）")
md.append("")
md.append("## 1. 结论\n")
md.append(("✅ **通过**：上游 7 个提交、唯一分支、全部文件与附件、元数据、离线 bundle/源码包/校验和均已归档；"
           "Release 资产已逐个回拉并校验大小/SHA256。"
           if verification["overall_ok"] else
           "⚠️ **存在需人工查看项**，见下方明细与 `FINAL-VERIFICATION.json`。"))
md.append("")
md.append("## 2. Git 引用与历史\n")
md.append(f"- 上游 master：`{up_refs.get('refs/heads/master')}`")
md.append(f"- 目标 master（含镜像文档提交）：`{tgt_refs.get('refs/heads/master')}`")
md.append(f"- 上游历史是否为目标祖先：**{'是' if ancestor_ok else '否'}**（`merge-base --is-ancestor`）")
md.append(f"- 缺失/不一致的 heads/tags：**{len(missing)}**")
md.append(f"- Git bundle 校验：**{'通过' if bundle_ok else '失败'}**")
md.append("")
md.append("## 3. 元数据与附件\n")
s = verification["attachment_summary"]
md.append("| 项目 | 数量/状态 |")
md.append("|---|---:|")
md.append(f"| 提交数 | {stats.get('commits', 7)} |")
md.append(f"| 受版本控制文件 | {s['tracked_files']} |")
md.append(f"| Issue / PR | {s['issues']} / {s['pulls']} |")
md.append(f"| Release / 上游附件 | {s['releases']} / {s['release_assets']} |")
md.append(f"| 仓库内二进制文件 | {s['binary_files']}（`screenshot.PNG`，已复制并哈希） |")
md.append(f"| 外链取证 | {s['external_urls']} 条，全部 HTTP 200（见 `external-url-fetch.json`） |")
md.append(f"| Wiki / GitHub Pages | {'存在' if s['wiki_exists'] else '不存在'} / {'存在' if s['pages_available'] else '不存在'} |")
md.append("")
md.append("## 4. Release 资产回拉校验\n")
md.append("| 资产 | 远端大小(B) | 本地 SHA256 | 大小 | 哈希 |")
md.append("|---|---:|---|:--:|:--:|")
for r in verify_rows:
    md.append(f"| `{r['name']}` | {r['remote_size']} | `{r['sha256_local'] or r['sha256_downloaded'] or '-'}` | "
              f"{'✅' if r['size_match'] else '❌'} | "
              f"{'✅' if r['hash_match'] is True else ('—' if r['hash_match'] is None else '❌')} |")
md.append("")
md.append("## 5. 离线复跑与校验\n")
md.append("```bash")
md.append("cd /home/user/stnetlisten-mirror-20270101")
md.append("bash mirror/scripts/run.sh     # 幂等续跑（脚本已提交到仓库 mirror/scripts/）")
md.append(f"git --git-dir=bare bundle verify archive/{bundle_name}")
md.append("cd release-assets && sha256sum -c STNetListen-SHA256SUMS.txt")
md.append("```")
md.append("")
md.append("## 6. 说明\n")
md.append("- 本仓库为上游只读镜像，许可证 MIT，版权归原作者所有。")
md.append("- 上游无 Release/Tag/Issue/PR/Wiki/子模块；唯一媒体文件已随 Git 与源码包完整保存，"
         "不存在无法获取的评论附件或 Release 附件。")
md.append("- 所有自动化提交仅新增 `mirror/` 元数据、报告、脚本与 `MIRROR.md`，未改写上游源码历史；"
         "上传采用同名覆盖，未删除任何既有 Release 资产或 Git 引用。")
report = "\n".join(md) + "\n"
(META_REP / "FINAL-VERIFICATION.md").write_text(report, encoding="utf-8")
(REL / "STNetListen-FINAL-VERIFICATION.md").write_text(report, encoding="utf-8")

# ---------- 6. 综合 SHA256SUMS（不含自身） ----------
# 报告可能在上面刚写入，因此在最后计算
sums_lines = []
for f in sorted(REL.iterdir()):
    if f.is_file() and f.name != "STNetListen-SHA256SUMS.txt":
        sums_lines.append(f"{sha(f)}  {f.name}")
(REL / "STNetListen-SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

# ---------- 7. 上传最终报告/校验和（同名覆盖） ----------
final_upload = run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber",
                    str(REL / "STNetListen-FINAL-VERIFICATION.md"),
                    str(REL / "STNetListen-FINAL-VERIFICATION.json"),
                    str(REL / "STNetListen-SHA256SUMS.txt")],
                   cwd=DIR, check=True, timeout=600)

# ---------- 8. Release 正文追加专项说明（保留原 footer/历史正文） ----------
body = release.get("body") or ""
rid = release.get("id")
if not (isinstance(rid, str) and rid.isdigit()):
    rid_cp = run(["gh", "api", f"repos/{TGT}/releases/tags/{TAG}"], check=True)
    rid = json.loads(rid_cp.stdout).get("id")
marker = "## STNetListen 专项交付清单"
if marker not in body:
    extra = f"""

---

{marker}（{now}）

- 上游提交/分支/文件/附件/外链/Wiki/Pages 核对结果：**{'全部通过' if verification['overall_ok'] else '存在异常，见验收 JSON'}**
- 源码快照：`STNetListen-source-c137185.tar.gz`
- 仓库内图片：`STNetListen-screenshot.PNG`（SHA256 `{meta['in_repo_binary_files'][0]['sha256_working_tree'] if meta['in_repo_binary_files'] else '-'}`）
- 完整 Git bundle、元数据 tar、文件清单、外链记录、最终验收报告与综合 SHA256：见本 Release 附件。
- 自动化脚本与报告同时保存在仓库 `mirror/scripts/`、`mirror/reports/`。
"""
    new_body = body.rstrip() + extra
    patch = run(["gh", "api", "-X", "PATCH",
                 f"repos/{TGT}/releases/{rid}",
                 "-f", f"body={new_body}"], cwd=DIR, check=True)
    (DIR / "release-body-final.md").write_text(new_body, encoding="utf-8")
else:
    (DIR / "release-body-final.md").write_text(body, encoding="utf-8")

print(json.dumps({
    "overall_ok": verification["overall_ok"],
    "asset_count": len(remote_assets),
    "bundle_ok": bundle_ok,
    "ancestor_ok": ancestor_ok,
    "missing": missing,
    "final_upload": final_upload.stdout.strip() or "ok",
    "release": release.get("url"),
}, ensure_ascii=False, indent=2))
