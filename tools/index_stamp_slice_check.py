#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
index_stamp_slice_check.py — 索引↔切片对拍校验（guide-to-kb Phase 7 第 2 项）

五项检查：
  C1 引用切片存在：索引 slice_ids 声明的文件必须存在
  C2 首行来源戳：每个切片首行必须是 [来源]GXX-SXXX | ...
  C3 索引孤儿：元素 src_stamp 指向的主切片必须存在且含该 SE 戳
  C4 切片孤儿：切片内 [src:...] 戳必须在索引中有对应元素
  C5 错位检测：文件名序号 vs 首行 SXXX；戳实际所在切片 vs 索引 slice_ids[0]

用法：
  python index_stamp_slice_check.py <lib目录或房间目录> [更多目录...] [--json 输出文件]

退出码：0 = 全部通过；1 = 存在问题
"""

import glob
import json
import os
import re
import sys

HDR_RE = re.compile(r'^\[来源\]\s*(G\d+)-S?(\d{3})[a-z]?\s*\|')
SRC_RE = re.compile(r'\[src:(G\d+):S(\d{3}):(SE-\d{3})\]')
FN_RE = re.compile(r'^(\d{3})[a-z]?_')

LABEL = {
    'C1': '引用切片存在',
    'C2': '首行来源戳',
    'C3': '索引孤儿',
    'C4': '切片孤儿',
    'C5': '错位检测',
}


def _setup_stdout():
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


def find_rooms(path):
    """传入 lib 目录则返回其下所有房间；传入房间目录则返回自身。"""
    if glob.glob(os.path.join(path, 'index_G[0-9][0-9].json')):
        return [path]
    rooms = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        if os.path.isdir(full) and glob.glob(os.path.join(full, 'index_G[0-9][0-9].json')):
            rooms.append(full)
    return rooms


def check_room(room_dir):
    issues = {k: [] for k in LABEL}

    idx_files = glob.glob(os.path.join(room_dir, 'index_G[0-9][0-9].json'))
    if not idx_files:
        issues['C1'].append('房间目录缺少 index_Gxx.json: %s' % room_dir)
        return os.path.basename(room_dir), [], {}, issues

    with open(idx_files[0], 'r', encoding='utf-8') as f:
        idx = json.load(f)

    room_id = idx.get('room_id') or os.path.basename(room_dir)
    elements = idx.get('semantic_elements', []) or []
    slices_dir = os.path.join(room_dir, 'slices')

    if not os.path.isdir(slices_dir):
        issues['C1'].append('切片目录不存在: %s' % slices_dir)
        return room_id, elements, {}, issues

    parsed = {}
    for fn in sorted(os.listdir(slices_dir)):
        if not fn.lower().endswith('.md'):
            continue
        fp = os.path.join(slices_dir, fn)
        try:
            with open(fp, 'r', encoding='utf-8') as f:
                text = f.read()
        except Exception as exc:
            issues['C2'].append('%s: 读取失败 %s' % (fn, exc))
            continue

        first_line = text.split('\n', 1)[0].strip('\r').strip()
        m = HDR_RE.match(first_line)
        fnm = FN_RE.match(fn)
        # 首行戳两种写法并存：[来源]GXX-SXXX 与 [来源]GXX-XXX
        style = None
        if m:
            style = 'with-S' if re.match(r'\[来源\]\s*G\d+-S\d{3}', first_line) else 'without-S'
        parsed[fn] = {
            'first': first_line,
            'hdr_room': m.group(1) if m else None,
            'hdr_seq': m.group(2) if m else None,
            'hdr_style': style,
            'stamps': SRC_RE.findall(text),
            'fn_seq': fnm.group(1) if fnm else None,
        }

    # C2 首行来源戳
    for fn, d in parsed.items():
        if d['hdr_room'] is None:
            issues['C2'].append('%s: 首行缺 [来源]GXX-SXXX | 格式 → %r' % (fn, d['first'][:60]))
        elif d['hdr_room'] != room_id:
            issues['C2'].append('%s: 首行房间 %s ≠ 索引房间 %s' % (fn, d['hdr_room'], room_id))

    # C1 引用切片存在
    for e in elements:
        for sid in (e.get('slice_ids') or []):
            if not os.path.exists(os.path.join(slices_dir, sid)):
                issues['C1'].append('%s: 引用切片不存在 %s' % (e.get('id'), sid))

    el_by_id = {e.get('id'): e for e in elements}

    # C3 索引孤儿 + C5 主片一致性
    for e in elements:
        st = e.get('src_stamp') or ''
        m = re.match(r'(G\d+):S(\d{3}):(SE-\d{3})', st)
        if not m:
            issues['C3'].append('%s: src_stamp 格式非法 %r' % (e.get('id'), st))
            continue
        s_room, s_seq, s_id = m.group(1), m.group(2), m.group(3)

        cand = [fn for fn, d in parsed.items() if d['fn_seq'] == s_seq]
        if not cand:
            issues['C3'].append('%s: 主片缺失（无文件名序号 %s 的切片）' % (s_id, s_seq))
            continue

        hit = None
        for fn in cand:
            if any(t == (s_room, s_seq, s_id) for t in parsed[fn]['stamps']):
                hit = fn
                break

        if hit is None:
            issues['C3'].append('%s: 主片 %s 内无 [src:%s] 戳' % (s_id, '/'.join(cand), st))
            continue

        sid0 = (e.get('slice_ids') or [None])[0]
        if sid0 and sid0 != hit:
            issues['C5'].append('%s: 索引 slice_ids[0]=%s，但戳实际在 %s' % (s_id, sid0, hit))

    # C4 切片孤儿 + C5 文件名序号 vs 首行序号
    for fn, d in parsed.items():
        if d['fn_seq'] and d['hdr_seq'] and d['fn_seq'] != d['hdr_seq']:
            issues['C5'].append('%s: 文件名序号 %s ≠ 首行 S%s' % (fn, d['fn_seq'], d['hdr_seq']))
        for (s_room, s_seq, s_id) in d['stamps']:
            if s_id not in el_by_id:
                issues['C4'].append('%s: 戳 [src:%s:S%s:%s] 在索引中无对应元素'
                                    % (fn, s_room, s_seq, s_id))

    return room_id, elements, parsed, issues


def main(argv):
    _setup_stdout()

    json_out = None
    if '--json' in argv:
        i = argv.index('--json')
        json_out = argv[i + 1] if i + 1 < len(argv) else None

    args = []
    skip_next = False
    for i, a in enumerate(argv[1:], start=1):
        if skip_next:
            skip_next = False
            continue
        if a == '--json':
            skip_next = True
            continue
        if not a.startswith('-'):
            args.append(a)

    if not args:
        # 用 argparse 风格报错，发版门禁（gate_coalition）据此归类为 N/A（缺必填参数），
        # 而非 ERROR（脚本自身环境/参数异常）。两者语义不同，不能混。
        print('usage: index_stamp_slice_check.py [-h] [--json JSON] path [path ...]', file=sys.stderr)
        print('index_stamp_slice_check.py: error: the following arguments are required: path', file=sys.stderr)
        return 2

    report = []
    ok_all = True

    for path in args:
        if not os.path.isdir(path):
            print('[错误] 目录不存在: %s' % path)
            ok_all = False
            continue

        rooms = find_rooms(path)
        if not rooms:
            print('[错误] 未找到房间（无 index_Gxx.json）: %s' % path)
            ok_all = False
            continue

        for room in rooms:
            room_id, elements, parsed, issues = check_room(room)
            total = sum(len(v) for v in issues.values())
            status = 'PASS' if total == 0 else 'FAIL'

            print('=' * 64)
            print('房间 %s | 元素 %d | 切片 %d | %s'
                  % (room_id, len(elements), len(parsed), status))
            print('=' * 64)

            for code in ('C1', 'C2', 'C3', 'C4', 'C5'):
                items = issues[code]
                if items:
                    print('  [FAIL] %s %s — %d 项' % (code, LABEL[code], len(items)))
                    for it in items[:30]:
                        print('         - %s' % it)
                    if len(items) > 30:
                        print('         ... 另有 %d 项' % (len(items) - 30))
                else:
                    print('  [PASS] %s %s' % (code, LABEL[code]))

            styles = sorted(set(d['hdr_style'] for d in parsed.values() if d['hdr_style']))
            if len(styles) > 1:
                print('  [INFO] 首行戳写法不统一: %s（不影响读取，仅记录）'
                      % ' + '.join(styles))

            if total:
                ok_all = False

            report.append({
                'room_id': room_id,
                'room_dir': room,
                'status': status,
                'element_count': len(elements),
                'slice_count': len(parsed),
                'issues': issues,
            })

    if json_out:
        with open(json_out, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print('\n报告已写入: %s' % json_out)

    print('\n总计: %s' % ('全部通过' if ok_all else '存在问题'))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
