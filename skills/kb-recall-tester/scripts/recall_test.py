#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""recall_test.py — 知识库质检（v7：命中 + 随机基线 + 拒答率）

吃 guide-to-kb 派生的探针 recall_probes.json + 房间切片，做检索召回度量：
  - Hit@1 / MRR、随机基线 N/K、K=Top-5
  - 冷题子集（q_type=cold）单独统计
  - 拒答率（distractor 探针，全库作用域 + 阈值校准）
纯 Python BM25（CJK bigram tokenizer，无 jieba 依赖）。
用法:
  recall_test.py run --probes <recall_probes.json> --lib <库目录> [--top 5] [--report <json>]
"""
import argparse, json, math, os, re, sys

STOP = set("的了吗呢什么怎么如何是否可以应该需要这个那个请问一下哪些哪种给我是你在要就都吧")
SRC_LINE_RE = re.compile(r"^\[来源\].*$")
TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]")

def tokenize(s):
    s = "".join(TOKEN_RE.findall(s))
    if len(s) < 2: return [s] if s else []
    toks = []
    for i in range(len(s) - 1):
        bi = s[i:i+2]
        if bi not in STOP: toks.append(bi)
    return toks

def load_json(p):
    with open(p, "r", encoding="utf-8") as f: return json.load(f)

def collect_docs(lib):
    """收集 (room, slicefile, text)。"""
    docs = []
    for room in sorted(d for d in os.listdir(lib) if re.match(r"^G\d{2,}$", d)):
        sd = os.path.join(lib, room, "slices")
        if not os.path.isdir(sd): continue
        for f in sorted(os.listdir(sd)):
            if not f.endswith(".md"): continue
            text = open(os.path.join(sd, f), encoding="utf-8").read()
            text = "\n".join(l for l in text.split("\n") if not SRC_LINE_RE.match(l))
            docs.append({"room": room, "slice": f, "text": text})
    return docs

class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = docs
        self.N = len(docs)
        self.avgdl = sum(len(tokenize(d["text"])) for d in docs) / max(1, self.N)
        self.df = {}
        for d in docs:
            for t in set(tokenize(d["text"])):
                self.df[t] = self.df.get(t, 0) + 1
    def score(self, q):
        qtoks = tokenize(q)
        scores = []
        for d in self.docs:
            t = tokenize(d["text"])
            dl = len(t)
            tf = {x: t.count(x) for x in set(t)}
            s = 0.0
            for qd in set(qtoks):
                if qd in tf:
                    idf = math.log((self.N - self.df.get(qd, 0) + 0.5) / (self.df.get(qd, 0) + 0.5) + 1)
                    num = tf[qd] * (self.k1 + 1)
                    den = tf[qd] + self.k1 * (1 - self.b + self.b * dl / max(1, self.avgdl))
                    s += idf * num / max(den, 1e-9)
            scores.append(s)
        return scores

def rank_slices(bm25, q):
    sc = bm25.score(q)
    order = sorted(range(len(bm25.docs)), key=lambda i: -sc[i])
    return [(bm25.docs[i], sc[i]) for i in order]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probes", required=True)
    ap.add_argument("--lib", required=True)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--report", default=None)
    ap.add_argument("--reject-threshold", type=float, default=None, help="拒答阈值（Top-1 得分），缺省按中位校准")
    a = ap.parse_args()

    probes = load_json(a.probes)
    docs = collect_docs(a.lib)
    if not docs:
        print(json.dumps({"ok": False, "error": "库无切片"})); sys.exit(1)
    bm25 = BM25(docs)

    aligned, cold, multi, distractor = [], [], [], []
    for p in probes:
        tp = p.get("q_type")
        q = p.get("recall_q") or p.get("cold_q") or ""
        if not q: continue
        entry = {"probe_id": p.get("probe_id"), "q": q, "slices": p.get("slice_ids", []),
                 "guide": p.get("guide"), "q_type": tp}
        if tp == "cold": cold.append(entry)
        elif tp == "distractor": distractor.append(entry)
        elif tp == "multi_slice": multi.append(entry)
        else: aligned.append(entry)

    def evaluate(entries, label):
        hit1 = hitk = mrr = n = 0
        misses = []
        for e in entries:
            order = rank_slices(bm25, e["q"])
            targets = set(e["slices"])
            n += 1
            ranks = [i for i, (d, s) in enumerate(order) if d["slice"] in targets]
            if ranks:
                r = min(ranks)
                if r == 0: hit1 += 1
                if r < a.top: hitk += 1
                mrr += 1.0 / (r + 1)
            else:
                misses.append({"probe": e["probe_id"], "q": e["q"],
                               "top1_slice": (order[0][0]["slice"] if order else None)})
        return {"label": label, "n": n,
                "hit1": hit1 / n if n else 0, "hitk": hitk / n if n else 0,
                "mrr": mrr / n if n else 0, "misses": misses[:10]}

    K = a.top
    baseline = {"label": "随机基线", "docs": len(docs), "K": K,
                "random_hitk_expect": K / max(1, len(docs)),
                "random_hit1_expect": 1.0 / max(1, len(docs))}

    res = {
        "ok": True, "library_docs": len(docs), "top": K,
        "aligned": evaluate(aligned, "对齐题"),
        "cold": evaluate(cold, "冷题子集（≥1成）"),
        "multi": evaluate(multi, "多片段题"),
        "baseline": baseline,
        "distractor_total": len(distractor),
    }
    if distractor:
        scores = [rank_slices(bm25, e["q"])[0][1] for e in distractor]
        thr = a.reject_threshold if a.reject_threshold is not None else sorted(scores)[len(scores)//2]
        rejected = sum(1 for s in scores if s < thr)
        res["reject"] = {"threshold": round(thr, 4), "rejected": rejected,
                         "reject_rate": rejected / len(distractor), "total": len(distractor)}

    out = json.dumps(res, ensure_ascii=False, indent=2)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as f: f.write(out)
    print(out)
    sys.exit(0)

if __name__ == "__main__":
    main()
