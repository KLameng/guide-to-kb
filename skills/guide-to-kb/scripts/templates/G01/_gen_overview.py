# -*- coding: utf-8 -*-
import json, io, sys, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
work = r"<你的工作目录>\胚胎植入前遗传咨询共识"
idx = json.load(open(os.path.join(work, "lib", "G01", "index_G01.json"), encoding='utf-8'))
lines = ["# G01 房间语义元素总览（闸门一审阅）", "",
         "指南：%s · %s · %s" % (idx["guide"]["name"], idx["guide"]["year"], idx["guide"]["version"]), "",
         "语义元素数：%d ｜ 切片数：41 ｜ src 前缀：%s" % (len(idx["semantic_elements"]), idx["source_base"]), "",
         "| SE | 语义元素 | 类型 | 切片 | 锚点 |", "|---|---|---|---|---|"]
for e in idx["semantic_elements"]:
    sl = ", ".join(e["slice_ids"])
    lines.append("| %s | %s | %s | %s | `%s` |" % (e["id"], e["element"], e["type"], sl, e["anchor"]))
open(os.path.join(work, "G01_元素总览_闸门一.md"), "w", encoding='utf-8').write("\n".join(lines))
print("overview written, elements:", len(idx["semantic_elements"]))
