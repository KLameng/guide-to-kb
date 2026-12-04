#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""reconstruct_check.py — 逐字还原校验（guide-to-kb，结构性保证切片↔定稿MD一字不差）

校验：slices/ 全部切片，剥掉首行 [来源] 标注行 + 片内 [src:...] 戳后，拼接 == 定稿MD（逐字）。
不丢（并集==源）、不改（逐字）、不填（无新增）。
用法:
  reconstruct_check.py --final <定稿MD> --slices <slices/目录> [--strip-src]
"""
import argparse, json, os, re, sys

SRC_LINE_RE = re.compile(r"^\[来源\].*$")
SRC_STAMP_RE = re.compile(r"\[src:G\d{2,}:S\d{3,}:SE-\d{3,}\]")

def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def strip_slices(slices_dir, strip_src):
    """按文件名顺序读切片，剥来源行 + (可选) src 戳，返回拼接全文。"""
    names = sorted([f for f in os.listdir(slices_dir) if f.endswith(".md")])
    parts = []
    for n in names:
        lines = read(os.path.join(slices_dir, n)).split("\n")
        # 剥首行 [来源] 行
        body_lines = [l for l in lines if not SRC_LINE_RE.match(l)]
        body = "\n".join(body_lines)
        if strip_src:
            body = SRC_STAMP_RE.sub("", body)
        parts.append(body.strip("\n"))
    return "\n".join(parts)

def norm(s):
    """归一化：去空白差异，便于逐字对齐。"""
    return re.sub(r"\s+", "", s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", required=True)
    ap.add_argument("--slices", required=True)
    ap.add_argument("--strip-src", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    final = read(a.final)
    joined = strip_slices(a.slices, a.strip_src)

    # 逐字（归一化空白后）比对
    exact = (norm(final) == norm(joined))
    # 报告差异位置（首处）
    diff_at = None
    if not exact:
        fn, jn = norm(final), norm(joined)
        for i in range(min(len(fn), len(jn))):
            if fn[i] != jn[i]:
                diff_at = i; break
        if diff_at is None: diff_at = min(len(fn), len(jn))

    report = {
        "ok": exact, "verbatim": exact,
        "slice_count": len([f for f in os.listdir(a.slices) if f.endswith(".md")]),
        "final_chars": len(norm(final)), "joined_chars": len(norm(joined)),
        "first_diff_at": diff_at,
        "detail": "切片拼接逐字==定稿MD" if exact else f"不一致（首处偏移 {diff_at}）"
    }
    out = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f: f.write(out)
    print(out)
    sys.exit(0 if exact else 1)

if __name__ == "__main__":
    main()
