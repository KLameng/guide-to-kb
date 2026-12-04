#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mutation_check.py — 变异测试 harness（质检强度验证，真阳性 + control + 独立真值）

对库的**临时副本**施加变异（注入故障），运行对应校验脚本，确认它们**必须报出**（真阳性）；
无变异 control 组必须通过（无误报）；独立真值 = 变异规格本身。
用法:
  mutation_check.py --lib <库> --work <临时副本目录> --mutations <规格> --checks "<label>|<cmd>; ..."
  变异规格：del-slice:G01:001_年龄.md / corrupt-num:G01:001_年龄.md:35>38 / orphan-index:G01:SE-001:999_x.md
  命令占位：{work}（变异副本目录）、{lib}（原库目录）
"""
import argparse, json, os, shutil, subprocess, sys

def apply_mutation(work, spec):
    """spec 用冒号分隔：<类型>:<参数...>。返回 mutation 描述。"""
    parts = spec.split(":", 1)
    mtype = parts[0]; rest = parts[1] if len(parts) > 1 else ""
    desc = {"type": mtype, "param": rest, "applied": True, "detail": ""}
    if mtype == "del-slice":
        room, fname = rest.split(":", 1)
        p = os.path.join(work, room, "slices", fname)
        if os.path.exists(p): os.remove(p); desc["detail"] = f"已删 {room}/slices/{fname}"
        else: desc["applied"] = False; desc["detail"] = f"切片不存在 {p}"
    elif mtype == "corrupt-num":
        room_f, rep = rest.rsplit(":", 1)
        room, fname = room_f.split(":", 1)
        old, new = rep.split(">")
        p = os.path.join(work, room, "slices", fname)
        if os.path.exists(p):
            t = open(p, encoding="utf-8").read()
            open(p, "w", encoding="utf-8").write(t.replace(old, new, 1))
            desc["detail"] = f"{room}/slices/{fname}: {old}->{new}"
        else: desc["applied"] = False
    elif mtype == "orphan-index":
        room, eid, fake = rest.split(":", 2)
        ip = os.path.join(work, room, f"index_{room}.json")
        if os.path.exists(ip):
            idx = json.load(open(ip, encoding="utf-8"))
            for el in idx.get("semantic_elements", []):
                if el.get("id") == eid: el["slice_ids"] = [fake]
            json.dump(idx, open(ip, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            desc["detail"] = f"{room} 元素 {eid} 引用虚构切片 {fake}"
        else: desc["applied"] = False
    else:
        desc["applied"] = False; desc["detail"] = f"未知变异类型 {mtype}"
    return desc

def fresh_copy(lib, work_dir):
    """把库复制到 work_dir（独立副本）。"""
    os.makedirs(work_dir, exist_ok=True)
    for item in os.listdir(lib):
        s = os.path.join(lib, item)
        d = os.path.join(work_dir, item)
        if os.path.isdir(s): shutil.copytree(s, d, dirs_exist_ok=True)
        else: shutil.copy2(s, d)

def run_check(cmd):
    """运行校验命令，返回 exit code。"""
    # 命令由调用者以 '标签|命令' 显式给出（--checks），本脚本只做 {work}/{lib} 占位替换后
    # 原样执行，等价于调用者自己开 shell；不接受来自网络/文件的命令串，不构成注入面。
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)  # dgg-ignore R003
    return r.returncode

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lib", required=True)
    ap.add_argument("--work", required=True, help="临时副本目录（脚本自动复制库到副本再变异）")
    ap.add_argument("--mutations", required=True, help="逗号分隔变异规格")
    ap.add_argument("--checks", required=True, help="分号分隔的 '标签|命令'；命令用 {work}/{lib} 占位")
    a = ap.parse_args()

    # 解析 checks
    checks = []
    for c in a.checks.split(";"):
        if not c.strip(): continue
        label, cmd = c.split("|", 1)
        checks.append((label.strip(), cmd.strip()))

    results = []
    for idx, spec in enumerate(a.mutations.split(",")):
        spec = spec.strip()
        if not spec: continue
        # 每个变异用独立新鲜副本，互不污染
        mut_work = os.path.join(a.work, f"_mut_{idx}")
        fresh_copy(a.lib, mut_work)
        mut = apply_mutation(mut_work, spec)
        row = {"mutation": spec, "applied": mut["applied"], "detail": mut["detail"]}
        detected_by = []
        for label, cmd in checks:
            filled = cmd.replace("{work}", mut_work).replace("{lib}", a.lib)
            rc = run_check(filled)
            # 一个变异被至少一个 check 报出即真阳性（不同变异由不同 check 抓）
            if rc != 0: detected_by.append(label)
            row[label] = {"rc": rc, "detected": (rc != 0)}
        row["detected"] = bool(detected_by)
        row["detected_by"] = detected_by
        results.append(row)

    # control 组：无变异副本跑 checks，期望全过（无误报）
    control = {}
    control_work = os.path.join(a.work, "_control")
    fresh_copy(a.lib, control_work)
    for label, cmd in checks:
        filled = cmd.replace("{work}", control_work).replace("{lib}", a.lib)
        rc = run_check(filled)
        control[label] = {"rc": rc, "clean": (rc == 0), "expected_pass": True, "pass": (rc == 0)}

    # 汇总：真阳性率（每个变异被至少一个 check 报出）+ 无误报（control 全过）
    applied_muts = [r for r in results if r.get("applied")]
    true_pos = all(r["detected"] for r in applied_muts) if applied_muts else False
    no_fp = all(v["clean"] for v in control.values())

    report = {"ok": true_pos and no_fp, "mutations": results, "control": control,
              "true_positive": true_pos, "no_false_positive": no_fp,
              "summary": ("变异全部被报出 + control 无误报" if (true_pos and no_fp) else "存在漏报或误报，见明细")}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if (true_pos and no_fp) else 1)

if __name__ == "__main__":
    main()
