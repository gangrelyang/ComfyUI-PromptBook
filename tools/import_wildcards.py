# -*- coding: utf-8 -*-
"""把 Easy-Use wildcards 里的 txt 词库导成插件可用的额外词条。

用法：
  python tools/import_wildcards.py --dir "F:/ai/ComfyUI/custom_nodes/ComfyUI-Easy-Use/wildcards" \
      --pattern "安全级*" --out data/extra/wildcards.json.gz --dry-run

  # 去掉 --dry-run 真正写入；--min-len 过滤过短的行
"""
import argparse
import glob
import gzip
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_lines(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for ln in f:
            ln = ln.strip().lstrip("\ufeff")
            if not ln or ln.startswith("#"):
                continue
            yield ln


def norm(t):
    return re.sub(r"\s+", " ", t).strip().lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="wildcards 目录")
    ap.add_argument("--pattern", default="安全级*", help="文件名通配，如 '安全级*' 或 '*.txt'")
    ap.add_argument("--out", default="data/extra/wildcards.json.gz", help="输出文件（相对插件根目录）")
    ap.add_argument("--dim", default="来源", help="用哪个维度记录来源文件名")
    ap.add_argument("--grade", default="安全S", help="统一写入的分级值")
    ap.add_argument("--min-len", type=int, default=40, help="短于该长度的行丢弃")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.dir, a.pattern + ".txt")))
    if not files:
        files = sorted(glob.glob(os.path.join(a.dir, a.pattern)))
    if not files:
        print("没匹配到文件:", os.path.join(a.dir, a.pattern))
        return

    seen = set()
    items = []
    print("=" * 62)
    for path in files:
        label = os.path.splitext(os.path.basename(path))[0]
        n_new = n_dup = n_short = 0
        for ln in read_lines(path):
            if len(ln) < a.min_len:
                n_short += 1
                continue
            k = hashlib.md5(norm(ln).encode("utf-8")).hexdigest()
            if k in seen:
                n_dup += 1
                continue
            seen.add(k)
            items.append({"t": ln, "g": {"分级": [a.grade], a.dim: [label]}})
            n_new += 1
        print(f"{label:<46} 新增 {n_new:>6} 重复 {n_dup:>6} 过短 {n_short:>4}")

    raw = json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    gz = gzip.compress(raw, 6)
    chars = sum(len(it["t"]) for it in items)
    print("=" * 62)
    print(f"入库条数 : {len(items)}")
    print(f"正文字符 : {chars:,}")
    print(f"JSON     : {len(raw)/1024/1024:.1f} MB")
    print(f"gzip     : {len(gz)/1024/1024:.1f} MB")

    if a.dry_run:
        print("dry-run，未写文件")
        return

    out = a.out if os.path.isabs(a.out) else os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if out.endswith(".gz"):
        with gzip.open(out, "wb", compresslevel=6) as f:
            f.write(raw)
    else:
        with open(out, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, separators=(",", ":"))
    print("已写入:", out, f"({os.path.getsize(out)/1024/1024:.1f} MB)")


if __name__ == "__main__":
    main()
