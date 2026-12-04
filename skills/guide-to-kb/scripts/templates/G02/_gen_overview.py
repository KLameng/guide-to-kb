#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 index_G02.json 生成《G02_元素总览_闸门一.md》。"""
import io, sys, os, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORK = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识'
idx = json.load(open(os.path.join(WORK, 'lib', 'G02', 'index_G02.json'), encoding='utf-8'))
g = idx['guide']
lines = []
lines.append('# G02 房间语义元素总览（闸门一审阅）')
lines.append('')
lines.append(f"指南：{g['name']} · {g['year']} · {g['version']}")
lines.append('')
lines.append(f"语义元素数：{len(idx['semantic_elements'])} ｜ 切片数：43 ｜ src 前缀：[来源]G02")
lines.append('')
lines.append('| SE | 语义元素 | 类型 | 切片 | 锚点 |')
lines.append('|---|---|---|---|---|')
for e in idx['semantic_elements']:
    slices = ', '.join(e['slice_ids'])
    lines.append(f"| {e['id']} | {e['element']} | {e['type']} | {slices} | `{e['anchor']}` |")
lines.append('')
# type 分布
from collections import Counter
cnt = Counter(e['type'] for e in idx['semantic_elements'])
lines.append('**type 分布**：' + '；'.join(f'{k}×{v}' for k, v in sorted(cnt.items(), key=lambda x: -x[1])))
lines.append('')
lines.append('**图1 资产**：F01 图1 PGT-M临床流程图（高清裁剪随包）→ 036_临床流程与图1.md')

out = os.path.join(WORK, 'G02_元素总览_闸门一.md')
open(out, 'w', encoding='utf-8').write('\n'.join(lines))
print('已写:', out, f'({len(idx["semantic_elements"])} 元素)')
