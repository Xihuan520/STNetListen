#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""逐资产幂等上传（502/超时退避）+ 全量下载 SHA256 验收 + 生成最终验收日志。"""
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

DIR = Path("/home/user/stnetlisten-mirror-20270101")
REL = DIR / "release-assets"
V2 = DIR / "verify-final"
TAG = "mirror-nightly-20261231"
TGT = "Xihuan520/STNetListen"


def run(cmd, check=True, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=check)


def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


files = sorted(f for f in REL.iterdir() if f.is_file())
upload_log = []
for f in files:
    last = ""
    for attempt in range(6):
        cp = run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber", str(f)],
                 check=False, timeout=600)
        if cp.returncode == 0:
            upload_log.append({"file": f.name, "ok": True, "attempts": attempt + 1})
            print(f"[upload ok] {f.name} (try {attempt+1})", flush=True)
            break
        last = (cp.stderr or cp.stdout or "").strip()[-300:]
        wait = 5 * (attempt + 1)
        print(f"[retry {attempt+1}] {f.name}: {last[:160]}; sleep {wait}s", flush=True)
        time.sleep(wait)
    else:
        upload_log.append({"file": f.name, "ok": False, "error": last})
        raise SystemExit(f"upload failed permanently: {f.name}: {last}")

# 重新全量下载
if V2.exists():
    shutil.rmtree(V2)
V2.mkdir()
run(["gh", "release", "download", TAG, "--repo", TGT, "--dir", str(V2)], timeout=900)
shutil.copy2(REL / "STNetListen-SHA256SUMS.txt", V2 / "STNetListen-SHA256SUMS.txt")
chk = run(["sha256sum", "-c", "STNetListen-SHA256SUMS.txt"], cwd=V2, check=False) \
    if False else None
cp = subprocess.run(["sha256sum", "-c", "STNetListen-SHA256SUMS.txt"], cwd=V2,
                    capture_output=True, text=True)
print(cp.stdout[-3000:])
if cp.returncode != 0:
    print(cp.stderr[-2000:])
    raise SystemExit("sha256 verification failed")

head = run(["git", "-C", str(DIR / "work"), "rev-parse", "HEAD"]).stdout.strip()
bundle = sorted(REL.glob("STNetListen-all-refs-*.bundle"))[-1]
bv = subprocess.run(["git", "--git-dir", str(DIR / "bare"), "bundle", "verify", str(bundle)],
                    capture_output=True, text=True)
now = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
check_txt = f"""STNetListen final release verification (retry pass)
generated_utc={dt.datetime.now(dt.timezone.utc).isoformat()}
release=https://github.com/{TGT}/releases/tag/{TAG}
final_git_head={head}
latest_bundle={bundle.name}

bundle verify exit={bv.returncode}
{bv.stdout.strip()}

full asset sha256sum -c exit={cp.returncode}
{cp.stdout}
"""
out = REL / f"UPLOAD-CHECK-{now}-final.txt"
out.write_text(check_txt, encoding="utf-8")
(DIR / "UPLOAD-CHECK-FINAL.txt").write_text(check_txt, encoding="utf-8")
run(["gh", "release", "upload", TAG, "--repo", TGT, "--clobber", str(out)], timeout=300)

release = json.loads(run(["gh", "release", "view", TAG, "--repo", TGT,
                          "--json", "assets"]).stdout)
print(json.dumps({
    "uploaded_files": len(files),
    "remote_assets": len(release["assets"]),
    "sha_check": cp.returncode,
    "bundle_exit": bv.returncode,
    "final_head": head,
    "check_file": out.name,
}, ensure_ascii=False, indent=2))
