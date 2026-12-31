#!/usr/bin/env python3
# Runs inside GitHub Actions: download yk159 exe asset, regenerate shards,
# update index.json, commit+push. Avoids uploading 128 shard blobs locally.
import gzip, hashlib, json, os, subprocess, sys

VER = "20270101slim3lyt18mdqsurendedupnamemergemissav5yk159"
OLD = "20261231slim3lyt18mdqsurendedupnamemergemissav5yk157"
EXE_SHA = "5167ce73cc5edc388bcf44750acfaa81ad78d41a7f8b81b6b7b3a52c1681960c"
EXE_SIZE = 148410592
COUNTS = {"works": 735961, "actresses": 42634, "playUrls": 1028358}

def run(*a, **kw):
    print("+", " ".join(a), flush=True)
    return subprocess.run(a, check=True, **kw)

run("gh", "release", "download", f"actress-db-{VER}", "-p", "actress_db.exe",
    "-D", "/tmp/yk159", "--clobber")
data = open("/tmp/yk159/actress_db.exe", "rb").read()
assert len(data) == EXE_SIZE and hashlib.sha256(data).hexdigest() == EXE_SHA
hlen = int.from_bytes(data[6:10], "little")
hdr = json.loads(data[10:10 + hlen])
assert hdr["version"] == VER, hdr["version"]
p = hdr["payloads"][0]
pay = data[p["offset"]:p["offset"] + p["length"]]
assert hashlib.sha256(pay).hexdigest() == p["sha256"]
open("/tmp/yk159/db.db", "wb").write(gzip.decompress(pay))

run(sys.executable, "tmp-yk159/gen_shards.py", "/tmp/yk159/db.db",
    "actress-remote", VER)
man = json.load(open("actress-remote/manifest.json"))
assert man["version"] == VER and man["counts"] == COUNTS, man

idx_raw = open("index.json").read()
idx = json.loads(idx_raw)
entry = [x for x in idx["plugins"]
         if x.get("pluginId") == "com.fanren.plugin.data.actress_db"][0]
print("index current", entry["version"], entry["size"], flush=True)
if entry["version"] == OLD:
    assert idx_raw.count(OLD) == 2
    assert idx_raw.count(entry["sha256"]) == 1
    new = idx_raw.replace(OLD, VER).replace(entry["sha256"], EXE_SHA)
    old_size = f'"size": {entry["size"]}'
    assert new.count(old_size) == 1
    new = new.replace(old_size, f'"size": {EXE_SIZE}')
    chk = [x for x in json.loads(new)["plugins"]
           if x.get("pluginId") == "com.fanren.plugin.data.actress_db"][0]
    assert chk["version"] == VER and chk["sha256"] == EXE_SHA \
        and chk["size"] == EXE_SIZE
    assert len(json.loads(new)["plugins"]) == len(idx["plugins"])
    open("index.json", "w").write(new)
elif entry["version"] != VER:
    raise SystemExit(f"unexpected index version {entry['version']}")

run("git", "config", "user.name", "hongmeng-publish")
run("git", "config", "user.email", "publish@localhost")
run("git", "add", "index.json", "actress-remote")
run("git", "rm", "-r", "--cached", "--ignore-unmatch",
    "tmp-yk159", ".github/workflows/yk159-shards.yml")
# also remove from worktree so add -A below does not re-add
run("rm", "-rf", "tmp-yk159", ".github/workflows/yk159-shards.yml")
run("git", "add", "-A", "index.json", "actress-remote")
st = subprocess.run(["git", "status", "--porcelain"],
                    capture_output=True, text=True).stdout
print(st[:2000], flush=True)
if not st.strip():
    print("nothing to commit, already published")
    raise SystemExit(0)
run("git", "commit", "-m",
    "女优库yk159上架(8k快照0139增量:新增作品457、8k影库线路2454,只合8k;"
    "作品735961女优42634播放链接1028358,index与actress-remote分片同批)")
for i in range(10):
    r = subprocess.run(["git", "push", "origin", "HEAD:main"])
    if r.returncode == 0:
        print("PUSH_OK")
        break
    print("push raced, rebase retry", i, flush=True)
    run("git", "fetch", "origin", "main")
    run("git", "rebase", "origin/main")
else:
    raise SystemExit("push failed")
print("ACTIONS_PUBLISH_OK")
