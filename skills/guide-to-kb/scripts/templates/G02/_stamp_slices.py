#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G02 切片插入片内 [src] 紧凑戳：对每片，按其包含的语义元素，在 anchor 前插入 [src:G02:SXXX:SE-XXX]。
插入不改变原文文字（reconstruct_check --strip-src 剥 [来源] 行 + [src] 戳后拼接==final）。"""
import io, sys, os, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORK = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识'
SLICES = os.path.join(WORK, 'slices')
INDEX = os.path.join(WORK, 'lib', 'G02', 'index_G02.json')

idx = json.load(open(INDEX, encoding='utf-8'))
elems = idx['semantic_elements']

# 切片文件映射: 序号 -> 文件
fnames = {}
for f in os.listdir(SLICES):
    if f.endswith('.md'):
        fnames[int(f.split('_')[0])] = f

# 每片收集元素 (anchor, src_stamp)
per_slice = {}
for e in elems:
    sid = e['id']
    src = e['src_stamp']
    anchor = e['anchor']
    for sf in e['slice_ids']:
        num = int(sf.split('_')[0])
        per_slice.setdefault(num, []).append((anchor, src, sid))

for num in sorted(per_slice):
    fp = os.path.join(SLICES, fnames[num])
    txt = open(fp, encoding='utf-8').read()
    lines = txt.split('\n', 1)
    header = lines[0]
    body = lines[1] if len(lines) > 1 else ''
    # 校验每个 anchor 在 body 中
    for anchor, src, sid in per_slice[num]:
        if anchor not in body:
            sys.exit(f'[FATAL] S{num:03d} body 缺 anchor: {anchor} ({sid})')
    # 从后往前插入
    items = sorted(per_slice[num], key=lambda t: body.find(t[0]))
    for anchor, src, sid in items:
        pos = body.find(anchor)
        body = body[:pos] + f'[src:{src}]' + body[pos:]
    # 写回（保留首行 + 换行 + body）
    with open(fp, 'w', encoding='utf-8') as f:
        f.write(header + '\n' + body)

# 校验：剥[来源]行 + [src]戳后 各片拼接 == final
import re
final = open(os.path.join(WORK, '单基因病胚胎着床前遗传学检测专家共识_final.md'), encoding='utf-8').read().strip()
joined = []
for num in sorted(fnames):
    fp = os.path.join(SLICES, fnames[num])
    content = open(fp, encoding='utf-8').read()
    # 剥首行
    content = re.sub(r'^\[来源\].*?\n', '', content, count=1)
    # 剥 [src:...] 戳
    content = re.sub(r'\[src:[^\]]*\]', '', content)
    joined.append(content)
j = ''.join(joined)
# final 也 strip 内部空行？final 用 .strip()
print(f'[src] 戳插入完成。剥戳后拼接长度 {len(j)} vs final {len(final)}')
print('拼接==final:', j == final)
if j != final:
    # 定位第一个差异
    for i,(a,b) in enumerate(zip(j, final)):
        if a!=b:
            print('首差异 @', i, repr(j[i:i+30]), '|', repr(final[i:i+30])); break
