# -*- coding: utf-8 -*-
"""G01 构库 Step2: 按文章结构+语义元素切分（扁平顺序边界表，支持子切片 a/b/c）"""
import io, sys, os, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

work = r"<你的工作目录>\胚胎植入前遗传咨询共识"
final_md = work + r"\胚胎植入前遗传咨询共识_final.md"
slices_dir = work + r"\slices"

with open(final_md, encoding='utf-8') as f:
    txt = f.read()

# 扁平有序边界表：(切片文件名, 首字符锚点)。切片 = txt[anchor_i : anchor_{i+1}]，最后一片到 EOF。
ORDER = [
 ("001_摘要.md",                                   "【摘要】"),
 ("002a_引言_PGT定义.md",                          "胚胎植入前遗传学检测（preimplantation"),
 ("002b_引言_对家庭影响与咨询要求.md",              "PGT 对就诊"),
 ("003_PGT遗传咨询流程.md",                        "PGT遗传咨询的流程与伦理原则"),
 ("004_图1_PGT遗传咨询流程.md",                    "图1　胚胎植入前遗传学检测（PGT）遗传咨询流程"),
 ("005_伦理原则.md",                               "二、PGT遗传咨询的伦理原则"),
 ("005a_伦理原则_续.md",                           "8. 保密原则"),
 ("006_PGT禁忌证.md",                              "PGT禁忌证"),
 ("007_PGT前遗传咨询_第1条.md",                    "1. 告知夫妇遗传病的性质"),
 ("008_PGT前遗传咨询_第2-4条.md",                  "2. 对患者遗传分析报告"),
 ("009_PGT前遗传咨询_第5-8条.md",                  "5. PGT 及其后续胚胎检测等待期间"),
 ("010a_PGT前遗传咨询_第9条.md",                   "9. 活检取材只有数个细胞"),
 ("010b_PGT前遗传咨询_第10-11条.md",               "10. PGT 有助于降低流产风险"),
 ("011_PGT前遗传咨询_第12-14条.md",                "12. 选择PGT‑M 进行人白细胞抗原"),
 ("012_PGT-A适应证.md",                            "一、PGT‑A"),
 ("013_PGT-A遗传咨询_技术.md",                     "2. 遗传咨询："),
 ("014a_PGT-A遗传咨询_移植.md",                    "（4）检测结果为整倍体的胚胎"),
 ("014b_PGT-A遗传咨询_嵌合移植1.md",               "（5）对于嵌合型胚胎的移植"),
 ("014c_PGT-A遗传咨询_嵌合移植2.md",               "③优先选择移植单条或2 条染色体低比例嵌"),
 ("015_PGT-M适应证.md",                            "二、PGT‑M"),
 ("016a_PGT-M适应证_特殊情况1.md",                 "（5）特殊情况："),
 ("016b_PGT-M适应证_特殊情况2.md",                 "②夫妇双方中一方为患者且致病基因变异为"),
 ("016c_PGT-M适应证_特殊情况3.md",                 "④对于分类为致病性或可能致病性的CNV"),
 ("016d_PGT-M适应证_特殊情况4.md",                 "⑥对于新生儿筛查可早发现及可治疗的遗传"),
 ("017_PGT-M遗传咨询_总则与家系.md",               "2. 遗传咨询：实施PGT‑M 前"),
 ("018_PGT-M遗传咨询_隐性X连锁.md",                "（4）常染色体隐性遗传病家系"),
 ("019_PGT-M遗传咨询_生殖腺嵌合.md",               "（8）对于临床上高度怀疑为生殖腺嵌合的夫"),
 ("020_PGT-M遗传咨询_HLA配型.md",                  "（11）对于HLA 配型需求的家系"),
 ("021a_PGT-M遗传咨询_近亲等1.md",                 "（12）对于既成事实的近亲结婚家系"),
 ("021b_PGT-M遗传咨询_近亲等2.md",                 "（15）对于某些无法在胚胎期实现靶基因致病"),
 ("022_PGT-SR适应证.md",                           "三、PGT‑SR"),
 ("023_PGT-SR遗传咨询_配子与检测.md",              "2. 遗传咨询："),
 ("024_PGT-SR遗传咨询_区分与样本.md",              "（3）涉及6、7、11、14、15、20 号染色体的UPD"),
 ("025a_PGT-SR遗传咨询_性染色体.md",               "（8）涉及X 染色体的结构异常"),
 ("025b_PGT-SR遗传咨询_移植倒位.md",               "（10）夫妇双方应慎重考虑并作出是否移植携"),
 ("026_PGT后遗传咨询.md",                          "PGT后遗传咨询"),
 ("027a_产前遗传咨询_1-2.md",                      "产前遗传咨询"),
 ("027b_产前遗传咨询_羊穿CVS.md",                  "3. 妊娠中期的羊膜腔穿刺"),
 ("027c_产前遗传咨询_4-5.md",                      "4. 经过PGT‑A筛选的整倍体胚胎"),
 ("028_产后遗传咨询.md",                           "产后遗传咨询"),
 ("029_总结.md",                                   "总"),
]

# 章节名（用于 [来源] 行）
CHAP = {
 "001_摘要.md":"摘要", "002a_引言_PGT定义.md":"引言(PGT定义)", "002b_引言_对家庭影响与咨询要求.md":"引言(影响与咨询要求)",
 "003_PGT遗传咨询流程.md":"一、PGT遗传咨询的流程", "004_图1_PGT遗传咨询流程.md":"图1 PGT遗传咨询流程",
 "005_伦理原则.md":"二、伦理原则(1-7)", "005a_伦理原则_续.md":"二、伦理原则(8-10)", "006_PGT禁忌证.md":"PGT禁忌证",
 "007_PGT前遗传咨询_第1条.md":"PGT前遗传咨询(1)", "008_PGT前遗传咨询_第2-4条.md":"PGT前遗传咨询(2-4)",
 "009_PGT前遗传咨询_第5-8条.md":"PGT前遗传咨询(5-8)", "010a_PGT前遗传咨询_第9条.md":"PGT前遗传咨询(9)",
 "010b_PGT前遗传咨询_第10-11条.md":"PGT前遗传咨询(10-11)", "011_PGT前遗传咨询_第12-14条.md":"PGT前遗传咨询(12-14)",
 "012_PGT-A适应证.md":"一、PGT-A 适应证", "013_PGT-A遗传咨询_技术.md":"一、PGT-A 遗传咨询(技术)",
 "014a_PGT-A遗传咨询_移植.md":"一、PGT-A 遗传咨询(移植)", "014b_PGT-A遗传咨询_嵌合移植1.md":"一、PGT-A 遗传咨询(嵌合移植①-②)", "014c_PGT-A遗传咨询_嵌合移植2.md":"一、PGT-A 遗传咨询(嵌合移植③-⑥)",
 "015_PGT-M适应证.md":"二、PGT-M 适应证",
 "016a_PGT-M适应证_特殊情况1.md":"二、PGT-M 适应证·特殊情况(①)",
 "016b_PGT-M适应证_特殊情况2.md":"二、PGT-M 适应证·特殊情况(②③)",
 "016c_PGT-M适应证_特殊情况3.md":"二、PGT-M 适应证·特殊情况(④⑤)",
 "016d_PGT-M适应证_特殊情况4.md":"二、PGT-M 适应证·特殊情况(⑥⑦)",
 "017_PGT-M遗传咨询_总则与家系.md":"二、PGT-M 遗传咨询(总则与家系)",
 "018_PGT-M遗传咨询_隐性X连锁.md":"二、PGT-M 遗传咨询(隐性/X连锁)",
 "019_PGT-M遗传咨询_生殖腺嵌合.md":"二、PGT-M 遗传咨询(生殖腺嵌合)",
 "020_PGT-M遗传咨询_HLA配型.md":"二、PGT-M 遗传咨询(HLA配型)",
 "021a_PGT-M遗传咨询_近亲等1.md":"二、PGT-M 遗传咨询(近亲等12-14)",
 "021b_PGT-M遗传咨询_近亲等2.md":"二、PGT-M 遗传咨询(近亲等15-16)",
 "022_PGT-SR适应证.md":"三、PGT-SR 适应证",
 "023_PGT-SR遗传咨询_配子与检测.md":"三、PGT-SR 遗传咨询(配子与检测)",
 "024_PGT-SR遗传咨询_区分与样本.md":"三、PGT-SR 遗传咨询(区分与样本)",
 "025a_PGT-SR遗传咨询_性染色体.md":"三、PGT-SR 遗传咨询(性染色体8-9)",
 "025b_PGT-SR遗传咨询_移植倒位.md":"三、PGT-SR 遗传咨询(移植与小片段倒位)",
 "026_PGT后遗传咨询.md":"PGT后遗传咨询", "027a_产前遗传咨询_1-2.md":"产前遗传咨询(1-2)",
 "027b_产前遗传咨询_羊穿CVS.md":"产前遗传咨询(3 羊穿/CVS)", "027c_产前遗传咨询_4-5.md":"产前遗传咨询(4-5)",
 "028_产后遗传咨询.md":"产后遗传咨询", "029_总结.md":"总结",
}

guide = "胚胎植入前遗传学检测的遗传咨询专家共识 2024 59(12)"

# 清空旧切片目录，重建
if os.path.isdir(slices_dir):
    for f in os.listdir(slices_dir):
        os.remove(os.path.join(slices_dir, f))
else:
    os.makedirs(slices_dir)

# 逐片切分（游标顺序定位）
cursor = 0
total = 0
pos_list = []
for i, (fname, anchor) in enumerate(ORDER):
    pos = txt.find(anchor, cursor)
    if pos < 0:
        raise SystemExit(f"ANCHOR NOT FOUND: {fname} <- {anchor!r} @cursor {cursor}")
    pos_list.append(pos)
    cursor = pos + len(anchor)
# 最后一片到 EOF
pos_list.append(len(txt))

for i, (fname, anchor) in enumerate(ORDER):
    start = pos_list[i]
    end = pos_list[i+1]
    body = txt[start:end]
    # 切片序号（含字母）：如 002a -> "002a"
    seq = fname.split('_', 1)[0]
    head = f"[来源]G01-{seq} | {guide} | {CHAP[fname]}"
    with open(os.path.join(slices_dir, fname), 'w', encoding='utf-8') as f:
        f.write(head + '\n' + body)
    total += len(body)
    print(f"  {fname}: {len(body)} chars")

print(f"slices: {len(ORDER)} total_body_chars: {total}")
print("final chars:", len(txt))
