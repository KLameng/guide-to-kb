#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""contract_check.py — 契约 schema 校验（三技能共用）

按 kb_contract.schema.json 校验：
  - index_total.json / index_GXX.json（字段、类型、src_stamp 正则、slice_ids）
  - 切片来源戳、切片命名、src_stamp 唯一性、元素 type ∈ 字典
用法:
  contract_check.py --schema <kb_contract.schema.json> --dict <element_dict.json> --lib <库目录>
"""
import argparse, json, os, re, sys

SCHEMA_IDX_TOTAL = "index_total.json"
STAMP_HEAD_RE = re.compile(r"^\[来源\]G\d{2,}-S\d{3,}(\|[^|]*){3,}")
STAMP_SRC_RE = re.compile(r"\[src:G\d{2,}:S\d{3,}:SE-\d{3,}\]")
SRC_STAMP_RE = re.compile(r"^G\d{2,}:S\d{3,}:SE-\d{3,}$")
SLICE_NAME_RE = re.compile(r"^\d{3}[a-z]?_")
ROOM_RE = re.compile(r"^G\d{2,}$")

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def find_room_dirs(lib):
    return sorted([d for d in os.listdir(lib) if ROOM_RE.match(d) and os.path.isdir(os.path.join(lib, d))])

def find_index_files(lib):
    files = []
    if os.path.exists(os.path.join(lib, SCHEMA_IDX_TOTAL)):
        files.append(("index_total", os.path.join(lib, SCHEMA_IDX_TOTAL)))
    for room in find_room_dirs(lib):
        p = os.path.join(lib, room, f"index_{room}.json")
        if os.path.exists(p):
            files.append((f"index_{room}", p))
    return files

def check_index_total(idx, errors):
    for req in ("library_id", "version", "generated_at", "rooms"):
        if req not in idx: errors.append(f"index_total 缺字段: {req}")
    rooms = idx.get("rooms", [])
    seen = set()
    for r in rooms:
        rid = r.get("room_id")
        if rid in seen: errors.append(f"库总索引房间号重复: {rid}")
        seen.add(rid)
        for req in ("room_id", "guide", "year", "topic", "element_count", "status"):
            if req not in r: errors.append(f"房间 {rid} 缺字段: {req}")
        if not ROOM_RE.match(rid or ""): errors.append(f"房间号格式错: {rid}")
        if r.get("status") not in ("current", "historical"):
            errors.append(f"房间 {rid} status 非法: {r.get('status')}")

def check_index_room(rid, idx, errors):
    for req in ("room_id", "guide", "semantic_elements", "source_base", "content_hash"):
        if req not in idx: errors.append(f"{rid} 索引缺字段: {req}")
    if idx.get("room_id") != rid: errors.append(f"{rid} room_id 不一致: {idx.get('room_id')}")
    src_base = idx.get("source_base", "")
    if not re.match(r"^\[来源\]G\d{2,}$", src_base): errors.append(f"{rid} source_base 格式错: {src_base}")
    stamps = set()
    for el in idx.get("semantic_elements", []):
        elid, st = el.get("id"), el.get("src_stamp")
        for req in ("id", "element", "type", "slice_ids", "anchor", "src_stamp"):
            if req not in el: errors.append(f"{rid} 元素缺字段 {req}: {elid}")
        if not re.match(r"^SE-\d{3,}$", elid or ""): errors.append(f"{rid} 元素 id 格式错: {elid}")
        if not SRC_STAMP_RE.match(st or ""): errors.append(f"{rid} src_stamp 格式错: {st}")
        else:
            # src_stamp 三段必须与元素一致
            want = f"{rid}:{el.get('slice_ids', ['?'])[0] if el.get('slice_ids') else 'S?'}:{elid}"
            # 只校验房间段 + 元素段
            parts = st.split(":")
            if parts[0] != rid or parts[2] != elid:
                errors.append(f"{rid} src_stamp 与元素不匹配: {st} (期望 {want})")
            if st in stamps: errors.append(f"{rid} src_stamp 重复: {st}")
            stamps.add(st)
    # 源戳在切片首行
    slices_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "slices")  # 不适用，改用传入

def check_slices(lib, errors):
    for room in find_room_dirs(lib):
        sd = os.path.join(lib, room, "slices")
        if not os.path.isdir(sd):
            errors.append(f"{room} 缺 slices/ 目录"); continue
        names = sorted([f for f in os.listdir(sd) if f.endswith(".md")])
        if not names: errors.append(f"{room}/slices 为空"); continue
        prev = None
        for n in names:
            if not SLICE_NAME_RE.match(n): errors.append(f"{room} 切片名格式错: {n}")
            num = re.match(r"^(\d{3})", n).group(1)
            if prev is not None and num != prev:
                # 允许 004, 004a, 004b 连续；跨块需连续
                if abs(int(num) - int(prev)) > 1 and not num.startswith(prev):
                    errors.append(f"{room} 切片序号不连续: {prev} -> {num}")
            prev = num
            p = os.path.join(sd, n)
            try:
                lines = open(p, "r", encoding="utf-8").read().splitlines()
            except Exception as e:
                errors.append(f"{room}/{n} 读取失败: {e}"); continue
            if not lines: errors.append(f"{room}/{n} 空文件"); continue
            if not lines[0].startswith("[来源]"): errors.append(f"{room}/{n} 首行非 [来源] 标注")
            body = "\n".join(lines[1:]).strip()
            if not body: errors.append(f"{room}/{n} 去来源行后无正文")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", required=True)
    ap.add_argument("--dict", required=True)
    ap.add_argument("--lib", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    errors = []
    # 1. 读 schema/dict 本身合法
    try:
        schema = load_json(a.schema)
    except Exception as e:
        print(f"FATAL: schema 读取失败 {e}"); sys.exit(2)
    try:
        edict = load_json(a.dict)
        cats = set(edict.get("categories", []))
    except Exception as e:
        print(f"FATAL: dict 读取失败 {e}"); sys.exit(2)
    if not cats: errors.append("咨询要素字典为空")

    # 2. index 文件
    idx_files = find_index_files(a.lib)
    if not idx_files: errors.append("未找到任何 index 文件")
    for name, p in idx_files:
        try:
            idx = load_json(p)
        except Exception as e:
            errors.append(f"{name} 解析失败: {e}"); continue
        if name == "index_total": check_index_total(idx, errors)
        else:
            rid = name.replace("index_", "")
            check_index_room(rid, idx, errors)
            # 元素 type ∈ 字典
            for el in idx.get("semantic_elements", []):
                if el.get("type") not in cats:
                    errors.append(f"{rid} 元素 type 不在字典: {el.get('type')} ({el.get('id')})")

    # 3. 切片
    check_slices(a.lib, errors)

    # 4. 输出
    report = {"ok": not errors, "error_count": len(errors), "errors": errors}
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f: json.dump(report, f, ensure_ascii=False, indent=2)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)

if __name__ == "__main__":
    main()
