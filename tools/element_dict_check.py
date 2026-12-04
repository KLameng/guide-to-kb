#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""element_dict_check.py — 元素归类校验 + 缺类校验（guide-to-kb）

校验：
  - 索引里所有语义元素 type ∈ 咨询要素字典
  - 缺类校验：按指南类型推断"必选类目"，索引缺必选类目 → 报警
用法:
  element_dict_check.py --dict <element_dict.json> --index <index_GXX.json> [--guide-type <type>]
"""
import argparse, json, re, sys

def load_json(p):
    with open(p, "r", encoding="utf-8") as f: return json.load(f)

def infer_required(guide_type):
    """按指南类型推断必选类目（可扩展；默认适应证/禁忌/推荐等级/证据等级）。"""
    base = {"适应证", "禁忌证", "推荐等级", "证据等级"}
    if guide_type == "adaptation": return base | {"适用人群", "不适用人群"}
    return base

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dict", required=True)
    ap.add_argument("--index", required=True)
    ap.add_argument("--guide-type", default=None)
    ap.add_argument("--required", nargs="*", default=None)
    a = ap.parse_args()

    edict = load_json(a.dict)
    cats = set(edict.get("categories", []))
    idx = load_json(a.index)
    errors, warns = [], []

    types_used = set()
    for el in idx.get("semantic_elements", []):
        t = el.get("type")
        if t is None:
            errors.append(f"元素缺 type: {el.get('id')}"); continue
        types_used.add(t)
        if t not in cats:
            errors.append(f"元素 type 不在字典: {t} ({el.get('id')})")

    required = set(a.required) if a.required else infer_required(a.guide_type)
    missing = required - types_used
    for r in sorted(missing):
        warns.append(f"索引缺必选类目: {r}（指南类型 {a.guide_type} 推断）")

    report = {"ok": not errors, "error_count": len(errors),
              "warnings": warns, "types_used": sorted(types_used), "errors": errors}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)

if __name__ == "__main__":
    main()
