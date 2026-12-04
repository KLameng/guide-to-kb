# -*- coding: utf-8 -*-
"""G01 构库 Step3: 建 index_G01.json + index_total.json + 给切片埋 [src:] 戳（幂等，支持跨片元素）"""
import io, sys, json, os, re, hashlib
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

work = r"<你的工作目录>\胚胎植入前遗传咨询共识"
final_md = work + r"\胚胎植入前遗传咨询共识_final.md"
slices_dir = work + r"\slices"
room = "G01"
guide_name = "胚胎植入前遗传学检测的遗传咨询专家共识"
year = 2024
ver = "59(12)"
topic = "PGT遗传咨询"

with open(final_md, encoding='utf-8') as f:
    final_text = f.read()

# 语义元素（扁平、有序）: (主片及其覆盖片列表, element, type, anchor)
# 主片 = 列表首文件；anchor 必须存在于主片；跨片元素 slice_ids 含全部覆盖片
EL = [
 (["001_摘要.md"],"摘要·PGT定义概要","定义术语","【摘要】"),
 (["002a_引言_PGT定义.md"],"PGT定义与PGT-A/M/SR","定义术语","胚胎植入前遗传学检测（preimplantation"),
 (["002b_引言_对家庭影响与咨询要求.md"],"PGT对就诊家庭影响与各阶段咨询要求","遗传咨询流程","PGT 对就诊"),
 (["003_PGT遗传咨询流程.md"],"PGT遗传咨询流程（总则）","遗传咨询流程","PGT遗传咨询的流程与伦理原则"),
 (["004_图1_PGT遗传咨询流程.md"],"图1·PGT遗传咨询流程图","遗传咨询流程","图1　胚胎植入前遗传学检测（PGT）遗传咨询流程"),
 (["005_伦理原则.md"],"PGT遗传咨询伦理原则（1-7）","其他","1. 自愿原则"),
 (["005a_伦理原则_续.md"],"PGT遗传咨询伦理原则（8-10）","其他","8. 保密原则"),
 (["006_PGT禁忌证.md"],"PGT禁忌证（4条）","禁忌证","1. 遗传变异致病性按照美国医学遗传学"),
 (["007_PGT前遗传咨询_第1条.md"],"PGT前咨询-遗传病性质与生殖方案","风险沟通","1. 告知夫妇遗传病的性质"),
 (["008_PGT前遗传咨询_第2-4条.md"],"PGT前咨询-变异判定与VUS/携带者筛查/获卵数","风险沟通","2. 对患者遗传分析报告"),
 (["009_PGT前遗传咨询_第5-8条.md"],"PGT前咨询-自然妊娠/活检/单胚移植/检测范围","风险沟通","5. PGT 及其后续胚胎检测等待期间"),
 (["010a_PGT前遗传咨询_第9条.md"],"PGT前咨询-活检局限/产前诊断必要性与准确性","风险沟通","9. 活检取材只有数个细胞"),
 (["010b_PGT前遗传咨询_第10-11条.md"],"PGT前咨询-流产风险与家族成员遗传风险","风险沟通","10. PGT 有助于降低流产风险"),
 (["011_PGT前遗传咨询_第12-14条.md"],"PGT前咨询-HLA/女性单基因病/心理精神","风险沟通","12. 选择PGT‑M 进行人白细胞抗原"),
 (["012_PGT-A适应证.md"],"PGT-A适应证-女方高龄AMA(≥38岁)","年龄阈值","（1）女方高龄"),
 (["012_PGT-A适应证.md"],"PGT-A适应证-反复种植失败RIF","适应证","（2）反复种植失败"),
 (["012_PGT-A适应证.md"],"PGT-A适应证-复发性流产RSA","适应证","（3）复发性流产"),
 (["013_PGT-A遗传咨询_技术.md"],"PGT-A咨询-核型分析与技术局限/分辨率","实验室检测方法","2. 遗传咨询："),
 (["014a_PGT-A遗传咨询_移植.md"],"PGT-A咨询-整倍体选择与非整倍体不移植","风险沟通","（4）检测结果为整倍体的胚胎"),
 (["014b_PGT-A遗传咨询_嵌合移植1.md","014c_PGT-A遗传咨询_嵌合移植2.md"],"PGT-A咨询-嵌合型胚胎移植原则(6条)","风险沟通","（5）对于嵌合型胚胎的移植"),
 (["015_PGT-M适应证.md"],"PGT-M适应证-单基因病","适应证","（1）单基因病"),
 (["015_PGT-M适应证.md"],"PGT-M适应证-线粒体病","适应证","（2）线粒体病"),
 (["015_PGT-M适应证.md"],"PGT-M适应证-HLA配型","适应证","（3）HLA配型"),
 (["015_PGT-M适应证.md"],"PGT-M适应证-高外显遗传易感","适应证","（4）具有高外显性的严重的遗传易感性"),
 (["016a_PGT-M适应证_特殊情况1.md"],"PGT-M适应证-特殊情况-新发变异患儿","适应证","①夫妇双方已生育一个携带新发致病基因变"),
 (["016b_PGT-M适应证_特殊情况2.md"],"PGT-M适应证-特殊情况-新发变异无法建单体","适应证","②夫妇双方中一方为患者且致病基因变异为"),
 (["016b_PGT-M适应证_特殊情况2.md"],"PGT-M适应证-特殊情况-VUS倾向致病(4~5分)","适应证","③对于综合评估为临床意义不明"),
 (["016c_PGT-M适应证_特殊情况3.md"],"PGT-M适应证-特殊情况-CNV超分辨率","适应证","④对于分类为致病性或可能致病性的CNV"),
 (["016c_PGT-M适应证_特殊情况3.md"],"PGT-M适应证-特殊情况-甲基化异常(PWS)","适应证","⑤对于Prader‑Willi 综合征等涉及甲基化异常"),
 (["016d_PGT-M适应证_特殊情况4.md"],"PGT-M适应证-特殊情况-新生儿可筛可治遗传病","适应证","⑥对于新生儿筛查可早发现及可治疗的遗传"),
 (["016d_PGT-M适应证_特殊情况4.md"],"PGT-M适应证-特殊情况-多种单基因病","适应证","⑦针对携带或罹患多于1 种单基因病的家系"),
 (["017_PGT-M遗传咨询_总则与家系.md"],"PGT-M咨询-总则/专科诊断与家系图谱","遗传咨询流程","2. 遗传咨询：实施PGT‑M 前"),
 (["017_PGT-M遗传咨询_总则与家系.md"],"PGT-M咨询-检测范围告知","风险沟通","（2）启动PGT 周期前需告知夫妇"),
 (["017_PGT-M遗传咨询_总则与家系.md"],"PGT-M咨询-常显/X连锁显性不移植","风险沟通","（3）常染色体显性遗传病及X 连锁显性遗传病"),
 (["018_PGT-M遗传咨询_隐性X连锁.md"],"PGT-M咨询-常隐遗传病胚胎选择","风险沟通","（4）常染色体隐性遗传病家系"),
 (["018_PGT-M遗传咨询_隐性X连锁.md"],"PGT-M咨询-X连锁隐性遗传病","风险沟通","（5）对于X 连锁隐性遗传病家系"),
 (["018_PGT-M遗传咨询_隐性X连锁.md"],"PGT-M咨询-X连锁以基因筛选为主","风险沟通","（6）针对X 连锁遗传病应以基因筛选为主"),
 (["018_PGT-M遗传咨询_隐性X连锁.md"],"PGT-M咨询-单基因病合并染色体异常","风险沟通","（7）对于单基因病合并染色体异常"),
 (["019_PGT-M遗传咨询_生殖腺嵌合.md"],"PGT-M咨询-生殖腺嵌合","风险沟通","（8）对于临床上高度怀疑为生殖腺嵌合的夫"),
 (["019_PGT-M遗传咨询_生殖腺嵌合.md"],"PGT-M咨询-女性新发变异携带","风险沟通","（9）对于女性为携带新发变异的家系"),
 (["019_PGT-M遗传咨询_生殖腺嵌合.md"],"PGT-M咨询-动态致病变异重复阈值","风险沟通","（10）对于具有重复不稳定性的动态致病变异"),
 (["020_PGT-M遗传咨询_HLA配型.md"],"PGT-M咨询-HLA配型及成功率","风险沟通","（11）对于HLA 配型需求的家系"),
 (["021a_PGT-M遗传咨询_近亲等1.md"],"PGT-M咨询-近亲结婚家系","风险沟通","（12）对于既成事实的近亲结婚家系"),
 (["021a_PGT-M遗传咨询_近亲等1.md"],"PGT-M咨询-联合PGT-A/SR","风险沟通","（13）对于PGT‑M 联合PGT‑SR 或PGT‑A 的家"),
 (["021a_PGT-M遗传咨询_近亲等1.md"],"PGT-M咨询-成年发病外显不全","风险沟通","（14）对于成年时期发病、外显不全等疾病家"),
 (["021b_PGT-M遗传咨询_近亲等2.md"],"PGT-M咨询-无法直接检测的特殊变异","风险沟通","（15）对于某些无法在胚胎期实现靶基因致病"),
 (["021b_PGT-M遗传咨询_近亲等2.md"],"PGT-M咨询-女方遗传病患者耐受评估","风险沟通","（16）女方为遗传病患者时需评估身体状况"),
 (["022_PGT-SR适应证.md"],"PGT-SR适应证","适应证","夫妇任一方或双方携带染色体结构异常"),
 (["023_PGT-SR遗传咨询_配子与检测.md"],"PGT-SR咨询-配子比例/技术局限(4Mb)","风险沟通","（1）两条染色体相互易位"),
 (["024_PGT-SR遗传咨询_区分与样本.md"],"PGT-SR咨询-UPD印记疾病","风险沟通","（3）涉及6、7、11、14、15、20 号染色体的UPD"),
 (["024_PGT-SR遗传咨询_区分与样本.md"],"PGT-SR咨询-区分正常/携带型与风险","风险沟通","（4）应充分告知所采用的检测技术是否能够区"),
 (["024_PGT-SR遗传咨询_区分与样本.md"],"PGT-SR咨询-易位新发/遗传型判定样本","风险沟通","（5）PGT‑SR 可能需要夫妇双方中平衡易位携"),
 (["024_PGT-SR遗传咨询_区分与样本.md"],"PGT-SR咨询-复杂重排获胚率降低/断裂点重组","风险沟通","（6）当夫妇双方均为染色体结构异常携带者"),
 (["025a_PGT-SR遗传咨询_性染色体.md"],"PGT-SR咨询-X染色体结构异常","风险沟通","（8）涉及X 染色体的结构异常"),
 (["025a_PGT-SR遗传咨询_性染色体.md"],"PGT-SR咨询-Y染色体结构异常","风险沟通","（9）涉及Y 染色体的结构异常"),
 (["025b_PGT-SR遗传咨询_移植倒位.md"],"PGT-SR咨询-移植决定与小片段倒位不选SR","风险沟通","（10）夫妇双方应慎重考虑并作出是否移植携"),
 (["026_PGT后遗传咨询.md"],"PGT后遗传咨询（6条）","遗传咨询流程","1. 告知胚胎的检测结果和遗传疾病的风险"),
 (["027a_产前遗传咨询_1-2.md"],"产前遗传咨询-侵入性产前诊断必要性与验证","遗传咨询流程","1. 经过PGT胚胎移植妊娠后"),
 (["027b_产前遗传咨询_羊穿CVS.md"],"产前遗传咨询-羊膜腔穿刺与CVS选择","遗传咨询流程","3. 妊娠中期的羊膜腔穿刺"),
 (["027c_产前遗传咨询_4-5.md"],"产前遗传咨询-NIPT与PGT后综合诊断","遗传咨询流程","4. 经过PGT‑A筛选的整倍体胚胎"),
 (["028_产后遗传咨询.md"],"产后遗传咨询（3条）","随访","1. 对PGT后生育的子代进行随访"),
 (["029_总结.md"],"总结","其他","总"),
]

# 分配 SE id + src_stamp（src_stamp 用主片 3 位序号；SE 唯一）
se_seq = 0
semantic_elements = []
for slices, element, etype, anchor in EL:
    se_seq += 1
    se_id = f"SE-{se_seq:03d}"
    main_file = slices[0]
    base_num = re.match(r'^(\d{3})', main_file).group(1)
    stamp = f"G01:S{base_num}:{se_id}"
    semantic_elements.append({
        "id": se_id, "element": element, "type": etype,
        "slice_ids": slices, "anchor": anchor, "src_stamp": stamp
    })

# 埋戳（幂等）：先剥旧戳，再按元素 anchor 在主片首次出现处插入
SRC_RE = re.compile(r'\[src:G\d{2,}:S\d{3,}:SE-\d{3,}\]')
stamps_by_file = {}   # file -> [(stamp, anchor)]
for (slices, element, etype, anchor), se in zip(EL, semantic_elements):
    main_file = slices[0]
    stamps_by_file.setdefault(main_file, []).append((se["src_stamp"], anchor))

for fname, items in stamps_by_file.items():
    path = os.path.join(slices_dir, fname)
    with open(path, encoding='utf-8') as f:
        content = f.read()
    nl = content.find('\n')
    head = content[:nl]
    body = content[nl+1:]
    body = SRC_RE.sub('', body)          # 去旧戳
    for stamp, anchor in items:
        ai = -1; tried = anchor
        while ai < 0 and len(tried) > 0:
            ai = body.find(tried)
            if ai < 0:
                tried = tried[:-1]
        if ai < 0:
            raise SystemExit(f"ANCHOR MISS in {fname}: {anchor!r}")
        body = body[:ai] + f"[src:{stamp}]" + body[ai:]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(head + '\n' + body)

content_hash = hashlib.sha256(final_text.encode('utf-8')).hexdigest()
index_room = {
  "room_id": room,
  "guide": {"name": guide_name, "org": "中国遗传学会遗传咨询分会等", "year": year, "version": ver, "language": "zh"},
  "semantic_elements": semantic_elements,
  "source_base": f"[来源]{room}",
  "content_hash": content_hash
}
with open(work + rf"\index_{room}.json", 'w', encoding='utf-8') as f:
    json.dump(index_room, f, ensure_ascii=False, indent=2)

idx_total_path = work + r"\index_total.json"
if os.path.exists(idx_total_path):
    with open(idx_total_path, encoding='utf-8') as f:
        idx_total = json.load(f)
else:
    idx_total = {"library_id": "pgc-kb", "version": "1.0.0",
                 "generated_at": "2026-10-25T00:00:00+08:00", "rooms": []}
idx_total["rooms"] = [r for r in idx_total["rooms"] if r.get("room_id") != room]
idx_total["rooms"].append({
  "room_id": room, "guide": guide_name, "year": year, "topic": topic,
  "element_count": len(semantic_elements), "status": "current", "version": ver
})
with open(idx_total_path, 'w', encoding='utf-8') as f:
    json.dump(idx_total, f, ensure_ascii=False, indent=2)

print("semantic_elements:", len(semantic_elements))
print("stamped files:", len(stamps_by_file))
print("content_hash:", content_hash[:16], "...")
print("index_G01.json + index_total.json written")
