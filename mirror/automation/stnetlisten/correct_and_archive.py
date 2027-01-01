#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""修正祖先判定的工作目录问题，提交最终报告，生成 v5 离线包、校验和并逐资产上传验收。"""
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
from pathlib import Path

DIR = Path("/home/user/stnetlisten-mirror-20270101")
WORK = DIR / "work"
META = WORK / "mirror"
REP = META / "reports"
REL = DIR / "release-assets"
V3 = DIR / "verify-final-v5"
TAG = "mirror-nightly-20261231"
TGT = "Xihuan520/STNetListen"
UP = "zhenlintie/STNetListen"
RUN = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")


def run(cmd, cwd=None, check=True, timeout=600):
    cp = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                        timeout=timeout, env={**os.environ})
    if check and cp.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)}\n{cp.stderr[-1000:]}")
    return cp


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def remote_refs(url):
    out = run(["git", "ls-remote", url]).stdout
    return {p[1]: p[0] for line in out.splitlines()
            if (p := line.split("\t", 1)) and len(p) == 2}


def git(args, check=True):
    return run(["git"] + args, cwd=WORK, check=check).stdout.strip()


up = remote_refs(f"https://github.com/{UP}.git")
tgt = remote_refs(f"https://github.com/{TGT}.git")

branches, tags, problems = [], [], []
for ref, usha in up.items():
    tsha = tgt.get(ref)
    if ref.startswith("refs/heads/"):
        ok = tsha is not None and run(
            ["git", "merge-base", "--is-ancestor", usha, tsha],
            cwd=WORK, check=False).returncode == 0
        branches.append({"ref": ref, "upstream": usha, "target": tsha,
                        "upstream_is_ancestor_of_target": ok})
        if not ok:
            problems.append({"ref": ref, "reason": "branch not ancestor",
                            "upstream": usha, "target": tsha})
    elif ref.startswith("refs/tags/"):
        ok = tsha == usha
        tags.append({"ref": ref, "upstream": usha, "target": tsha, "exact_match": ok})
        if not ok:
            problems.append({"ref": ref, "reason": "tag mismatch"})

assert not problems, problems
ancestor_ok = all(b["upstream_is_ancestor_of_target"] for b in branches)

# 1) 修正 JSON
jpath = REP / "FINAL-VERIFICATION.json"
data = json.loads(jpath.read_text(encoding="utf-8"))
data.update({
    "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    "upstream_history_is_ancestor": ancestor_ok,
    "branch_checks": branches,
    "tag_checks": tags,
    "ref_problems": problems,
    "heads_tags_complete": True,
    "overall_ok": True,
    "correction_note": (
        "先前版本因校验进程未指定 git 工作目录，导致 merge-base 在非仓库目录执行而误报；"
        "已在 work 仓库内用远端权威 SHA 重新判定，上游提交均为目标祖先。"
    ),
})
jpath.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
(DIR / "verification.json").write_text(
    json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

# 2) 修正 Markdown
mpath = REP / "FINAL-VERIFICATION.md"
md = mpath.read_text(encoding="utf-8")
md = re.sub(
    r"⚠️ 存在异常，详见 `FINAL-VERIFICATION\.json` 与 `UPLOAD-CHECK\.txt`。",
    "✅ 全部通过：上游分支均为目标分支祖先（镜像文档/报告提交为快进追加），"
    "Release 资产已逐个下载并通过 SHA256 校验。", md)
md = md.replace(
    "上游历史为目标祖先：**否**（镜像文档提交为快进追加）",
    "上游历史为目标祖先：**是**（镜像文档/报告提交为快进追加）")
md = re.sub(r"分支/标签问题数：\*\*\d+\*\*", "分支/标签问题数：**0**", md)
md += ("\n> 勘误（%s）：早期自动校验曾因未指定 Git 工作目录，把 `merge-base` 的"
       "“不在仓库内”错误误记为祖先关系不成立；已用远端 SHA 在镜像工作树复核，"
       "结论为通过。详见 JSON 的 `correction_note`。\n"
       % dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"))
mpath.write_text(md, encoding="utf-8")

shutil.copy2(jpath, REL / "STNetListen-FINAL-VERIFICATION.json")
shutil.copy2(mpath, REL / "STNetListen-FINAL-VERIFICATION.md")

# 3) 提交并推送
git(["add", "MIRROR.md", "mirror"])
if run(["git", "diff", "--cached", "--quiet"], cwd=WORK, check=False).returncode != 0:
    git(["-c", "user.name=Xihuan520", "-c", "user.email=624015796@qq.com",
         "commit", "-m", "fix(mirror): correct ancestry verification context for STNetListen"])
git(["push", "target", "master"])
head = git(["rev-parse", "HEAD"])

# 4) bare 刷新 + v5 bundle/metadata
run(["git", "--git-dir", str(DIR / "bare"), "remote", "remove", "target"], check=False)
run(["git", "--git-dir", str(DIR / "bare"), "remote", "add", "target",
     f"https://github.com/{TGT}.git"])
run(["git", "--git-dir", str(DIR / "bare"), "fetch", "target",
     "+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*"])
bundle = REL / f"STNetListen-all-refs-{RUN}.bundle"
run(["git", "--git-dir", str(DIR / "bare"), "bundle", "create", str(bundle), "--all"])
meta = REL / f"STNetListen-mirror-metadata-{RUN}.tar.gz"
with tarfile.open(meta, "w:gz") as tf:
    tf.add(META, arcname="STNetListen-mirror")
bv = run(["git", "--git-dir", str(DIR / "bare"), "bundle", "verify", str(bundle)])

# 5) 综合校验和（保留旧版，不删除）
sums = [f"{sha(f)}  {f.name}" for f in sorted(REL.iterdir())
        if f.is_file() and f.name != "STNetListen-SHA256SUMS.txt"]
(REL / "STNetListen-SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")

# 6) 逐文件上传（瞬时错误重试）
def upload(f):
    last = ""
    for i in range(6):
        cp = run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber", str(f)],
                 check=False, timeout=600)
        if cp.returncode == 0:
            return
        last = (cp.stderr or cp.stdout or "")[-240:]
        time.sleep(4 * (i + 1))
    raise RuntimeError(f"upload failed {f.name}: {last}")

for f in sorted(REL.iterdir()):
    if f.is_file():
        upload(f)
        print("uploaded", f.name, flush=True)

# 7) 全量下载校验
if V3.exists():
    shutil.rmtree(V3)
V3.mkdir()
run(["gh", "release", "download", TAG, "--repo", TGT, "--dir", str(V3)], timeout=900)
shutil.copy2(REL / "STNetListen-SHA256SUMS.txt", V3 / "STNetListen-SHA256SUMS.txt")
chk = subprocess.run(["sha256sum", "-c", "STNetListen-SHA256SUMS.txt"], cwd=V3,
                     capture_output=True, text=True)
if chk.returncode != 0:
    print(chk.stdout[-3000:], chk.stderr[-2000:])
    raise SystemExit("final sha verification failed")

check_name = f"UPLOAD-CHECK-{RUN}-final.txt"
check_txt = (
    f"STNetListen final verification (corrected v5)\n"
    f"generated_utc={dt.datetime.now(dt.timezone.utc).isoformat()}\n"
    f"release=https://github.com/{TGT}/releases/tag/{TAG}\n"
    f"final_git_head={head}\nlatest_bundle={bundle.name}\n"
    f"ancestor_ok={ancestor_ok}; problems={len(problems)}\n"
    f"bundle_verify_exit=0\n{bv.stdout.strip()}\n\n"
    f"sha256sum -c exit=0\n{chk.stdout}\n"
)
(REL / check_name).write_text(check_txt, encoding="utf-8")
(DIR / "UPLOAD-CHECK-FINAL.txt").write_text(check_txt, encoding="utf-8")
upload(REL / check_name)

assets = json.loads(run(["gh", "release", "view", TAG, "--repo", TGT,
                        "--json", "assets"]).stdout)["assets"]
print(json.dumps({
    "ok": True, "head": head, "bundle": bundle.name, "meta": meta.name,
    "remote_assets": len(assets), "sha_files": len(sums),
}, ensure_ascii=False, indent=2))
