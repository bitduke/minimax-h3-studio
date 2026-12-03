"""Storage diagnostics and admission while the runtime is unavailable."""

import asyncio
from aiohttp import web


async def status(request):
    controller = request.app["environment"]
    return web.json_response(await asyncio.to_thread(controller.view),
                             headers={"Cache-Control": "no-store"})


def require_inference_environment(request):
    controller = request.app.get("environment")
    if controller and controller.setup_required:
        raise web.HTTPServiceUnavailable(
            text='{"error":"Check the Studio mounts and GPU connection on the Environment page.","environment_url":"/environment"}',
            content_type="application/json",
        )
