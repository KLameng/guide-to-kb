#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G02 定稿：从 _pdf_clean.txt 剥离元数据/页码/参考文献/专家名单，产出 _final.md。"""
import io, sys, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

SRC = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识\单基因病胚胎着床前遗传学检测专家共识_pdf_clean.txt'
OUT = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识\单基因病胚胎着床前遗传学检测专家共识_final.md'

lines = open(SRC, encoding='utf-8').read().split('\n')

# 状态机
in_english_block = False   # 英文标题/Abstract/Fund 块
in_backmatter = False      # 执笔专家起(含参考文献)
started = False            # 已到【摘要】
cite_skip = False          # 引用本文块(换行到空行止)

keep = []
dropped = []

def drop(ln, reason):
    dropped.append((ln, reason))

for ln in lines:
    s = ln.strip()
    # 参考文献/专家名单块：从"执笔专家"到末尾
    if s.startswith('执笔专家'):
        in_backmatter = True
    if in_backmatter:
        drop(s, '执笔专家/参考文献块'); continue

    # 到达【摘要】前全部丢弃（标题/机构/通信作者/基金/英文块）
    if s.startswith('【摘要】'):
        started = True
        keep.append(ln); continue
    if not started:
        drop(s, '标题/元数据'); continue

    # 已进入正文
    if s.startswith('基金项目：'):
        drop(s, '基金项目'); continue
    # 英文块起点：英文标题
    if s.startswith('A Chinese experts'):
        in_english_block = True
        drop(s, '英文标题'); continue
    if in_english_block:
        drop(s, '英文块'); 
        if s == '2019YFA0801400, 2018YFC1004000)':
            in_english_block = False
        continue
    # 规范与标准/DOI/收稿/本文编辑/引用本文（引用本文换行块跳过到空行止）
    if s in ('·规范与标准·',) or s.startswith('DOI：') or s.startswith('收稿日期') \
       or s.startswith('本文编辑'):
        drop(s, '元数据'); continue
    if s.startswith('引用本文：'):
        drop(s, '元数据·引用本文块'); cite_skip = True; continue
    if cite_skip:
        drop(s, '元数据·引用本文块')
        if not s: cite_skip = False
        continue
    # 页码行：· 477 形态（· 后跟数字）
    if re.fullmatch(r'·\s*\d+', s):
        drop(s, '页码'); continue

    keep.append(ln)

final = '\n'.join(keep).strip()
open(OUT, 'w', encoding='utf-8').write(final + '\n')
print('final 字符数:', len(final))
print('剔除条目:', len(dropped))
print('剔除前20:', [d[1] for d in dropped[:20]])
print('--- final 行首 ---')
print(final[:300])
print('--- final 行尾 ---')
print(final[-300:])
