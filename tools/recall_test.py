#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recall_test.py — 召回率命中测试（kb-recall-tester v7，纯 Python 无 jieba）

对每个探针用 BM25（CJK bigram）在库全部切片上检索，判目标切片是否 Top-K。
指标：Hit@1、MRR、Hit@K（K=--top）；随机基线 N/K；冷题子集 ≥1成 单独统计；
拒答率：distractor 题（库中无答案），阈值按对齐题目标切片分的中位校准。

用法:
  recall_test.py --probes <recall_probes.json> --lib <lib目录> [--top 5]
  --lib 指向含 index_total.json 的库根（其下有 GXX/index_GXX.json + GXX/slices/*.md）
"""
import argparse, json, os, re, sys, math
from collections import Counter

SRC_LINE_RE = re.compile(r"^\[来源\].*$")
SRC_STAMP_RE = re.compile(r"\[src:.*?\]")

def read(p):
    with open(p, "r", encoding="utf-8") as f: return f.read()

def norm(s):
    return re.sub(r"\s+", "", s)

def strip_meta(s):
    """剥[来源]首行 + 片内[src:…]戳，返回检索正文。"""
    lines = [l for l in s.split("\n") if not SRC_LINE_RE.match(l)]
    body = "\n".join(lines)
    body = SRC_STAMP_RE.sub("", body)
    return body

def tokenize(text):
    """纯 Python CJK bigram：连续汉字按相邻两字 bigram（单字退化单字）；连续 ascii 词按词。"""
    toks = []
    # 汉字块
    for block in re.findall(r"[\u4e00-\u9fff]+", text):
        b = block
        if len(b) >= 2:
            toks.extend(b[i:i+2] for i in range(len(b)-1))
        else:
            toks.append(b)
    # ascii 词块
    for w in re.findall(r"[A-Za-z0-9_]+", text):
        w = w.lower()
        toks.append(w)
    return toks

def build_bm25(docs):
    """docs: list[str]（每切片检索正文）。返回 (tokenizer应用后的词频列表, idf, avgdl, doc_len)"""
    tf_list, df, dl = [], Counter(), []
    total = 0.0
    for d in docs:
        toks = tokenize(d)
        c = Counter(toks)
        tf_list.append(c)
        for t in c: df[t] += 1
        dl.append(len(toks)); total += len(toks)
    N = len(docs)
    avgdl = total / N if N else 1.0
    idf = {t: math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5)) for t in df}
    return tf_list, idf, avgdl, dl, N

def score(q_toks, tf_c, idf, dl, avgdl, k1=1.5, b=0.75):
    s = 0.0
    for t in set(q_toks):
        if t in idf:
            f = tf_c.get(t, 0)
            s += idf[t] * (f * (k1+1)) / (f + k1 * (1 - b + b * dl / avgdl))
    return s

def load_lib_slices(lib):
    """返回 {room_id: {"guide":..., "slices": {文件名: 检索正文}}}；全部切片语料。"""
    idx_total = json.loads(read(os.path.join(lib, "index_total.json")))
    rooms = {}
    all_slice_files = []  # (room_id, filename)
    for r in idx_total.get("rooms", []):
        rid = r["room_id"]
        sidx = os.path.join(lib, rid, "index_" + rid + ".json")
        sdir = os.path.join(lib, rid, "slices")
        if not os.path.isdir(sdir):
            continue
        slices = {}
        for fn in sorted(os.listdir(sdir)):
            if fn.endswith(".md"):
                p = os.path.join(sdir, fn)
                body = strip_meta(read(p))
                slices[fn] = body
                all_slice_files.append((rid, fn))
        rooms[rid] = {"guide": r.get("guide", ""), "slices": slices}
    # 全库语料（去重同名）
    docs = [slices[f] for rid, f in all_slice_files if f in rooms[rid]["slices"]]
    return rooms, all_slice_files, docs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", required=True)
    ap.add_argument("--lib", required=True)
    ap.add_argument("--top", type=int, default=5)
    a = ap.parse_args()

    probes = json.loads(read(a.probes))
    probe_list = probes["probes"] if isinstance(probes, dict) else probes
    rooms, all_slice_files, docs = load_lib_slices(a.lib)
    tf_list, idf, avgdl, dl, N = build_bm25(docs)
    K = a.top
    if N == 0:
        print(json.dumps({"error": "no slices in lib"}, ensure_ascii=False, indent=2)); sys.exit(1)

    # 切片 -> BM25 分数（每次查询全库打分）
    def rank(query):
        qt = tokenize(query)
        scored = [score(qt, tf_list[i], idf, dl[i], avgdl) for i in range(N)]
        order = sorted(range(N), key=lambda i: scored[i], reverse=True)
        return order, scored

    # 命中判定
    results, hit1, hitk, mrrs = [], 0, 0, []
    cold_hitk, cold_n = 0, 0
    dist_max_scores = []
    align_target_scores = []

    for p in probe_list:
        q = p["recall_q"]; qt = p["q_type"]
        rid = None
        # 探针 guide -> room
        for r, info in rooms.items():
            if info["guide"] == p.get("guide", "") or info["guide"].startswith(p.get("guide","")[:6]):
                rid = r; break
        targets = [s for s in p.get("slice_ids", []) if rid and s in rooms.get(rid, {}).get("slices", {})]
        order, scored = rank(q)

        if qt == "distractor":
            dist_max_scores.append(max(scored))
            results.append({"probe_id": p["probe_id"], "q_type": qt, "hit@K": None,
                            "max_score": round(max(scored), 4), "note": "无目标切片，测拒答"})
            continue

        # 目标切片排名（取 best rank / worst rank 两种）
        ranks = {}
        for pos, slice_idx in enumerate(order):
            f = all_slice_files[slice_idx][1]
            r = all_slice_files[slice_idx][0]
            if f in targets and r == rid:
                ranks[f] = pos + 1  # 1-based
        if not targets:
            results.append({"probe_id": p["probe_id"], "q_type": qt, "hit@K": None,
                            "note": "探针目标切片在库中不存在（孤儿）", "required": p.get("required_elements")})
            continue

        # 单目标（alignment/cold）用 best rank；多目标（multi）用 worst rank（须全拿到）
        if qt == "multi":
            mr = max(ranks.values()) if ranks else None
            hk = all(f in ranks and ranks[f] <= K for f in targets) if ranks else False
        else:
            mr = min(ranks.values()) if ranks else None
            hk = (mr is not None and mr <= K)
        h1 = (mr == 1)
        if mr is not None:
            mrrs.append(1.0 / mr)
            align_target_scores.append(scored[order[mr-1]])
        if h1 and qt in ("alignment", "cold"): hit1 += 1
        if hk:
            hitk += 1
            if qt == "cold": cold_hitk += 1
        if qt == "cold": cold_n += 1

        results.append({"probe_id": p["probe_id"], "q_type": qt, "target_slices": targets,
                        "best_rank": mr, "hit@1": h1, "hit@K": hk,
                        "target_scores": [round(scored[order[ranks[f]-1]], 4) for f in ranks]})

    n_align = sum(1 for p in probe_list if p["q_type"] in ("alignment", "cold", "multi"))
    n_q1 = sum(1 for p in probe_list if p["q_type"] in ("alignment", "cold"))
    n_cold = cold_n
    n_multi = sum(1 for p in probe_list if p["q_type"] == "multi")
    n_dist = sum(1 for p in probe_list if p["q_type"] == "distractor")

    hk_denom = n_align
    hitk_rate = (hitk / hk_denom) if hk_denom else None
    hit1_rate = (hit1 / n_q1) if n_q1 else None
    mrr = (sum(mrrs) / len(mrrs)) if mrrs else None

    # 随机基线
    base_h1 = 1.0 / N
    base_hk = min(K, N) / N if N else None

    # 拒答校准：阈值 = 对齐题目标切片 BM25 分的中位
    refuse_threshold = None
    refuse_rate = None
    if align_target_scores and dist_max_scores:
        align_sorted = sorted(align_target_scores)
        refuse_threshold = align_sorted[len(align_sorted)//2]
        refuse_rate = sum(1 for s in dist_max_scores if s < refuse_threshold) / len(dist_max_scores)

    report = {
        "lib": a.lib, "probes_total": len(probe_list), "slices_total": N, "K": K,
        "q_type_dist": dict(Counter(p["q_type"] for p in probe_list)),
        "metrics": {
            "Hit@1": round(hit1_rate, 4) if hit1_rate is not None else None,
            "MRR": round(mrr, 4) if mrr is not None else None,
            "Hit@K": round(hitk_rate, 4) if hitk_rate is not None else None,
            "n_single_target": n_q1, "n_cold": n_cold, "n_multi": n_multi, "n_distractor": n_dist,
            "cold_Hit@K": round(cold_hitk / cold_n, 4) if cold_n else None,
            "random_baseline_Hit@1": round(base_h1, 4),
            "random_baseline_Hit@K": round(base_hk, 4) if base_hk else None,
        },
        "refusal": {
            "calibrate_threshold": round(refuse_threshold, 4) if refuse_threshold is not None else None,
            "distractor_refuse_rate": round(refuse_rate, 4) if refuse_rate is not None else None,
            "calibration_note": "阈值=对齐题目标切片BM25分中位；distractor最高分低于阈值→应拒答",
        },
        "details": results,
        "scope_note": "multi题Hit@K=全部目标切片∈Top-K；MRR=最差目标切片排名倒数(须全拿到)；检索正文已剥[来源]行与[src:]戳",
    }
    out = a.probes.replace(".json", "_recall_report.json")
    json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    m = report["metrics"]
    print(json.dumps({"lib": a.lib, "slices": N, "probes": len(probe_list), "K": K,
                      "Hit@1": m["Hit@1"], "MRR": m["MRR"], "Hit@K": m["Hit@K"],
                      "cold_Hit@K": m["cold_Hit@K"],
                      "random_Hit@1": m["random_baseline_Hit@1"], "random_Hit@K": m["random_baseline_Hit@K"],
                      "refusal_rate": report["refusal"]["distractor_refuse_rate"],
                      "report_file": out}, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
