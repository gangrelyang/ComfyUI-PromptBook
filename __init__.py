"""ComfyUI-PromptBook — 写真提示词图鉴

把 7443 条提示词库做成 ComfyUI 原生节点：搜索、标签筛选、随机抽样、一键写入。
"""
from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
from . import server  # noqa: F401  注册 API 路由

WEB_DIRECTORY = "./web"

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"]

print("[PromptBook] 提示词图鉴已加载")
