#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""parity_check.py — 提取层 parity（页级/章节，guide-to-kb）

校验"提取层"没丢没增：`_pdf_clean.txt`（PDF源清洗文本） vs 定稿MD `_final.md`
在清洗/定稿节点后内容范围一致（正文逐字对齐）。这是"原始PDF→清洗→定稿MD"转换层里
可确定性验证的一段（PDF原页 vs 清洗的最终人审由闸门二承担，本脚本补清洗↔定稿这一段）。
用法:
  parity_check.py --clean <_pdf_clean.txt> --final <_final.md> [--out <json>]
"""
import argparse, json, re, sys

def read(p):
    with open(p, "r", encoding="utf-8") as f: return f.read()

def norm(s):
    # 归一化空白 + 去掉 [src:...] 紧凑戳（切片/最终稿可能带）
    s = re.sub(r"\[src:G\d{2,}:S\d{3,}:SE-\d{3,}\]", "", s)
    s = re.sub(r"^\[来源\].*$", "", s, flags=re.M)
    return re.sub(r"\s+", "", s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clean", required=True)
    ap.add_argument("--final", required=True)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    clean = norm(read(a.clean))
    final = norm(read(a.final))
    match = (clean == final)

    diff_at = None
    if not match:
        for i in range(min(len(clean), len(final))):
            if clean[i] != final[i]:
                diff_at = i; break
        if diff_at is None: diff_at = min(len(clean), len(final))

    # 定位 diff 所在章节/段落（页级粗定位：取前后 60 字符）
    context = ""
    if diff_at is not None:
        lo = max(0, diff_at - 60)
        context = (clean[lo:diff_at+60] if diff_at < len(clean) else final[max(0, diff_at-60):diff_at+60])

    report = {
        "ok": match, "parity": match,
        "clean_chars": len(clean), "final_chars": len(final),
        "first_diff_at": diff_at, "diff_context": context,
        "summary": "提取层清洗文本↔定稿MD 内容一致（正文逐字）" if match
                   else f"提取层不一致（首处偏移 {diff_at}）"
    }
    out = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f: f.write(out)
    print(out)
    sys.exit(0 if match else 1)

if __name__ == "__main__":
    main()
