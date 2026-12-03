"""Environment settings, diagnostics and administrator-controlled installations."""

import asyncio
import secrets
from urllib.parse import urlsplit

from aiohttp import web

from environment_config import is_loopback, setup_key
from model_provision import AUDIO_RUNTIME_BUNDLE, DEFAULT_HF_SOURCE, HF_SOURCES
from audio_tools_catalog import AUK, SOULX


def environment(request):
    controller = request.app.get("environment")
    if controller is None:
        raise web.HTTPNotFound()
    return controller


def admin_access(request):
    origin = request.headers.get("Origin")
    if origin and origin != f"{request.scheme}://{request.host}":
        return False
    try:
        host = urlsplit(f"//{request.host}").hostname
    except ValueError:
        return False
    peer = request.transport.get_extra_info("peername") if request.transport else None
    if peer and isinstance(peer, tuple) and host and is_loopback(host) and is_loopback(peer[0]):
        return True
    key = request.headers.get("X-Studio-Setup-Key")
    return bool(request.secure and key and secrets.compare_digest(key.encode(), setup_key().encode()))


async def status(request):
    controller = environment(request)
    controller.check(force=request.query.get("check") == "1")
    return web.json_response(await asyncio.to_thread(controller.view, admin=admin_access(request)),
                             headers={"Cache-Control": "no-store"})


async def read_admin_payload(request):
    if not admin_access(request):
        raise web.HTTPForbidden(text='{"error":"Open Studio locally on the GPU host, or use HTTPS with the setup key."}',
                                content_type="application/json")
    if request.content_type != "application/json":
        raise web.HTTPUnsupportedMediaType()
    try:
        data = await request.json()
        if isinstance(data, dict):
            return data
    except ValueError:
        pass
    raise web.HTTPBadRequest(text='{"error":"Expected a JSON object."}', content_type="application/json")


async def save(request):
    controller = environment(request)
    values = await read_admin_payload(request)
    async with controller.guard:
        if controller.busy():
            return web.json_response({"error": "Finish active jobs and downloads before applying configuration."}, status=409)
        try:
            controller.apply(values)
        except (OSError, ValueError) as exc:
            return web.json_response({"error": str(exc)}, status=400)
    reply = {"restarting": True}
    if request.secure and (not values["https_enabled"] or values["https_port"] != controller.settings.https_port):
        host = urlsplit(f"//{request.host}").hostname
        if ":" in host:
            host = f"[{host}]"
        scheme, port = ("https", values["https_port"]) if values["https_enabled"] else ("http", controller.settings.port)
        reply["reconnect_url"] = f"{scheme}://{host}:{port}/environment"
    return web.json_response(reply, status=202)


async def install(request):
    controller = environment(request)
    values = await read_admin_payload(request)
    source = values.get("source", DEFAULT_HF_SOURCE)
    target = request.match_info["target"]
    if not isinstance(source, str) or source not in HF_SOURCES:
        return web.json_response({"error": "Choose HF Mirror or Hugging Face (official)."}, status=400)
    async with controller.guard:
        shared_runtime = target in (AUDIO_RUNTIME_BUNDLE, SOULX, AUK)
        if controller.restarting or controller.busy_installing or (not shared_runtime and controller.busy()):
            return web.json_response({"error": "Finish active jobs and downloads before changing the core environment."}, status=409)
        try:
            controller.install(target, source)
        except (OSError, ValueError) as exc:
            return web.json_response({"error": str(exc)}, status=409)
    return web.json_response({"accepted": True}, status=202)


def setup_required():
    return web.HTTPServiceUnavailable(
        text='{"error":"Check the Studio environment before starting new work.","environment_url":"/environment"}',
        content_type="application/json",
    )


def require_inference_environment(request):
    controller = request.app.get("environment")
    if controller and controller.block_inference():
        raise setup_required()


@web.middleware
async def setup_gate(request, handler):
    controller = request.app.get("environment")
    if controller is None or request.method != "POST":
        return await handler(request)
    path = request.path
    inference = path in ("/api/jobs", "/api/upscale", "/api/dictate") or path.endswith("/upscale") and path.startswith("/api/jobs/")
    download = path.startswith("/api/models/") and path.endswith("/prepare")
    if (inference and controller.block_inference()
        or download and (controller.restarting or controller.busy_installing)):
        raise setup_required()
    return await handler(request)
