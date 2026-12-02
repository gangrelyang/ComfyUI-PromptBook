# -*- coding: utf-8 -*-
"""节点定义"""
import json

from .data_layer import STORE


def _tags_str(item):
    return " ".join(f"{k}:{v}" for k, vs in item["g"].items() for v in vs)


class PromptBook:
    """手动模式：前端弹出图鉴，选中的提示词写回 text。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "",
                                    "dynamicPrompts": False}),
            },
            "optional": {
                "append_mode": (["覆盖", "追加", "逗号追加"], {"default": "覆盖"}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("prompt", "tags")
    FUNCTION = "run"
    CATEGORY = "提示词图鉴"
    OUTPUT_NODE = False

    def run(self, text, append_mode="覆盖"):
        text = (text or "").strip()
        return (text, "")


class PromptBookRandom:
    """随机模式：按 seed + 筛选条件抽一条，配合队列的 seed 自增即可批量出图。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff,
                                 "control_after_generate": True}),
                "filters": ("STRING", {"multiline": True, "default": "",
                                       "tooltip": "格式：分级:安全S|擦边G; 场景:窗边"}),
                "exclude": ("STRING", {"multiline": False, "default": "分级:露骨X"}),
            },
            "optional": {
                "count": ("INT", {"default": 1, "min": 1, "max": 64}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT")
    RETURN_NAMES = ("prompt", "tags", "index")
    FUNCTION = "run"
    CATEGORY = "提示词图鉴"

    def run(self, seed, filters, exclude, count=1):
        tags = STORE.parse_filter(filters)
        ex = STORE.parse_filter(exclude)
        picked = STORE.random_pick(seed=seed, tags=tags, exclude=ex, count=count)
        if not picked:
            return ("", "", -1)
        items = [STORE.get(i) for i in picked]
        prompt = "\n".join(it["t"] for it in items)
        tags_s = " ".join(_tags_str(it) for it in items)
        return (prompt, tags_s, picked[0])


class PromptBookSearch:
    """固定模式：把检索结果按序号取一条，便于做固定套图。"""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "query": ("STRING", {"multiline": False, "default": ""}),
                "filters": ("STRING", {"multiline": False, "default": ""}),
                "exclude": ("STRING", {"multiline": False, "default": "分级:露骨X"}),
                "offset": ("INT", {"default": 0, "min": 0, "max": 100000}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT")
    RETURN_NAMES = ("prompt", "tags", "index")
    FUNCTION = "run"
    CATEGORY = "提示词图鉴"

    def run(self, query, filters, exclude, offset):
        tags = STORE.parse_filter(filters)
        ex = STORE.parse_filter(exclude)
        r = STORE.search(q=query, tags=tags, exclude=ex, offset=offset, limit=1)
        if not r["items"]:
            return ("", "", -1)
        idx = r["items"][0]["i"]
        it = STORE.get(idx)
        return (it["t"], _tags_str(it), idx)


NODE_CLASS_MAPPINGS = {
    "PromptBook": PromptBook,
    "PromptBookRandom": PromptBookRandom,
    "PromptBookSearch": PromptBookSearch,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptBook": "📖 提示词图鉴",
    "PromptBookRandom": "🎲 提示词图鉴·随机",
    "PromptBookSearch": "🔍 提示词图鉴·检索",
}
