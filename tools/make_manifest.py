# -*- coding: utf-8 -*-
"""生成 MANIFEST.json：逐文件 sha256 前 16 位 + 字节数。

用法：python tools/make_manifest.py [仓库根]
说明：MANIFEST.json 自身不入表（算了会自指，永远对不上）。
"""
import hashlib, json, os, sys

root = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
skip_dirs = {".git", "__pycache__", ".idea", ".vscode"}
skip_suffix = {".pyc", ".pyo"}

files = {}
for dp, dns, fns in os.walk(root):
    dns[:] = [d for d in dns if d not in skip_dirs]
    for fn in sorted(fns):
        if fn in ("MANIFEST.json",) or os.path.splitext(fn)[1] in skip_suffix:
            continue
        p = os.path.join(dp, fn)
        rel = os.path.relpath(p, root).replace("\\", "/")
        with open(p, "rb") as f:
            b = f.read()
        files[rel] = {"sha256_16": hashlib.sha256(b).hexdigest()[:16], "size": len(b)}

out = {"version": "1.0.0", "count": len(files), "hash": "sha256[:16]", "files": files}
with open(os.path.join(root, "MANIFEST.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write("\n")
print("MANIFEST.json：%d 个文件" % len(files))
