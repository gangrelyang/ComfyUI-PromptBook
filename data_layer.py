# -*- coding: utf-8 -*-
"""数据层：加载、索引、检索、随机抽样。纯标准库，无第三方依赖。"""
import gzip
import glob
import json
import os
import random
import threading

_DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "prompts.json.gz")
# 用户自行扩充的词条，与主库合并；重新导入主库不会覆盖它
_EXTRA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "extra.json")
# 批量导入的整包词库（如 wildcards 导出的 gzip），目录下的 *.json / *.json.gz 全部合并
_BULK_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "extra")
# 维度片段池（由 tools/build_fragments.py 从 wildcards 生成），供组合节点拼装
_FRAG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fragments.json.gz")

_FRAGMENTS = {"loaded": False, "data": {}}


def load_fragments():
    """{"服装": ["..."], ...}；文件缺失时返回空字典"""
    if _FRAGMENTS["loaded"]:
        return _FRAGMENTS["data"]
    data = {}
    try:
        with gzip.open(_FRAG_FILE, "rt", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            data = {k: [str(x) for x in v] for k, v in raw.items() if v}
    except Exception:
        data = {}
    _FRAGMENTS["data"] = data
    _FRAGMENTS["loaded"] = True
    return data


class PromptStore:
    def __init__(self, path=_DATA_FILE):
        self.path = path
        self.items = []
        self.lc = []
        self.index = {}          # dim -> {value -> [idx]}
        self._lock = threading.Lock()
        self._loaded = False

    # ---------- 加载 ----------
    def load(self):
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            if not os.path.exists(self.path):
                raise FileNotFoundError(
                    f"数据集缺失: {self.path}\n请运行 python tools/import_html.py --src <你的html>"
                )
            with gzip.open(self.path, "rt", encoding="utf-8") as f:
                self.items = json.load(f)
            self.items.extend(self._load_extra())
            self.items.extend(self._load_bulk())
            self.lc = [it["t"].lower() for it in self.items]
            idx = {}
            for i, it in enumerate(self.items):
                for dim, vals in it["g"].items():
                    d = idx.setdefault(dim, {})
                    for v in vals:
                        d.setdefault(v, []).append(i)
            self.index = idx
            self._loaded = True

    @staticmethod
    def _clean_items(raw):
        """把 [{"t":..,"g":{..}}] 规范化，丢掉残缺项"""
        out = []
        for it in raw if isinstance(raw, list) else []:
            if not isinstance(it, dict):
                continue
            t = str(it.get("t") or "").strip()
            g = it.get("g") or {}
            if not t or not isinstance(g, dict):
                continue
            gg = {}
            for k, vs in g.items():
                vals = vs if isinstance(vs, list) else [vs]
                vals = [str(v).strip() for v in vals if str(v).strip()]
                if vals:
                    gg[str(k)] = vals
            if gg:
                out.append({"t": t, "g": gg})
        return out

    def _load_extra(self):
        """读取 data/extra.json（用户扩充词条），格式 [{"t": "...", "g": {"场景": ["咖啡馆"]}}]"""
        if not os.path.exists(_EXTRA_FILE):
            return []
        try:
            with open(_EXTRA_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception:
            return []
        return self._clean_items(raw)

    def _load_bulk(self):
        """读取 data/extra/ 下的整包词库（*.json / *.json.gz），用于批量导入的 wildcards"""
        if not os.path.isdir(_BULK_DIR):
            return []
        out = []
        for path in sorted(glob.glob(os.path.join(_BULK_DIR, "*.json"))
                           + glob.glob(os.path.join(_BULK_DIR, "*.json.gz"))):
            try:
                if path.endswith(".gz"):
                    with gzip.open(path, "rt", encoding="utf-8") as f:
                        raw = json.load(f)
                else:
                    with open(path, "r", encoding="utf-8") as f:
                        raw = json.load(f)
            except Exception:
                continue
            out.extend(self._clean_items(raw))
        return out

    @property
    def total(self):
        self.load()
        return len(self.items)

    # ---------- 元信息 ----------
    def stats(self):
        self.load()
        dims = {k: sorted(v.keys()) for k, v in self.index.items()}
        order = ["分级", "主体", "场景", "服装", "姿态", "构图", "光线",
                 "发型", "腿部", "鞋履", "敏感点"]
        ordered = [(k, dims[k]) for k in order if k in dims]
        ordered += [(k, dims[k]) for k in dims if k not in order]
        return {
            "total": len(self.items),
            "dims": [{"name": k, "values": v} for k, v in ordered],
        }

    # ---------- 检索 ----------
    def _filter_set(self, tags):
        """tags: {dim: [values]}  同维度取并集，跨维度取交集"""
        self.load()
        if not tags:
            return None
        result = None
        for dim, vals in tags.items():
            if not vals:
                continue
            d = self.index.get(dim, {})
            s = set()
            for v in vals:
                s.update(d.get(v, ()))
            result = s if result is None else (result & s)
            if not result:
                return set()
        return result

    def search(self, q="", tags=None, exclude=None, offset=0, limit=40):
        self.load()
        base = self._filter_set(tags or {})
        ex = self._filter_set(exclude or {})
        tokens = [t for t in q.lower().split() if t]

        if base is None:
            pool = range(len(self.items))
        else:
            pool = sorted(base)

        hits = []
        for i in pool:
            if ex and i in ex:
                continue
            if tokens:
                lc = self.lc[i]
                if not all(tok in lc for tok in tokens):
                    continue
            hits.append(i)

        n = len(hits)
        page = hits[offset:offset + limit]
        return {
            "total": n,
            "offset": offset,
            "items": [self._brief(i) for i in page],
        }

    def _brief(self, i):
        t = self.items[i]["t"]
        return {
            "i": i,
            "p": t[:180] + ("…" if len(t) > 180 else ""),
            "n": len(t),
            "g": self.items[i]["g"],
        }

    def get(self, i):
        self.load()
        if not (0 <= i < len(self.items)):
            return None
        it = self.items[i]
        return {"i": i, "t": it["t"], "g": it["g"]}

    # ---------- 随机 ----------
    def random_pick(self, seed=None, tags=None, exclude=None, count=1):
        self.load()
        base = self._filter_set(tags or {})
        ex = self._filter_set(exclude or {})
        pool = list(range(len(self.items))) if base is None else sorted(base)
        if ex:
            pool = [i for i in pool if i not in ex]
        if not pool:
            return []
        rnd = random.Random(seed if seed is not None else random.randrange(1 << 30))
        count = max(1, min(count, len(pool)))
        return [i for i in rnd.sample(pool, count)]

    # ---------- 筛选条件字符串 ----------
    @staticmethod
    def parse_filter(s):
        """'分级:安全S|擦边G; 场景:窗边' -> {'分级':['安全S','擦边G'],'场景':['窗边']}"""
        out = {}
        if not s:
            return out
        for seg in s.replace("；", ";").replace("\n", ";").split(";"):
            seg = seg.strip()
            if not seg:
                continue
            sep = ":" if ":" in seg else ("=" if "=" in seg else None)
            if sep is None:
                continue
            k, v = seg.split(sep, 1)
            vals = [x.strip() for x in v.replace("｜", "|").split("|") if x.strip()]
            if k.strip() and vals:
                out.setdefault(k.strip(), []).extend(vals)
        return out


STORE = PromptStore()
