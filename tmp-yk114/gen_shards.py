#!/usr/bin/env python3
# Regenerate actress-remote shards from slim db. Format reverse-verified
# byte-identical against lyt18 shards (FNV-1a buckets, gzip mtime=0 level9).
import collections, gzip, hashlib, json, os, sqlite3, sys

def fnv(s):
    h = 2166136261
    for b in s.encode():
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return h

def gz_bytes(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    return gzip.compress(raw, compresslevel=9, mtime=0)

def main():
    db_path, out_dir, version = sys.argv[1], sys.argv[2], sys.argv[3]
    con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    videos = con.execute(
        "SELECT vod_id,title,pic_url,category,tags,stills FROM videos").fetchall()
    vmap = {v[0]: v for v in videos}
    va = con.execute("SELECT vod_id,cate_id FROM video_actress").fetchall()
    play = con.execute(
        "SELECT vod_id,play_url,play_from FROM video_play_urls").fetchall()
    actresses = con.execute(
        "SELECT cate_id,name,avatar FROM actresses").fetchall()
    con.close()

    name_map = {c: (n or c) for c, n, _a in actresses}
    work_act = collections.defaultdict(list)
    act_works = collections.defaultdict(list)
    for vod, cate in sorted(va):
        work_act[vod].append(name_map.get(cate, cate))
        act_works[cate].append(vod)
    work_play = collections.defaultdict(list)
    for vod, url, frm in sorted(play):
        work_play[vod].append([url, frm or ""])

    os.makedirs(out_dir + "/works", exist_ok=True)
    os.makedirs(out_dir + "/actress", exist_ok=True)
    manifest = {"format": "actress_remote_shards", "version": version,
                "counts": {"works": len(videos), "actresses": len(actresses),
                           "playUrls": len(play)}}
    cat_counts = collections.Counter(v[3] for v in videos)
    manifest["categories"] = [
        {"name": name or "", "count": cnt}
        for name, cnt in sorted(cat_counts.items(),
                                key=lambda kv: (-kv[1], kv[0] or ""))]

    def write(rel, obj, count):
        data = gz_bytes(obj)
        with open(os.path.join(out_dir, rel), "wb") as f:
            f.write(data)
        return {"file": rel, "sha256": hashlib.sha256(data).hexdigest(),
                "size": len(data), "count": count}

    roster = [[cate, name or "", avatar or "", len(act_works.get(cate, []))]
              for cate, name, avatar in sorted(actresses)]
    manifest["roster"] = write("roster.json.gz", roster, len(roster))

    work_shards = collections.defaultdict(list)
    for v in sorted(videos):
        vod = v[0]
        row = [vod, v[1] or "", v[2] or "", v[3] or "", v[4] or "",
               v[5] or "", "|".join(work_act.get(vod, [])),
               work_play.get(vod, [])]
        work_shards[fnv(vod) % 128].append(row)
    manifest["workShards"] = {
        str(i): write(f"works/{i}.json.gz", work_shards[i], len(work_shards[i]))
        for i in range(128)}

    def work_card(vod):
        v = vmap[vod]
        return [vod, v[1] or "", v[2] or "", v[3] or ""]

    act_shards = collections.defaultdict(dict)
    large = {}
    for cate, _name, _avatar in sorted(actresses):
        vods = sorted(act_works.get(cate, []), reverse=True)
        if not vods:
            continue
        if len(vods) > 5000:
            tag = hashlib.md5(cate.encode()).hexdigest()[:12]
            chunks = []
            for j in range(0, len(vods), 2000):
                part = vods[j:j + 2000]
                chunks.append(write(
                    f"actress/large-{tag}-{j // 2000}.json.gz",
                    [work_card(v) for v in part], len(part)))
            large[cate] = {"count": len(vods), "shards": chunks}
        else:
            act_shards[fnv(cate) % 64][cate] = [work_card(v) for v in vods]
    manifest["actressShards"] = {
        str(i): write(f"actress/{i}.json.gz", act_shards[i], len(act_shards[i]))
        for i in range(64)}
    manifest["actressLarge"] = large

    with open(out_dir + "/manifest.json", "w") as f:
        json.dump(manifest, f, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(manifest["counts"], ensure_ascii=False),
          "large", {k: v["count"] for k, v in large.items()})

if __name__ == "__main__":
    main()
