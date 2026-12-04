# 指南到知识库（guide-to-kb）

把一篇临床指南 PDF 拆成"一个房间"：**切片逐字忠实原文、每个语义元素带来源戳、读的时候先看索引再看原文**。
配套四个技能（建库 / 读库 / 探针质检 / 逐字还原校验）和一支只认契约的自检脚本。

适合谁：手上有一批指南、共识、规范，想让自己（或 agent）在回答时**能指回原文第几节**，而不是凭记忆复述。

> 本仓自带一间 `G00` 示例房，是**虚构**的演示文本，不对应任何真实指南，不得作为医学依据引用。删掉它即为空库。

## 它解决什么问题

大模型读指南有三个常见毛病：把整篇塞进上下文（贵且召回粗）、读个摘要就下结论（不可追溯）、改写原文（对不回原句）。
房间化知识库把这三件事拆开：

- **切**：一篇指南 = 一个房间（`GXX`），房内按语义元素切成 ≤500 token 的片，片名带三位序号。
- **戳**：每个元素一个来源戳 `GXX:SXXX:SE-XXX`（房间:主切片:元素），戳埋在原文里，跨片元素的续片列进 `slice_ids`。
- **读**：总索引定房间 → 房间索引定元素 → 主片取原文；续片只在主片不够时补读。
- **查**：`tools/verify_lib.py` 只按契约验真伪，不信任何建库脚本的自述。

## 快速开始

```bash
python tools/verify_lib.py          # 期望：0 ERROR / 0 WARN
python tools/recall_test.py --probes library/G00/recall_probes.json --lib library --top 3
```

第二条跑的是探针回放：拿 5 条"应该命中原片"的问题去撞库，看 Hit@1 / MRR 是否贴着 1.0。示例房当前 Hit@1 = 1.0、MRR = 1.0。

## 目录

```
skills/
  guide-to-kb/         建库主技能（PDF→MD→切片→索引→闸门→探针）
    scripts/templates/G01 G02   两间真实房间的参考实现（写法样板，路径是占位）
  guide-to-kb-en/      英文指南版本（英文原文切片为权威层，中文译文为检索层）
  kb-reader/           读库技能（S0–S4 导航、呈现保真、拒答规则）
  kb-recall-tester/    探针回放质检（Hit@1 / MRR / 拒答率）
  fidelity-check/      逐字还原校验（源 PDF ↔ 转换后 MD）
library/               库本体：index_total.json + GXX/{index, slices/, recall_probes.json}
tools/                 只依赖标准库的校验工具
docs/契约.md            切片与索引的字段契约、戳的四种落位错误
```

## 造自己的房间

1. 指南 PDF 转文本、清洗，得到 `*_pdf_clean.txt` 与逐字还原过的 `*_final.md`；
2. 按 `skills/guide-to-kb/SKILL.md` 的语义元素表切分，每片首行写 `[来源]...`，元素主片埋 `[src:GXX:SXXX:SE-XXX]`；
3. 写 `index_GXX.json` 与 `recall_probes.json`，在 `index_total.json` 登记；
4. `python tools/verify_lib.py <你的 lib>` 跑到 0 ERROR 再开始读。

`skills/guide-to-kb/scripts/templates/` 里两套脚本是真实项目的参考实现：`work = ...` 是占位路径，复用时只改这一行；`ORDER`（切片边界）与 `EL`（语义元素）是每篇指南人工设计的，不能跨指南照抄。

## 设计取舍

- **原文不进仓**。仓库只带虚构示例房；真实指南的切片属第三方版权，请在自己机器上建库，别提交上来。
- **索引与切片双写是故意的**。索引给人（和 agent）导航，切片给检索与引用；两者由自检对齐，任一漂移就报错。
- **续片不重复埋戳**。一个元素只在主片埋一次戳，避免同一结论出现两个"来源"。
- **自检不依赖建库脚本**。脚本可能被改、被丢；契约不会。

## 许可

代码与文档 MIT。`library/G00` 为虚构示例文本，随 MIT 一并使用；第三方指南原文不在本仓。

## 工具清单（tools/）

| 脚本 | 作用 |
|---|---|
| `verify_lib.py` | 库结构自检：房间登记、戳格式与落位、孤儿片、anchors、探针引用（9 项） |
| `recall_test.py` | 探针回放：Hit@1 / MRR / 随机基线 / 拒答率 |
| `contract_check.py` | 索引 schema + 元素类型字典校验 |
| `index_stamp_slice_check.py` | 戳与切片的一致性检查 |
| `reconstruct_check.py` | 切片拼回全文与 `_final.md` 逐字比对 |
| `parity_check.py` | 清洗文本 ↔ 定稿文本的差异核对 |
| `index_coverage_check.py` | 索引覆盖率（元素是否覆盖全文） |
| `element_dict_check.py` | 元素 type ∈ 字典 + 缺类检查 |
| `granularity_check.py` | 该拆未拆的粗粒度元素检查 |
| `slice_stats.py` | 片长 / 空片 / 片数统计 |
| `mutation_check.py` | 故障注入：故意改坏库，验证闸门真能拦住 |
