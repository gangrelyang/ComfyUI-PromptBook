# -*- coding: utf-8 -*-
"""离线自检：不启动 ComfyUI，直接验证数据层与节点逻辑。

用法：python tools/selftest.py
"""
import importlib.util
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load():
    pkg = types.ModuleType("pb")
    pkg.__path__ = [ROOT]
    sys.modules["pb"] = pkg
    for name in ("data_layer", "nodes"):
        spec = importlib.util.spec_from_file_location(f"pb.{name}", os.path.join(ROOT, f"{name}.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"pb.{name}"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["pb.data_layer"], sys.modules["pb.nodes"]


dl, nodes = _load()
S = dl.STORE

print("=" * 56)
print("1) 加载数据集")
print("   total =", S.total)

print("\n2) 元信息")
st = S.stats()
print("   维度数 =", len(st["dims"]))
for d in st["dims"][:4]:
    print(f"   {d['name']}: {len(d['values'])} 项 -> {d['values'][:4]}")

print("\n3) 纯条件检索 分级:安全S")
r = S.search(tags={"分级": ["安全S"]}, limit=3)
print("   total =", r["total"], "| 返回", len(r["items"]))
for it in r["items"]:
    print("   #%d (%d字符) %s" % (it["i"], it["n"], it["p"][:40].replace("\n", " ")))

print("\n4) 组合条件 分级:擦边G + 场景:浴室")
r2 = S.search(tags={"分级": ["擦边G"], "场景": ["浴室"]}, limit=2)
print("   total =", r2["total"])

print("\n5) 关键词检索 'backlight'")
r3 = S.search(q="backlight", exclude={"分级": ["露骨X"]}, limit=3)
print("   total =", r3["total"])

print("\n6) 随机抽样（同 seed 可复现）")
a = S.random_pick(seed=42, tags={"分级": ["安全S"]}, count=3)
b = S.random_pick(seed=42, tags={"分级": ["安全S"]}, count=3)
print("   seed=42 ->", a, "| 复现一致:", a == b)
c = S.random_pick(seed=43, tags={"分级": ["安全S"]}, count=3)
print("   seed=43 ->", c, "| 与42不同:", a != c)

print("\n7) 条件字符串解析")
f = S.parse_filter("分级:安全S|擦边G; 场景:窗边;光线=自然日光")
print("   ", f)
assert f["分级"] == ["安全S", "擦边G"] and f["场景"] == ["窗边"] and f["光线"] == ["自然日光"]

print("\n8) 节点调用")
n1 = nodes.PromptBook()
out = n1.run("hello world", "覆盖")
print("   PromptBook ->", out[0])

n2 = nodes.PromptBookRandom()
p, tg, idx = n2.run(seed=7, filters="分级:安全S", exclude="分级:露骨X", count=1)
print(f"   PromptBookRandom -> index={idx}, prompt[:40]={p[:40]!r}, tags={tg[:60]}")

n3 = nodes.PromptBookSearch()
p3, tg3, idx3 = n3.run(query="", filters="分级:安全S", exclude="分级:露骨X", offset=0)
print(f"   PromptBookSearch -> index={idx3}, len={len(p3)}")

print("\n9) 空结果保护")
p4, _, i4 = n3.run(query="zzzz_not_exist_zzzz", filters="", exclude="", offset=0)
print("   空结果返回:", repr(p4), i4)
assert p4 == "" and i4 == -1

print("\n" + "=" * 56)
print("全部自检通过 ✓")
