# -*- coding: utf-8 -*-
"""生成 MANIFEST.json：逐文件 sha256 前 16 位 + 字节数。

用法：
  python tools/make_manifest.py              # 从工作区算（默认）
  python tools/make_manifest.py --from-git   # 从 HEAD 的 git 对象算（推荐，跨平台一致）

为什么要 --from-git：Windows 工作区可能是 CRLF，仓库里存的是 LF；按工作区算出的哈希
到了 Linux 检出就会全不一致。按 git 对象算，算的就是别人 clone 下来拿到的那串字节。

MANIFEST.json 自身不入表（算了会自指，永远对不上）。
"""
import hashlib, json, os, subprocess, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from_git = "--from-git" in sys.argv

files = {}
if from_git:
    out = subprocess.check_output(["git", "-c", "core.quotepath=false", "-C", root, "ls-tree", "-r", "--name-only", "HEAD"])
    for rel in out.decode("utf-8").splitlines():
        if rel == "MANIFEST.json":
            continue
        b = subprocess.check_output(["git", "-c", "core.quotepath=false", "-C", root, "cat-file", "blob", "HEAD:" + rel])
        files[rel] = {"sha256_16": hashlib.sha256(b).hexdigest()[:16], "size": len(b)}
else:
    skip_dirs = {".git", "__pycache__", ".idea", ".vscode"}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in skip_dirs]
        for fn in sorted(fns):
            if fn == "MANIFEST.json" or os.path.splitext(fn)[1] in (".pyc", ".pyo"):
                continue
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, root).replace("\\", "/")
            with open(p, "rb") as f:
                b = f.read()
            files[rel] = {"sha256_16": hashlib.sha256(b).hexdigest()[:16], "size": len(b)}

out_obj = {"version": "1.0.0", "count": len(files), "hash": "sha256[:16]", "source": "git" if from_git else "worktree", "files": files}
with open(os.path.join(root, "MANIFEST.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(out_obj, f, ensure_ascii=False, indent=2)
    f.write("\n")
print("MANIFEST.json：%d 个文件（%s）" % (len(files), out_obj["source"]))
