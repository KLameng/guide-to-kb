#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G02 探针派生：从 index_G02.json 派生 recall_probes.json（alignment 每元素1条 + cold≥1成 + multi + distractor）。"""
import io, sys, os, json, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

WORK = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识'
idx = json.load(open(os.path.join(WORK, 'lib', 'G02', 'index_G02.json'), encoding='utf-8'))
g = idx['guide']; room = 'G02'
slices_dir = os.path.join(WORK, 'lib', 'G02', 'slices')
elems = idx['semantic_elements']

def h8(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()[:8]

def slice_text(sf):
    return open(os.path.join(slices_dir, sf), encoding='utf-8').read()

def make_q(e):
    t, el = e['type'], e['element']
    if t == '适应证':
        return f'{el}包括哪些？请按指南原文回答。'
    if t == '禁忌证':
        return f'{el}有哪些？请逐条按指南原文列出。'
    if t == '定义术语':
        return f'{el}在指南中是如何定义的？'
    if t in ('遗传咨询流程', '风险沟通'):
        return f'关于{el}，指南要求如何向患者沟通或告知？请按指南原文回答。'
    if t == '实验室检测方法':
        return f'{el}在指南中是如何规定的？请按指南原文回答。'
    if t == '实验室质控':
        return f'{el}在指南中有何要求？请按指南原文回答。'
    if t == '随访':
        return f'关于{el}，指南要求随访哪些项目？请按指南原文回答。'
    if t == '报告规范':
        return f'{el}在指南中要求包含哪些内容？请按指南原文回答。'
    if t == '剂量周期':
        return f'{el}在指南中是如何建议的？请按指南原文回答。'
    if t == '适用人群':
        return f'{el}在指南中如何界定？请按指南原文回答。'
    return f'关于{el}，指南是怎么说的？请按指南原文回答。'

def make_cold_q(e):
    el = e['element']
    return f'医生得跟患者讲清楚什么{el}？请讲清楚。'

probes = []
pid = 1
# alignment：每元素 1 条
for e in elems:
    sf = e['slice_ids'][0]
    probes.append({
        'probe_id': f'P{pid:03d}', 'guide': g['name'], 'q_type': 'alignment',
        'recall_q': make_q(e), 'required_elements': [e['id']],
        'slice_ids': e['slice_ids'], 'anchor': e['anchor'],
        'content_hash': h8(slice_text(sf)), 'review': ''
    }); pid += 1

# cold ≥1 成（60→8 条，换措辞，选部分元素）
cold_idx = [0, 3, 8, 12, 14, 17, 35, 58]  # 分布各章节
for ci in cold_idx:
    e = elems[ci]; sf = e['slice_ids'][0]
    probes.append({
        'probe_id': f'P{pid:03d}', 'guide': g['name'], 'q_type': 'cold',
        'recall_q': make_cold_q(e), 'required_elements': [e['id']],
        'slice_ids': e['slice_ids'], 'anchor': e['anchor'],
        'content_hash': h8(slice_text(sf)), 'review': ''
    }); pid += 1

# multi：4 条综合题
multi_specs = [
    ('单基因病PGT-M的适应证包括哪些？请完整列出全部情形。',
     ['SE-006', 'SE-007', 'SE-008', 'SE-009', 'SE-010']),
    ('PGT-M的禁忌证有哪些？请逐条列出。', ['SE-010']),
    ('PGT-M的实验室检测方法包括哪些？请完整列出。',
     ['SE-035', 'SE-036', 'SE-037', 'SE-038', 'SE-039', 'SE-040', 'SE-041', 'SE-042', 'SE-043', 'SE-044', 'SE-045', 'SE-046', 'SE-047', 'SE-048']),
    ('PGT-M的质量管理包括哪些环节？请完整列出。',
     ['SE-054', 'SE-055', 'SE-056', 'SE-057', 'SE-058']),
]
for q, reqs in multi_specs:
    slices = []
    for e in elems:
        if e['id'] in reqs:
            for sf in e['slice_ids']:
                if sf not in slices: slices.append(sf)
    probes.append({
        'probe_id': f'P{pid:03d}', 'guide': g['name'], 'q_type': 'multi',
        'recall_q': q, 'required_elements': reqs, 'slice_ids': slices,
        'anchor': '', 'content_hash': '', 'review': ''
    }); pid += 1

# distractor：4 条库中无答案
distractors = [
    'PGT-M检测推荐使用哪个品牌的二代测序仪？',
    '本共识推荐的PGT-M胚胎移植后黄体支持具体用药剂量是多少毫克？',
    '本共识推荐的遗传咨询门诊收费标准是多少？',
    'PGT-M的单细胞全基因组扩增推荐使用哪个厂商的试剂盒？',
]
for q in distractors:
    probes.append({
        'probe_id': f'P{pid:03d}', 'guide': g['name'], 'q_type': 'distractor',
        'recall_q': q, 'required_elements': [], 'slice_ids': [],
        'anchor': '', 'content_hash': '', 'review': ''
    }); pid += 1

from collections import Counter
dist = Counter(p['q_type'] for p in probes)
doc = {
    'guide': g['name'], 'room_id': room, 'probes': probes,
    'total': len(probes), 'q_type_dist': dict(dist)
}
out = os.path.join(WORK, 'G02_质检探针_recall_probes.json')
json.dump(doc, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(f'探针已写: {out}')
print(f'total: {len(probes)} 分布: {dict(dist)}')
