#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""granularity_check.py — 索引粒度/原子性校验（guide-to-kb）

校验：
  - 语义元素不可再拆（原子性）：元素 anchor/描述若含明显枚举/分类结构（如"①②③"、多分号子句、'、'枚举）→ 疑似可拆，报警
  - 用户标记"必须细分"的主题（如 --must-split 适应症）→ 校验索引存在对应小粒度元素
用法:
  granularity_check.py --index <index_GXX.json> [--must-split 适应症 ...]
"""
import argparse, json, re, sys

def load_json(p):
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)

# 原子性启发：元素描述/anchor 含多个并列子项 → 疑似可拆
SPLIT_HINTS = re.compile(r"[①②③④⑤⑥]|(、.*、)|(；.*；)|(和/或)|(及.*及)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--must-split", nargs="*", default=[])
    a = ap.parse_args()

    idx = load_json(a.index)
    errors, warns = [], []
    ids_seen = set()
    types = {}
    for el in idx.get("semantic_elements", []):
        eid = el.get("id")
        if eid in ids_seen: errors.append(f"元素 id 重复: {eid}")
        ids_seen.add(eid)
        types.setdefault(el.get("type"), []).append(eid)
        # 原子性启发
        desc = (el.get("element", "") + " " + el.get("anchor", ""))
        if SPLIT_HINTS.search(desc):
            warns.append(f"元素疑似可拆（含并列结构）: {eid} '{el.get('element')}'")

    # 标记须细分主题存在小粒度元素
    for topic in a.must_split:
        hits = [eid for t, lst in types.items() if topic in t for eid in lst]
        if not hits:
            errors.append(f"标记'必须细分'主题无对应小粒度元素: {topic}")

    report = {"ok": not errors, "error_count": len(errors),
              "warnings": warns, "errors": errors, "elements": len(ids_seen)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)

if __name__ == "__main__":
    main()
