# -*- coding: utf-8 -*-
"""房间化知识库自检：只按库的契约定真伪，不依赖建库脚本。

契约（与 kb-reader / guide-to-kb 一致）：
 - 总索引 index_total.json 登记房间；lib/<房间>/ 一房一目录
 - 房间索引 index_GXX.json：semantic_elements[] 含 id/element/type/slice_ids/anchor/src_stamp
 - src_stamp 恒为本房：GXX:SXXX:SE-XXX，且必须落在该元素的主片（slice_ids[0]）里
 - 切片首行是 [来源]，片内埋 [src:...]；跨片元素的续片可以不再埋戳
 - 每片都必须被至少一个元素引用（无孤儿片）

查九件事：
 1 rooms 与 lib 目录一一对应      2 room_id 与目录名一致
 3 元素引用的切片存在              4 无孤儿切片
 5 src_stamp 格式/归属/落位/唯一    6 元素数与切片数与总索引登记对得上
 7 探针引用的元素与切片存在        8 切片首行有 [来源]
 9 元素 anchor 落在主片里

用法：python verify_lib.py [lib 目录]（默认取本文件上一级的 library/）
退出码：0 全过；1 有 ERROR
"""
import json, os, re, sys

here = os.path.dirname(os.path.abspath(__file__))
lib = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(here), "library")
err, warn = [], []


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def txt(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


total_p = os.path.join(lib, "index_total.json")
if not os.path.exists(total_p):
    print("ERROR 没有总索引：", total_p)
    sys.exit(1)
total = load(total_p)
dirs = sorted(d for d in os.listdir(lib) if os.path.isdir(os.path.join(lib, d)))
rooms = total.get("rooms", [])
ids = [r["room_id"] for r in rooms]
STAMP = re.compile(r"\[src:([^\]]+)\]")
STAMP_FMT = re.compile(r"^(G\d{2}):S(\d{3}):(SE-\d{3})$")

print("库：%s  (library_id=%s)" % (lib, total.get("library_id")))
for r in rooms:
    rid = r["room_id"]
    rd = os.path.join(lib, rid)
    if rid not in dirs:
        err.append("总索引登记了 %s，但 lib 下没有该房间目录" % rid)
        continue
    ip = os.path.join(rd, "index_%s.json" % rid)
    if not os.path.exists(ip):
        err.append("%s 缺 index_%s.json" % (rid, rid))
        continue
    idx = load(ip)
    if idx.get("room_id") != rid:
        err.append("%s 索引 room_id 写成 %s" % (rid, idx.get("room_id")))
    els = idx.get("semantic_elements", [])
    sd = os.path.join(rd, "slices")
    files = sorted(os.listdir(sd)) if os.path.isdir(sd) else []
    body = {f: txt(os.path.join(sd, f)) for f in files}

    used, stamp_owner = set(), {}
    for e in els:
        sid, eid = e.get("id"), e.get("element")
        for s in e.get("slice_ids", []):
            used.add(s)
            if s not in files:
                err.append("%s 元素 %s 引用的切片不存在：%s" % (rid, sid, s))
        st = e.get("src_stamp", "")
        m = STAMP_FMT.match(st)
        if not m:
            err.append("%s 元素 %s 的 src_stamp 不合格式：%r" % (rid, sid, st))
        else:
            if m.group(1) != rid:
                err.append("%s 元素 %s 的 src_stamp 指向别的房：%s" % (rid, sid, st))
            if m.group(3) != sid:
                err.append("%s 元素 %s 的 src_stamp 元素号不符：%s" % (rid, sid, st))
            main = (e.get("slice_ids") or [None])[0]
            if main in body and ("[src:%s]" % st) not in body[main]:
                err.append("%s 元素 %s 的戳没落在主片 %s" % (rid, sid, main))
        if st in stamp_owner:
            err.append("戳重复声明：%s 同时属于 %s 与 %s" % (st, stamp_owner[st], sid))
        stamp_owner[st] = sid
        main = (e.get("slice_ids") or [None])[0]
        anchor = (e.get("anchor") or "").strip()
        if main in body and anchor and anchor not in body[main]:
            err.append("%s 元素 %s 的 anchor 不在主片 %s 里" % (rid, sid, main))

    for f in files:
        t = body[f]
        if "[来源]" not in t.split("\n")[0]:
            err.append("%s/%s 首行不是 [来源] 行" % (rid, f))
        for s in STAMP.findall(t):
            base = s.rsplit(":", 1)[0]           # GXX:SXXX
            if not base.startswith(rid + ":"):
                err.append("%s/%s 里出现别房的戳：%s" % (rid, f, s))

    orphan = [f for f in files if f not in used]
    if orphan:
        err.append("%s 有 %d 片没被任何元素引用：%s" % (rid, len(orphan), ", ".join(orphan[:5])))

    if r.get("element_count") not in (None, len(els)):
        err.append("%s 总索引写元素 %s，实际 %d" % (rid, r.get("element_count"), len(els)))

    pp = os.path.join(rd, "recall_probes.json")
    nprobe = 0
    if not os.path.exists(pp):
        warn.append("%s 没有 recall_probes.json（未派生探针）" % rid)
    else:
        pr = load(pp)
        probes = pr.get("probes", pr if isinstance(pr, list) else [])
        nprobe = len(probes)
        eids = {e.get("id") for e in els}
        for q in probes:
            refs = q.get("element_ids") or q.get("required_elements") or []
            for eid in refs:
                if eid not in eids:
                    err.append("%s 探针 %s 指向不存在的元素 %s" % (rid, q.get("probe_id"), eid))
            for s in q.get("slice_ids", []):
                if s not in files:
                    err.append("%s 探针 %s 指向不存在的切片 %s" % (rid, q.get("probe_id"), s))

    print("  %s  %-30s 元素 %2d  切片 %2d  戳 %2d  探针 %3d  %s"
          % (rid, (idx.get("guide") or {}).get("name", "")[:30], len(els), len(files),
             len(stamp_owner), nprobe, r.get("status", "")))

extra = [d for d in dirs if d not in ids]
if extra:
    err.append("lib 下有未登记目录：%s" % ", ".join(extra))

print("")
for w in warn:
    print("WARN ", w)
for e in err:
    print("ERROR", e)
print("\n结论：%d ERROR / %d WARN" % (len(err), len(warn)))
sys.exit(1 if err else 0)
