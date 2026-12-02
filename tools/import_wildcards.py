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

# 按正文关键词自动打维度标签（中英混合匹配，不区分大小写）
# 每个取值给若干关键词，命中计数排序后每维最多保留 TOP_N 个
TAG_RULES = {
    "场景": {
        "咖啡馆": ["café", "cafe", "coffee shop", "咖啡馆", "咖啡厅"],
        "图书馆": ["library", "图书馆", "书店", "bookstore"],
        "卧室": ["bedroom", "卧室", "床上", "bed"],
        "浴室": ["bathroom", "shower room", "浴室", "淋浴"],
        "办公室": ["office", "办公室", "办公桌"],
        "街道": ["street", "sidewalk", "街头", "街道", "马路"],
        "海边": ["beach", "seaside", "sand", "海边", "沙滩", "海滨"],
        "森林": ["forest", "woods", "森林", "树林"],
        "山野": ["mountain", "hill", "山间", "山野", "山谷"],
        "花园": ["garden", "flower field", "花园", "花田", "花海", "花市"],
        "天台": ["rooftop", "roof", "天台", "屋顶"],
        "楼梯": ["stair", "楼梯", "台阶"],
        "走廊": ["corridor", "hallway", "走廊", "过道"],
        "车内": ["inside the car", "car seat", "车内", "车厢"],
        "地铁": ["subway", "metro", "地铁"],
        "公园": ["park", "公园", "广场"],
        "商场": ["mall", "shopping", "商场", "购物中心", "店内"],
        "酒店": ["hotel", "酒店", "宾馆", "客房"],
        "校园": ["school", "classroom", "campus", "学校", "教室", "校园"],
        "健身房": ["gym", "fitness", "健身房"],
        "舞台": ["stage", "舞台", "后台"],
        "影棚": ["studio", "影棚", "棚拍", "background paper"],
        "室内": ["indoor", "interior", "室内", "房间里"],
        "户外": ["outdoor", "户外", "室外", "野外"],
    },
    "服装": {
        "连衣裙": ["dress", "连衣裙", "长裙", "吊带裙"],
        "衬衫": ["shirt", "衬衫"],
        "T恤": ["t-shirt", "tee", "T恤"],
        "针织衫": ["sweater", "knit", "cardigan", "针织", "毛衣"],
        "风衣": ["trench coat", "风衣"],
        "大衣": ["overcoat", "wool coat", "大衣", "呢子"],
        "夹克": ["jacket", "夹克", "外套"],
        "西装": ["suit", "blazer", "西装"],
        "卫衣": ["hoodie", "sweatshirt", "卫衣"],
        "短裤": ["shorts", "短裤"],
        "长裤": ["jeans", "trousers", "pants", "长裤", "牛仔"],
        "半身裙": ["skirt", "半身裙", "百褶"],
        "吊带": ["camisole", "tank top", "吊带"],
        "校服": ["school uniform", "校服"],
        "制服": ["uniform", "制服", "职业装"],
        "泳装": ["swimsuit", "bikini", "泳装", "比基尼"],
        "睡裙": ["nightgown", "pajama", "sleepwear", "睡裙", "睡衣"],
        "旗袍": ["cheongsam", "qipao", "旗袍"],
        "和服": ["kimono", "和服", "浴衣"],
        "背心": ["vest", "背心", "马甲"],
    },
    "光线": {
        "自然日光": ["natural light", "daylight", "sunlight", "自然光", "日光", "阳光"],
        "暖光氛围": ["warm light", "golden hour", "暖光", "暖黄", "夕阳"],
        "冷光": ["cool light", "cold light", "冷光", "蓝调"],
        "逆光轮廓光": ["backlight", "backlit", "rim light", "逆光", "轮廓光"],
        "高调白光": ["bright even", "high key", "flat light", "高调", "明亮均匀"],
        "夜景暗调": ["at night", "night ", "dim light", "low key", "夜晚", "夜景", "暗调"],
        "霓虹": ["neon", "霓虹"],
        "烛光": ["candle", "烛光"],
        "侧窗光": ["window light", "side light", "窗光", "侧光"],
    },
    "构图": {
        "全身": ["full body", "full-body", "全身"],
        "中景": ["medium shot", "mid shot", "中景"],
        "近景特写": ["close-up", "closeup", "close up", "近景", "特写"],
        "俯拍": ["from above", "high angle", "top view", "俯拍", "高角度", "俯视"],
        "低机位": ["from below", "low angle", "低机位", "低角度", "仰拍"],
        "背面视角": ["from behind", "back view", "背影", "背面", "回头看"],
        "浅景深": ["shallow depth", "bokeh", "景深", "虚化"],
    },
    "发型": {
        "长发": ["long hair", "长发", "披肩发"],
        "短发": ["short hair", "bob cut", "短发"],
        "马尾": ["ponytail", "马尾"],
        "双马尾": ["twin tails", "twintails", "双马尾"],
        "辫子": ["braid", "plait", "辫"],
        "盘发": ["bun", "updo", "盘发", "发髻"],
        "刘海": ["bangs", "fringe", "刘海"],
        "卷发": ["curly", "wavy", "卷发", "波浪"],
    },
    "鞋履": {
        "高跟鞋": ["high heel", "heels", "高跟鞋", "细跟"],
        "靴子": ["boots", "马丁靴", "靴"],
        "平底鞋": ["flat shoes", "sneakers", "小白鞋", "平底", "帆布鞋"],
    },
}
TOP_N = 3


def auto_tags(text, top_n=TOP_N):
    """按关键词命中次数给正文打分，每维保留前 top_n 个取值"""
    low = text.lower()
    out = {}
    for dim, values in TAG_RULES.items():
        scored = []
        for val, kws in values.items():
            s = 0
            for kw in kws:
                if kw in low:
                    s += 1
            if s:
                scored.append((s, val))
        if scored:
            scored.sort(key=lambda x: (-x[0], x[1]))
            out[dim] = [v for _, v in scored[:top_n]]
    return out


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
    ap.add_argument("--no-auto-tags", action="store_true", help="不按关键词自动打场景/服装/光线等维度")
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
            tags = {"分级": [a.grade], a.dim: [label]}
            if not a.no_auto_tags:
                for d, vs in auto_tags(ln).items():
                    tags.setdefault(d, vs)
            items.append({"t": ln, "g": tags})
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

    # 维度覆盖情况
    dim_count = {}
    for it in items:
        for d in it["g"]:
            dim_count[d] = dim_count.get(d, 0) + 1
    print("维度覆盖 : " + "  ".join(f"{k}:{v}" for k, v in sorted(dim_count.items(), key=lambda x: -x[1])))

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
