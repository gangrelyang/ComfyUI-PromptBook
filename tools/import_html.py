# -*- coding: utf-8 -*-
"""
从《写真提示词_合集》HTML 中提取数据，生成插件用的紧凑数据集。

用法:
    python tools/import_html.py --src D:\\写真提示词_合集_7443_v2.html
    python tools/import_html.py --src xxx.html --exclude 露骨X   # 生成不含 X 级的安全版
"""
import argparse
import gzip
import json
import os
import sys


def parse_html(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        s = f.read()
    key = "var DATA = "
    i = s.index(key)
    j = s.index(";\n", i)
    data = json.loads(s[i + len(key):j])
    return data["t"], data["g"]


def parse_tags(g):
    """'分级:软色情R 主体:亚洲女性' -> {'分级':['软色情R'], '主体':['亚洲女性']}"""
    out = {}
    for part in g.split(" "):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        out.setdefault(k, []).append(v)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="源 HTML 路径")
    ap.add_argument("--out", default=None, help="输出 .json.gz 路径")
    ap.add_argument("--exclude", default="", help="排除的分级值，逗号分隔，如 露骨X")
    a = ap.parse_args()

    texts, tags = parse_html(a.src)
    excl = {x.strip() for x in a.exclude.split(",") if x.strip()}

    items = []
    for t, g in zip(texts, tags):
        tg = parse_tags(g)
        if excl and set(tg.get("分级", [])) & excl:
            continue
        items.append({"t": t, "g": tg})

    out = a.out or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "data", "prompts.json.gz")
    os.makedirs(os.path.dirname(out), exist_ok=True)

    payload = json.dumps(items, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.open(out, "wb", compresslevel=9) as f:
        f.write(payload)

    dims = {}
    for it in items:
        for k, vs in it["g"].items():
            dims.setdefault(k, set()).update(vs)

    print(f"条目       : {len(items)}")
    print(f"原始体积   : {len(payload)/1048576:.1f} MB")
    print(f"压缩后     : {os.path.getsize(out)/1048576:.1f} MB")
    print(f"维度       : {len(dims)}")
    for k in sorted(dims, key=lambda x: -len(dims[x])):
        print(f"  {k:<6}: {len(dims[k])}")
    print(f"输出       : {out}")


if __name__ == "__main__":
    sys.exit(main())
