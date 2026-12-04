#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
slice_stats.py —— 切片空文件/大小强制校验脚本（指南切分工作流 / 英文指南切分工作流）

作用：遍历切片目录（slices/ 或 slices_zh/），逐文件统计字节数、去除首行 [来源] 标注行后的
      正文字符数、以及估算 token 数，输出汇总；用于切分质量检查的『文件非空与大小』硬性校验。

规则（与 fidelity_check.py 一致）：
  - 仅剥「首行以 [来源] 开头」的单行
  - 空文件：0字节 或 去除来源行后正文为空 → 必须为 0
  - 超限：token 估算 > max_tokens → 必须为 0（大表按规则拆 a/b 子切后各子切亦须达标）
  - token 估算：CJK 字符按 1 token/字，其余字符按 4 字符/ token（近似值，仅供大小把关）

用法（codeact 方式运行，禁止 bash 直跑 / 禁止临场另写统计代码）：
  python slice_stats.py --result_mode notify --slices_dir <slices/> --max_tokens 500
"""
import argparse
import json
import os
import re
import sys


def strip_source_line(text: str) -> str:
    lines = text.split("\n")
    if lines and lines[0].strip().startswith("[来源]"):
        return "\n".join(lines[1:]).lstrip("\n")
    return text


def estimate_tokens(body: str) -> int:
    """估算 token：CJK 字符≈1 token/字，其余≈4字符/token。"""
    cjk = len(re.findall(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]", body))
    other = len(re.sub(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef\s]", "", body))
    return cjk + (other + 3) // 4


def main():
    ap = argparse.ArgumentParser(description="切片空文件/大小强制校验")
    ap.add_argument("--result_mode", default="notify", choices=["notify", "file"])
    ap.add_argument("--slices_dir", required=True, help="切片目录（slices/ 或 slices_zh/）")
    ap.add_argument("--max_tokens", type=int, default=500, help="单片 token 上限（默认500，豆包推荐区间上沿）")
    ap.add_argument("--expected_count", type=int, default=None, help="预期切片数（可选）")
    args = ap.parse_args()

    files = []
    for root, _dirs, names in os.walk(args.slices_dir):
        for name in names:
            if name.lower().endswith(".md"):
                files.append(os.path.join(root, name))
    files.sort()

    rows = []
    empty_files = []
    over_files = []
    total_bytes = 0
    total_chars = 0

    for path in files:
        data = open(path, "rb").read()
        size = len(data)
        total_bytes += size
        try:
            text = data.decode("utf-8", errors="replace")
        except Exception:
            text = data.decode("gb18030", errors="replace")
        body = strip_source_line(text)
        body_chars = len(re.sub(r"\s+", "", body))
        total_chars += body_chars
        tok = estimate_tokens(body)
        rel = os.path.relpath(path, args.slices_dir)
        empty = (size == 0) or (body_chars == 0)
        over = tok > args.max_tokens
        rows.append({"文件": rel, "字节数": size, "正文字符数": body_chars,
                     "token估算": tok, "空": empty, "超限": over})
        if empty:
            empty_files.append(rel)
        if over:
            over_files.append(rel)

    summary = {
        "切片数": len(files),
        "空文件数": len(empty_files),
        "空文件清单": empty_files,
        "超max_tokens文件数": len(over_files),
        "超限文件清单": over_files,
        "max_tokens": args.max_tokens,
        "总字节数": total_bytes,
        "总正文字符数": total_chars,
        "逐文件统计": rows,
    }
    if args.expected_count is not None:
        summary["切片数与计划数是否一致"] = (len(files) == args.expected_count)
        summary["计划数"] = args.expected_count

    print("SLICE_STATS=" + json.dumps(summary, ensure_ascii=False, default=str))
    print(f"切片数: {len(files)}；空文件: {len(empty_files)}；超{args.max_tokens}token: {len(over_files)}")
    ok = (len(empty_files) == 0) and (len(over_files) == 0)
    print(f"硬性校验: {'通过' if ok else '未通过（返回切分检查重切）'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
