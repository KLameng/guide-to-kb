# -*- coding: utf-8 -*-
"""G01 构库 Step1: 构建定稿 _final.md（纯文字，整合图1流程图文字）"""
import re, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

work = r"<你的工作目录>\胚胎植入前遗传咨询共识"
full = work + r"\胚胎植入前遗传咨询共识_full.md"
final = work + r"\胚胎植入前遗传咨询共识_final.md"

with open(full, encoding='utf-8') as f:
    lines = f.read().splitlines()

# 1) 去页面标记
body = [ln for ln in lines if not ln.strip().startswith('<!-- PAGE')]

# 2) 定位正文起点【摘要】与终点（特邀指导专家 之前）
start_idx = next(i for i, ln in enumerate(body) if '【摘要】' in ln)
end_idx = next(i for i, ln in enumerate(body) if '特邀指导专家' in ln)
body = body[start_idx:end_idx]

# 3) 清理 front matter / 元数据行：基金项目/实践指南注册/DOI/收稿/引用本文/·专家共识·
#    并去除本文自引块（PDF 以浮动文本插在引言中段，如"协同创新共同体，等. …[J]. 中华妇产科杂志…DOI:…"），
#    以 DOI 与本文件引用标题为识别键
clean = []
skip_meta = False
for ln in body:
    s = ln.strip()
    if s.startswith('基金项目：') or s.startswith('实践指南注册：'):
        continue
    if s.startswith('DOI：') or s.startswith('收稿日期') or s.startswith('引用本文：'):
        continue
    if s == '·专家共识·':
        continue
    if '10.3760/cma.j.cn112141-20240618-00346' in s:            # 自引 DOI 行
        continue
    if '[J]. 中华妇产科杂志' in s and '遗传咨询专家共识' in s:   # 自引标题行
        continue
    clean.append(ln)

# 4) 替换 图1 图片引用行为流程图文字
fig_text = (
"图1　胚胎植入前遗传学检测（PGT）遗传咨询流程\n"
"【PGT前咨询】各科疾病诊断→遗传咨询门诊就诊（生育史、家系信息及样本采集、染色体或基因检测）；"
"非遗传门诊转诊夫妇到专业的遗传咨询门诊；根据需要可选择相应专科进一步确诊疾病→遗传检测结果解读、生育风险评估"
"→符合PGT适应证→仍可自愿选择是否放弃PGT改选自然妊娠→辅助生殖风险评估（促排卵周期、胚胎培养、囊胚滋养层细胞活检、"
"PGT检测，包括检测范围及技术局限性）\n"
"【PGT后咨询】PGT检测结果解读→无可移植胚胎（遗传咨询后进新周期或其他选择）；有可移植胚胎（优先移植各项指标符合要求的胚胎；"
"携带者胚胎或者嵌合胚胎移植；不移植）→胚胎移植（遗传风险程度相似，优先移植形态学等级较高的胚胎）\n"
"【产前咨询】流产（流产物遗传分析、结果解读及遗传咨询）；临床妊娠（产前筛查、产前诊断）；"
"未妊娠（二次移植或再进一周期）→发现异常产科处理、再次遗传咨询门诊就诊\n"
"【产后咨询】活产→新生儿筛查、体检等→正常，常规随访；异常，专科就诊"
)
# 5) 流程图文字放在"二、PGT遗传咨询的伦理原则"之前（即流程图紧随"遗传咨询流程。见图1。"之后）；
#    原图注行"图1　…流程"删掉（文字已插入正文位置）
out = []
for ln in clean:
    s = ln.strip()
    if s.startswith('图1') and '流程' in s and '【PGT' not in s:
        continue  # 删原图注行
    if s == '二、PGT遗传咨询的伦理原则':
        out.append(fig_text)   # 在伦理原则标题前插入流程图文字
    out.append(ln)

final_text = '\n'.join(out) + '\n'
with open(final, 'w', encoding='utf-8') as f:
    f.write(final_text)

print('final MD written, chars:', len(final_text))
print('lines:', final_text.count('\n'))
# 输出首尾确认
print('--- HEAD ---')
print('\n'.join(final_text.splitlines()[:6]))
print('--- TAIL ---')
print('\n'.join(final_text.splitlines()[-6:]))
