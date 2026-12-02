# -*- coding: utf-8 -*-
"""把 wildcards 里的短语库按维度整理成组合用的片段池。

用法：
  python tools/build_fragments.py --dir "F:/ai/.../wildcards" --out data/fragments.json.gz

产物结构：{"服装": ["..."], "发型": ["..."], ...}
"""
import argparse
import glob
import gzip
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 维度 -> 片段文件（支持通配，相对 wildcards 目录；** 表示递归子目录）
MAP = {
    "场景": ["场地/**/*.txt"],
    "服装": ["连衣裙.txt", "上半身服装.txt", "长裤.txt", "极美服装（多种风格）.txt"],
    "发型": ["发型.txt", "发色.txt"],
    "鞋履": ["鞋类.txt"],
    "姿态": ["姿势.txt"],
    "光线": ["灯光.txt", "素人灯光.txt"],
    "表情": ["视线方向.txt", "面部表情_v10.txt"],
    "妆容": ["妆容.txt"],
}

MIN_LEN = 3
MAX_LEN = 400


def read_frags(path):
    out = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for ln in f:
            ln = ln.strip().lstrip("\ufeff")
            if not ln or ln.startswith("#"):
                continue
            # Easy-Use 的场地词库带 --> ... <-- 包裹，去掉
            if ln.startswith("-->"):
                ln = ln[3:].strip()
            if ln.endswith("<--"):
                ln = ln[:-3].strip()
            ln = ln.strip(" ,，")
            # 跳过带 __占位符__ / {a|b} 动态语法的行，拼进提示词会残缺
            if "__" in ln or "{|" in ln or "{{" in ln:
                continue
            if not (MIN_LEN <= len(ln) <= MAX_LEN):
                continue
            out.append(ln)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", default="data/fragments.json.gz")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    pools = {}
    print("=" * 60)
    for dim, patterns in MAP.items():
        seen = set()
        frags = []
        for pat in patterns:
            for path in sorted(glob.glob(os.path.join(a.dir, pat), recursive=True)):
                got = 0
                for fr in read_frags(path):
                    k = fr.lower()
                    if k in seen:
                        continue
                    seen.add(k)
                    frags.append(fr)
                    got += 1
                print(f"  {dim:<4} <- {os.path.basename(path):<34} +{got}")
        if frags:
            pools[dim] = frags
            print(f"  {dim} 合计 {len(frags)} 条")

    raw = json.dumps(pools, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    gz = gzip.compress(raw, 6)
    print("=" * 60)
    print("维度 :", {k: len(v) for k, v in pools.items()})
    print(f"总片段 {sum(len(v) for v in pools.values())} 条 | JSON {len(raw)/1024:.0f} KB | gzip {len(gz)/1024:.0f} KB")

    if a.dry_run:
        print("dry-run，未写文件")
        return
    out = a.out if os.path.isabs(a.out) else os.path.join(ROOT, a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with gzip.open(out, "wb", compresslevel=6) as f:
        f.write(raw)
    print("已写入:", out)


if __name__ == "__main__":
    main()
