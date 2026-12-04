#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G01 探针派生：从索引生成 recall_probes.json（kb-recall-tester 消费）。
q_type: alignment(每元素对齐题) / cold(冷题≥1成) / multi(多片段题) / distractor(干扰题)
"""
import json, io, sys, hashlib, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORK = r"<你的工作目录>\胚胎植入前遗传咨询共识"
IDX = os.path.join(WORK, "lib", "G01", "index_G01.json")
SLICES = os.path.join(WORK, "lib", "G01", "slices")
OUT = os.path.join(WORK, "lib", "G01", "recall_probes.json")

idx = json.load(open(IDX, encoding="utf-8"))
els = idx["semantic_elements"]

def slice_hash(sname):
    p = os.path.join(SLICES, sname)
    try:
        return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
    except FileNotFoundError:
        return ""

def mk(probe_id, q_type, recall_q, element_ids, anchor=None, slice_ids=None):
    return {
        "probe_id": probe_id,
        "guide": idx["guide"]["name"],
        "q_type": q_type,
        "recall_q": recall_q,
        "required_elements": element_ids,
        "slice_ids": slice_ids or [],
        "anchor": anchor or "",
        "content_hash": slice_hash(slice_ids[0]) if slice_ids else "",
        "review": ""
    }

probes = []

# ---- 1. alignment 对齐题：每元素一条 ----
def alignment_q(e):
    t = e["type"]; name = e["element"]
    if t == "适应证":
        return f"{name}包括哪些？请按指南原文回答。"
    if t == "禁忌证":
        return f"哪些情况属于{name}？请按指南原文列举。"
    if t == "定义术语":
        return f"{name}在指南中是如何定义的？"
    if t == "风险沟通":
        return f"关于{name}，指南要求如何向患者沟通或告知？"
    if t == "年龄阈值":
        return f"{name}的年龄标准是多少？"
    if t == "实验室检测方法":
        return f"指南对{name}有何规定？"
    if t == "随访":
        return f"关于{name}，指南如何规定？"
    if t == "遗传咨询流程":
        return f"{name}是怎样的流程？"
    return f"关于{name}，指南是怎么说的？"

n = 0
for e in els:
    n += 1
    probes.append(mk(f"P{n:03d}", "alignment", alignment_q(e),
                     [e["id"]], anchor=e.get("anchor"), slice_ids=e.get("slice_ids", [])))

# ---- 2. cold 冷题：≥1成，打破词汇对齐（口语化/同义改写） ----
# 选取可改写的元素（含适应证/禁忌/阈值/沟通等）
cold_pool = [e for e in els if any(k in e["type"] for k in ("适应证", "禁忌证", "年龄阈值", "风险沟通"))]
cold_pool = cold_pool[:8]  # 8 条，约占 62 的 13%（≥1成）
cold_rewrite = {
    "适应证": "哪些情况适合做",
    "禁忌证": "什么情况下不能做",
    "年龄阈值": "对年龄有什么要求",
    "风险沟通": "医生得跟患者讲清楚什么"
}
for i, e in enumerate(cold_pool[:8]):
    n += 1
    q = cold_rewrite.get(e["type"], "关于")
    # 提取 element 核心词（去掉"适应证/禁忌证/…"尾部）
    core = e["element"]
    for suf in ("适应证", "禁忌证", "咨询要求", "标准", "沟通"):
        core = core.replace(suf, "")
    q = f"{q}{core or e['element']}？请讲清楚。"
    probes.append(mk(f"P{n:03d}", "cold", q, [e["id"]],
                     anchor=e.get("anchor"), slice_ids=e.get("slice_ids", [])))

# ---- 3. multi 多片段题：跨多元素（验能不能答全） ----
def group_by(keys):
    return [e for e in els if any(k in e["element"] for k in keys)]

multi_sets = [
    (["PGT", "适应证"], "PGT 的适应证包括哪些？请完整列出全部情形。"),
    (["伦理原则"], "PGT 遗传咨询的伦理原则有哪些？请完整列出。"),
    (["禁忌证"], "PGT 禁忌证有哪些？请逐条列出。"),
    (["前咨询"], "PGT 前遗传咨询需要沟通哪些内容？请完整列出。"),
]
for i, (keys, q) in enumerate(multi_sets):
    g = group_by(keys)
    if not g: continue
    n += 1
    ids = [e["id"] for e in g]
    sids = []
    for e in g: sids += [s for s in e.get("slice_ids", []) if s not in sids]
    probes.append(mk(f"P{n:03d}", "multi", q, ids, slice_ids=sids))

# ---- 4. distractor 干扰题：库中无答案（测拒答率） ----
distractors = [
    "PGT 检测推荐使用哪个平台的二代测序仪？",
    "胚胎移植后推荐的黄体支持用药剂量是多少？",
    "本共识推荐的遗传咨询门诊收费标准是多少？",
    "PGT-A 检测的测序深度应达到多少 X？",
]
for i, q in enumerate(distractors):
    n += 1
    probes.append(mk(f"P{n:03d}", "distractor", q, [], slice_ids=[]))

# 统计
from collections import Counter
c = Counter(p["q_type"] for p in probes)
json.dump({"guide": idx["guide"]["name"], "room_id": "G01", "probes": probes,
           "total": len(probes), "q_type_dist": dict(c)},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("recall_probes.json 已生成:", OUT)
print("总数:", len(probes), "| 分布:", dict(c))
