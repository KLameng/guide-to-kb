#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G02 切分：按章节/语义边界锚点将 final 切成有序切片，每片加[来源]首行。忠实铁律：切片拼接==final。"""
import io, sys, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

FINAL = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识\单基因病胚胎着床前遗传学检测专家共识_final.md'
SLICES_DIR = r'<你的工作目录>\单基因病胚胎着床前遗传学检测专家共识\slices'
os.makedirs(SLICES_DIR, exist_ok=True)

GUIDE = '单基因病胚胎着床前遗传学检测专家共识 2021 41(6)'

# (起始锚点, 片名)
BOUNDS = [
    ('【摘要】', '摘要与关键词'),
    ('单基因病是指', '引言_单基因病与PGT-M概述'),
    ('随着分子遗传诊断技术', '引言_国内外指南背景'),
    ('近年来，PGT-M 技术在我国', '引言_我国应用与共识目的'),
    ('一、PGT-M适应证与禁忌证', '适应证_总起'),
    ('（1）单基因病：', '适应证_单基因病与线粒体病'),
    ('（3）HLA 分型：', '适应证_HLA分型与遗传易感性'),
    ('2. PGT-M 禁忌证', '禁忌证与其他特殊情况'),
    ('二、临床遗传咨询', '遗传咨询_治疗前总起'),
    ('在开展治疗前需告知患者夫妇', '遗传咨询_移植取舍规则'),
    ('④对于单基因病合并染色体异常的家系', '遗传咨询_合并异常与生殖腺嵌合'),
    ('（2）胚胎检测后/移植前遗传咨询：', '遗传咨询_检测后咨询'),
    ('2. 辅助生殖技术实施过程相关咨询和处置：', '遗传咨询_辅助生殖技术咨询'),
    ('3. 风险评估与知情选择：', '风险评估与知情选择'),
    ('所提供的咨询建议应不具有倾向性', '风险评估_咨询建议与生育风险'),
    ('三、PGT-M的临床促排卵和胚胎实验室策略', '临床促排卵策略'),
    ('2. 胚胎实验室操作', '胚胎实验室操作_信息与ICSI'),
    ('（3）根据胚胎发育阶段不同', '胚胎实验室操作_活检方式'),
    ('①极体仅能提供来自女方的遗传信息', '胚胎实验室操作_极体与卵裂球'),
    ('③囊胚滋养层细胞活检为目前PGT-M', '胚胎实验室操作_囊胚与样本运输'),
    ('⑤二次活检：', '胚胎实验室操作_二次活检'),
    ('3. 透明带打孔的常规方法有：', '透明带打孔'),
    ('四、PGT-M策略和技术', '检测前验证建议'),
    ('（2）临床检测的建议：', '临床检测建议'),
    ('2. PGT-M 的检测方法：', '检测方法与WGA'),
    ('（1）WGA：', 'WGA方法_扩增技术'),
    ('（2）致病基因致病变异位点检测技术', '变异位点检测技术_①②③'),
    ('④实时荧光定量PCR', '变异位点检测技术_④⑤'),
    ('（3）致病基因的变异位点连锁分析：', '变异位点连锁分析'),
    ('3. PGT-M 的检测策略：', '检测策略_SNP芯片'),
    ('（2）基于WGA 的高通量测序检测策略：', '检测策略_高通量与HLA单体型'),
    ('（4）生殖腺嵌合的家系', '检测策略_生殖腺嵌合'),
    ('五、胚胎检测报告与移植', '检测报告信息'),
    ('2. 胚胎移植', '胚胎移植知情'),
    ('（2）胚胎解冻、移植：', '胚胎解冻移植'),
    ('六、PGT-M的临床流程与质量管理', '临床流程与图1'),
    ('2. PGT-M的质量管理：', '质量管理_夫妻入组'),
    ('（2）胚胎实验室质量控制', '质量管理_胚胎实验室_①至④'),
    ('⑤活检操作、活检后细胞转移', '质量管理_胚胎实验室_⑤⑥'),
    ('⑦除了胚胎实验室自身的着床率', '质量管理_胚胎实验室_⑦'),
    ('（3）遗传学检测实验室质量控制：', '质量管理_遗传检测实验室'),
    ('七、PGT-M胚胎移植后随访', '胚胎移植后随访'),
    ('八、总结', '总结'),
]

final = open(FINAL, encoding='utf-8').read().strip()

# 定位锚点，校验唯一
positions = []
for anchor, name in BOUNDS:
    idx = final.find(anchor)
    if idx < 0:
        sys.exit(f'锚点未找到: {anchor}')
    # 唯一性：下一个出现位置
    nxt = final.find(anchor, idx + 1)
    if nxt >= 0:
        sys.exit(f'锚点不唯一(出现2次): {anchor}')
    positions.append((idx, anchor, name))

# 切片边界：[bound[i] 起, bound[i+1] 止)；最后一片到末尾
segs = []
for i, (idx, anchor, name) in enumerate(positions):
    start = idx
    end = positions[i + 1][0] if i + 1 < len(positions) else len(final)
    segs.append((anchor, name, final[start:end]))

# 拼接校验：切片拼接(去首行[来源]) == final
joined = ''.join(s for _, _, s in segs)
assert joined == final, f'切片拼接 != final: 长度 {len(joined)} vs {len(final)}'
print(f'切片数: {len(segs)}, 拼接==final: {len(joined)}=={len(final)} ✓')

# 写切片（保留 seg 原始换行，不 strip，保证拼接==final 逐字）
for i, (anchor, name, seg) in enumerate(segs):
    snum = f'{i+1:03d}'
    header = f'[来源]G02-S{snum} | {GUIDE} | {name}'
    content = header + '\n' + seg
    fname = f'{snum}_{name}.md'
    with open(os.path.join(SLICES_DIR, fname), 'w', encoding='utf-8') as f:
        f.write(content)

print('切片已写入 slices/：')
for i, (anchor, name, seg) in enumerate(segs):
    print(f"  S{i+1:03d} {name} ({len(seg)}字)")
