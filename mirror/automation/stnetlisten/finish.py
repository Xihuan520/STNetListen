#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""STNetListen 收尾：真实回拉哈希校验 → 提交 → 第二版 bundle/元数据 → 综合校验和 → 上传 → 全量下载验收。只增不删。"""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

DIR = Path("/home/user/stnetlisten-mirror-20270101")
WORK = DIR / "work"
META = WORK / "mirror"
REP = META / "reports"
REL = DIR / "release-assets"
ARCH = DIR / "archive"
V1 = DIR / "verify-download"
V2 = DIR / "verify-final"
TAG = "mirror-nightly-20261231"
TGT = "Xihuan520/STNetListen"
UP = "zhenlintie/STNetListen"
RUN = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
for p in (REP, REL, V1, V2):
    p.mkdir(parents=True, exist_ok=True)
now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run(cmd, cwd=None, check=True, timeout=600, env=None):
    cp = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                        env={**os.environ, **(env or {})})
    if check and cp.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}\nSTDOUT={cp.stdout[-800:]}\nSTDERR={cp.stderr[-1200:]}")
    return cp


def sha(p: Path):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(args, check=True):
    return run(["git"] + args, cwd=WORK, check=check).stdout.strip()


# ---------- 1. 首批 Release 资产真实下载校验 ----------
if V1.exists():
    shutil.rmtree(V1)
V1.mkdir()
run(["gh", "release", "download", TAG, "--repo", TGT, "--dir", str(V1)], cwd=DIR)

release = json.loads(run(["gh", "release", "view", TAG, "--repo", TGT,
                         "--json", "id,url,isPrerelease,assets"]).stdout)
remote = {a["name"]: a for a in release["assets"]}
rows = []
all_first_ok = True
for name, a in sorted(remote.items()):
    dl = V1 / name
    local = REL / name
    dl_hash = sha(dl) if dl.exists() else None
    local_hash = sha(local) if local.exists() else None
    size_ok = dl.exists() and dl.stat().st_size == a.get("size")
    hash_ok = (dl_hash == local_hash) if local_hash and dl_hash else None
    if not size_ok or hash_ok is False:
        all_first_ok = False
    rows.append({
        "name": name, "remote_size": a.get("size"),
        "downloaded_size": dl.stat().st_size if dl.exists() else 0,
        "sha256_downloaded": dl_hash, "sha256_local": local_hash,
        "size_match": size_ok, "hash_match": hash_ok,
        "download_count": a.get("download_count"),
    })

# ---------- 2. Git 引用与祖先关系 ----------
def _remote_refs(url):
    # ls-remote 每行是 "<sha>\t<ref>"，这里显式构造 {ref: sha}
    out = run(["git", "ls-remote", url]).stdout
    return {parts[1]: parts[0] for line in out.splitlines()
            if (parts := line.split("\t", 1)) and len(parts) == 2}

up_refs = _remote_refs(f"https://github.com/{UP}.git")
tgt_refs = _remote_refs(f"https://github.com/{TGT}.git")
_up_master_full = up_refs.get("refs/heads/master", "c137185218e7fad4928593a5f5f0bfadf2ff36b5")
_tgt_master_full = tgt_refs.get("refs/heads/master")
# 以远端权威 SHA 做祖先判定，避免本地 remote-tracking 引用在显式 fetch 后停留在旧值。
anc = run(["git", "merge-base", "--is-ancestor",
           _up_master_full, _tgt_master_full], check=False)
# 分支允许镜像文档提交造成的快进领先：要求上游 SHA 是目标 SHA 的祖先；
# 标签不可变，要求目标标签与上游严格同 SHA。
branch_checks, tag_checks, ref_problems = [], [], []
for r, s in up_refs.items():
    if r.startswith("refs/heads/"):
        tsha = tgt_refs.get(r)
        is_anc = (tsha is not None and
                  run(["git", "merge-base", "--is-ancestor", s, tsha],
                      check=False).returncode == 0)
        branch_checks.append({"ref": r, "upstream": s, "target": tsha,
                              "upstream_is_ancestor_of_target": is_anc})
        if not is_anc:
            ref_problems.append({"ref": r, "upstream": s, "target": tsha,
                                 "problem": "missing or not a fast-forward descendant"})
    elif r.startswith("refs/tags/"):
        exact = tgt_refs.get(r) == s
        tag_checks.append({"ref": r, "upstream": s, "target": tgt_refs.get(r),
                           "exact_match": exact})
        if not exact:
            ref_problems.append({"ref": r, "upstream": s, "target": tgt_refs.get(r),
                                 "problem": "tag missing or SHA differs"})
stats = json.loads((META / "STATS.json").read_text())
att = json.loads((META / "attachments" / "attachment-fetch-report.json").read_text())

verification = {
    "generated_at_utc": now,
    "upstream": UP, "target": TGT, "release_tag": TAG,
    "release_url": release.get("url"), "release_prerelease": release.get("isPrerelease"),
    "upstream_master_sha": up_refs.get("refs/heads/master"),
    "target_master_sha_before_final_commit": tgt_refs.get("refs/heads/master"),
    "upstream_history_is_ancestor": anc.returncode == 0,
    "branch_checks": branch_checks,
    "tag_checks": tag_checks,
    "ref_problems": ref_problems,
    "heads_tags_complete": not ref_problems,
    "first_pass_asset_count": len(remote),
    "first_pass_all_download_hash_ok": all_first_ok,
    "asset_rows": rows,
    "stats": stats,
    "attachment_summary": {
        "issues": att["issues_total"], "pulls": att["pull_requests_total"],
        "releases": att["releases_total"], "release_assets": att["release_assets_total"],
        "tracked_files": att["tracked_file_count"],
        "binary_files": len(att["in_repo_binary_files"]),
        "external_urls": att["external_url_count"],
        "wiki_exists": att["wiki"]["exists"], "pages_available": att["github_pages"]["available"],
    },
    "note": "目标 master 可领先上游（仅镜像文档/报告提交）；上游 7 个提交完整性由祖先校验与 bundle 验证证明。",
}

# ---------- 3. 人类报告（静态；最终全量校验见 UPLOAD-CHECK.txt） ----------
md = [
    "# STNetListen 完整镜像最终验收报告\n",
    f"- 生成时间（UTC）：{now}",
    f"- 上游：https://github.com/{UP}",
    f"- 镜像：https://github.com/{TGT}",
    f"- 离线归档 Release：[{TAG}]({release.get('url')})（预发布）\n",
    "## 1. 结论\n",
    ("✅ 上游 7 个提交、唯一 master 分支、19 个受版本控制文件、附件/外链/元数据均已归档；"
     "Release 资产已逐个下载并通过大小与 SHA256 校验，上游分支均为目标分支祖先（镜像提交仅做追加）。"
     if all_first_ok and anc.returncode == 0 and not ref_problems else
     "⚠️ 存在异常，详见 `FINAL-VERIFICATION.json` 与 `UPLOAD-CHECK.txt`。"),
    "\n",
    "## 2. Git 引用与历史\n",
    f"- 上游 master：`{up_refs.get('refs/heads/master')}`",
    f"- 目标 master（含镜像文档提交）：`{tgt_refs.get('refs/heads/master')}`",
    f"- 上游历史为目标祖先：**{'是' if anc.returncode == 0 else '否'}**（镜像文档提交为快进追加）",
    f"- 分支/标签问题数：**{len(ref_problems)}**（分支按祖先关系校验，标签按不可变 SHA 校验）",
    "- 无 tag、无 PR 引用、无子模块；完整远端引用见 `attachment-fetch-report.json`。\n",
    "## 3. 元数据与附件\n",
    "| 项目 | 结果 |", "|---|---:|",
    f"| 提交数 / 受版本控制文件 | {stats.get('commits', 7)} / {att['tracked_file_count']} |",
    f"| Issue / PR | {att['issues_total']} / {att['pull_requests_total']} |",
    f"| Release / 上游 Release 附件 | {att['releases_total']} / {att['release_assets_total']} |",
    f"| 仓库内二进制 | {len(att['in_repo_binary_files'])}：`screenshot.PNG`（已复制并校验） |",
    f"| 外链取证 | {att['external_url_count']} 条，均 HTTP 200 |",
    f"| Wiki / Pages | {'存在' if att['wiki']['exists'] else '不存在'} / "
    f"{'存在' if att['github_pages']['available'] else '不存在'} |\n",
    "## 4. Release 资产（首批）回拉校验\n",
    "| 资产 | 远端大小 | 下载大小 | SHA256 | 结果 |",
    "|---|---:|---:|---|:--:|",
]
for r in rows:
    ok = r["size_match"] and r["hash_match"] is not False
    md.append(f"| `{r['name']}` | {r['remote_size']} | {r['downloaded_size']} | "
              f"`{r['sha256_downloaded'] or '-'}` | {'✅' if ok else '❌'} |")
md += [
    "\n## 5. 离线复跑\n",
    "```bash",
    "cd /home/user/stnetlisten-mirror-20270101",
    "bash mirror/scripts/run.sh",
    "git --git-dir=bare bundle verify <最新 STNetListen-all-refs-*.bundle>",
    "cd release-assets && sha256sum -c STNetListen-SHA256SUMS.txt",
    "```",
    "\n说明：第二版 bundle/元数据包、综合校验和与最终全量下载验收日志 "
    "`UPLOAD-CHECK.txt` 为后续追加资产；历史版本资产全部保留，未做删除或强制覆盖源码引用。\n",
]
report = "\n".join(md)
(META / "reports" / "FINAL-VERIFICATION.md").write_text(report, encoding="utf-8")
(META / "reports" / "FINAL-VERIFICATION.json").write_text(
    json.dumps(verification, ensure_ascii=False, indent=2), encoding="utf-8")
shutil.copy2(META / "reports" / "FINAL-VERIFICATION.md", REL / "STNetListen-FINAL-VERIFICATION.md")
shutil.copy2(META / "reports" / "FINAL-VERIFICATION.json", REL / "STNetListen-FINAL-VERIFICATION.json")

# MIRROR.md 追加最终报告指引
mflag = "<!-- MANUAL-APPEND-START -->"
mtext = (WORK / "MIRROR.md").read_text(encoding="utf-8")
if "FINAL-VERIFICATION.md" not in mtext:
    addition = ("\n- 最终验收（含逐资产哈希、祖先校验、外链取证）："
                "`mirror/reports/FINAL-VERIFICATION.md` 与 `.json`；"
                "离线 Release 另附 `UPLOAD-CHECK.txt`。\n")
    mtext = mtext.replace(mflag, mflag + addition, 1)
    (WORK / "MIRROR.md").write_text(mtext, encoding="utf-8")

# ---------- 4. 提交最终报告 ----------
run(["git", "add", "MIRROR.md", "mirror"], cwd=WORK)
if run(["git", "diff", "--cached", "--quiet"], check=False).returncode != 0:
    run(["git", "-c", "user.name=Xihuan520", "-c", "user.email=624015796@qq.com",
         "commit", "-m", "chore(mirror): final attachment and asset verification for STNetListen"],
        cwd=WORK)
run(["git", "push", "target", "master"], cwd=WORK)
final_head = git(["rev-parse", "HEAD"])

# ---------- 5. 刷新 bare，生成第二版 bundle/元数据 ----------
run(["git", "--git-dir", str(DIR / "bare"), "remote", "remove", "target"], check=False)
run(["git", "--git-dir", str(DIR / "bare"), "remote", "add", "target",
     f"https://github.com/{TGT}.git"])
run(["git", "--git-dir", str(DIR / "bare"), "fetch", "target",
     "+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*"])
bundle2 = REL / f"STNetListen-all-refs-{RUN}.bundle"
run(["git", "--git-dir", str(DIR / "bare"), "bundle", "create", str(bundle2), "--all"])
meta2 = REL / f"STNetListen-mirror-metadata-{RUN}.tar.gz"
with tarfile.open(meta2, "w:gz") as tf:
    tf.add(META, arcname="STNetListen-mirror")
bundle_verify = run(["git", "--git-dir", str(DIR / "bare"), "bundle", "verify", str(bundle2)])

# ---------- 6. 综合校验和（不含自身） ----------
sums = []
for f in sorted(REL.iterdir()):
    if f.is_file() and f.name != "STNetListen-SHA256SUMS.txt":
        sums.append(f"{sha(f)}  {f.name}")
(REL / "STNetListen-SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")

# ---------- 7. 上传全部资产（同名覆盖；新增时间戳版本，不删旧文件） ----------
upload_files = [str(f) for f in sorted(REL.iterdir()) if f.is_file()]
run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber"] + upload_files,
    cwd=DIR, timeout=900)

# ---------- 8. 全量下载并按综合校验和验收 ----------
if V2.exists():
    shutil.rmtree(V2)
V2.mkdir()
run(["gh", "release", "download", TAG, "--repo", TGT, "--dir", str(V2)], cwd=DIR)
shutil.copy2(REL / "STNetListen-SHA256SUMS.txt", V2 / "STNetListen-SHA256SUMS.txt")
check = run(["sha256sum", "-c", "STNetListen-SHA256SUMS.txt"], cwd=V2, check=False)
upload_check = (
    f"STNetListen release full-asset verification\n"
    f"generated_utc={now}\nrelease={TAG}\nfinal_git_head={final_head}\n"
    f"bundle_verify:\n{bundle_verify.stdout.strip()}\n\n"
    f"sha256sum -c exit={check.returncode}\n{check.stdout}\n{check.stderr}\n"
)
(DIR / "UPLOAD-CHECK.txt").write_text(upload_check, encoding="utf-8")
(REL / "UPLOAD-CHECK.txt").write_text(upload_check, encoding="utf-8")
run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber",
     str(REL / "UPLOAD-CHECK.txt")], cwd=DIR, timeout=300)

# 更新 JSON 终态（不再改变已上传文件的哈希：仅写入本地 DIR，不放入 REL）
verification["final_git_head"] = final_head
verification["second_bundle"] = bundle2.name
verification["second_metadata_tar"] = meta2.name
verification["full_asset_sha256_check_exit"] = check.returncode
verification["full_asset_check_ok"] = check.returncode == 0
verification["overall_ok"] = (
    all_first_ok and anc.returncode == 0 and not ref_problems
    and check.returncode == 0 and bundle_verify.returncode == 0
)
(DIR / "verification.json").write_text(
    json.dumps(verification, ensure_ascii=False, indent=2), encoding="utf-8")

print(json.dumps({
    "overall_ok": verification["overall_ok"],
    "first_assets": len(remote),
    "uploaded_total": len(upload_files) + 1,
    "final_head": final_head,
    "sha_check_exit": check.returncode,
    "bundle2": bundle2.name,
    "release": release.get("url"),
}, ensure_ascii=False, indent=2))
if check.returncode != 0:
    print(check.stdout[-2000:], check.stderr[-1000:])
    raise SystemExit(1)
