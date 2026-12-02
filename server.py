# -*- coding: utf-8 -*-
"""Web API：给前端图鉴面板提供数据"""
import json

try:
    from aiohttp import web
    from server import PromptServer
    _ROUTES = PromptServer.instance.routes
    _HAS_SERVER = True
except Exception:  # 脱离 ComfyUI 环境时（单元测试）不注册路由
    web = None
    _ROUTES = None
    _HAS_SERVER = False

from .data_layer import STORE


async def _body(request):
    try:
        return await request.json()
    except Exception:
        return {}


def _search(body):
    tags = body.get("tags") or {}
    if isinstance(tags, str):
        tags = STORE.parse_filter(tags)
    exclude = body.get("exclude")
    if isinstance(exclude, str):
        exclude = STORE.parse_filter(exclude)
    return STORE.search(
        q=body.get("q", ""),
        tags=tags,
        exclude=exclude or {},
        offset=int(body.get("offset", 0)),
        limit=min(int(body.get("limit", 40)), 200),
    )


if _HAS_SERVER:
    @_ROUTES.get("/promptbook/ping")
    async def pb_ping(request):
        return web.json_response({"ok": True, "total": STORE.total})

    @_ROUTES.get("/promptbook/stats")
    async def pb_stats(request):
        return web.json_response(STORE.stats())

    @_ROUTES.post("/promptbook/search")
    async def pb_search(request):
        return web.json_response(_search(await _body(request)))

    @_ROUTES.get("/promptbook/item/{i}")
    async def pb_item(request):
        it = STORE.get(int(request.match_info["i"]))
        if it is None:
            return web.json_response({"error": "not found"}, status=404)
        return web.json_response(it)

    @_ROUTES.post("/promptbook/random")
    async def pb_random(request):
        b = await _body(request)
        tags = b.get("tags") or {}
        if isinstance(tags, str):
            tags = STORE.parse_filter(tags)
        ex = b.get("exclude") or {}
        if isinstance(ex, str):
            ex = STORE.parse_filter(ex)
        seed = b.get("seed")
        picked = STORE.random_pick(seed=seed, tags=tags, exclude=ex,
                                   count=int(b.get("count", 1)))
        return web.json_response({"items": [STORE.get(i) for i in picked]})


__all__ = ["_search"]
