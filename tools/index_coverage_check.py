#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""index_coverage_check.py — 索引↔源 + 索引↔切片 双向一致（guide-to-kb）

校验：
  - 索引↔切片：每个索引元素引用的 slice_id 都存在（无孤儿）；每个切片 ≥1 元素引用（无孤立切片）；src_stamp 唯一
  - 索引↔源：所有切片并集 == 定稿MD（调用 reconstruct 语义，此处做切片↔源覆盖）
用法:
  index_coverage_check.py --index <index_GXX.json> --lib <房间目录> [--final <定稿MD>]
"""
import argparse, json, os, re, sys

ROOM_RE = re.compile(r"^G\d{2,}$")

def load_json(p):
    with open(p, "r", encoding="utf-8") as f: return json.load(f)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", required=True)
    ap.add_argument("--lib", required=True, help="房间目录（含 index_GXX.json 与 slices/）")
    ap.add_argument("--final", default=None)
    a = ap.parse_args()

    idx = load_json(a.index)
    rid = idx.get("room_id")
    slices_dir = os.path.join(a.lib, "slices")
    errors, warns = [], []

    if not os.path.isdir(slices_dir):
        errors.append("缺 slices/ 目录"); sys.exit(1)

    slice_names = set(f for f in os.listdir(slices_dir) if f.endswith(".md"))
    referenced = set()
    stamps = set()
    for el in idx.get("semantic_elements", []):
        for sid in el.get("slice_ids", []):
            referenced.add(sid)
            if sid not in slice_names:
                errors.append(f"索引引用的切片不存在（孤儿）: {rid}/{sid} ({el.get('id')})")
        st = el.get("src_stamp")
        if st in stamps: errors.append(f"src_stamp 重复: {st}")
        stamps.add(st)

    # 无孤立切片：每个切片被 ≥1 元素引用
    for sn in sorted(slice_names):
        if sn not in referenced:
            warns.append(f"孤立切片（无元素引用）: {rid}/slices/{sn}")

    # 索引↔源：切片并集 == 定稿MD（若给 final）；剥 [来源] 行 + 片内 [src:...] 戳（切片加的，源里没有）
    if a.final:
        import reconstruct_check
        r = reconstruct_check
        final = open(a.final, encoding="utf-8").read()
        joined = r.strip_slices(slices_dir, strip_src=True)
        if r.norm(final) != r.norm(joined):
            errors.append("切片并集 != 定稿MD（覆盖不完整/有丢失）")

    report = {"ok": not errors, "error_count": len(errors),
              "warnings": warns, "referenced_slices": len(referenced),
              "orphan_elements": errors, "errors": errors}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)

if __name__ == "__main__":
    main()
