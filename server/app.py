"""MiniMax-H3 Studio HTTP entry point and application wiring."""

import asyncio
import logging
import signal
from aiohttp import web
from h3_engine import H3Engine
from h3_jobs import JobStore
from model_catalog import LEGACY_PRESETS
from server_settings import ServerSettings
from job_worker import Worker
from http_api import system, jobs, submissions, frontend, video_exports
from tls_certs import build_ssl_context


def make_app(settings=None, engine=None, *, start_worker=True):
    settings = settings or ServerSettings.from_env()
    settings.prepare_directories()
    store = JobStore(settings.data / "jobs.db")
    store.backfill_lora(LEGACY_PRESETS)
    store.fail_running("server restarted while the job was running")
    engine = (
        engine
        if engine is not None
        else H3Engine(settings.comfyui, settings.comfy_args, audio_settings=settings)
    )
    worker = Worker(store, engine, settings)
    app = web.Application(client_max_size=256 * 1024**2)
    app["settings"], app["store"], app["worker"] = settings, store, worker
    video_exports.setup(app)
    app.router.add_get("/api/health", system.health)
    app.router.add_get("/ca.crt", system.ca_cert)
    app.router.add_get("/api/presets", system.presets)
    app.router.add_get("/api/jobs", jobs.list_jobs)
    app.router.add_post("/api/jobs", submissions.create_job)
    app.router.add_get("/api/jobs/{id}", jobs.get_job)
    app.router.add_post("/api/jobs/{id}/cancel", jobs.cancel_job)
    app.router.add_post("/api/jobs/{id}/upscale", jobs.upscale_job)
    app.router.add_post("/api/upscale", jobs.upscale_upload)
    app.router.add_post("/api/unload", system.unload)
    app.router.add_post("/api/dictate", system.dictate)
    app.router.add_delete("/api/jobs/{id}", jobs.delete_job)
    for name, folder in (
        ("models3d", settings.models3d),
        ("videos", settings.videos),
        ("pictures", settings.pictures),
        ("music", settings.music),
        ("thumbs", settings.thumbs),
        ("uploads", settings.uploads),
        ("speech", settings.speech),
        ("transcripts", settings.transcripts),
        ("llm", settings.llm),
    ):
        app.router.add_static(f"/files/{name}", folder)
    app.router.add_get("/{path:.*}", frontend.frontend)

    if start_worker:

        async def start(_app):
            worker.start()

        app.on_startup.append(start)
    return app


async def run_server(app, settings):
    log = logging.getLogger("h3")
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    try:
        http_site = web.TCPSite(runner, settings.host, settings.port)
        await http_site.start()
        log.info("listening on http://%s:%d", settings.host, settings.port)

        if settings.https_enabled:
            if settings.https_port == settings.port:
                raise ValueError("H3_HTTPS_PORT must differ from H3_PORT")
            ssl_context = build_ssl_context(settings.tls_dir, extra_hosts=settings.tls_hosts)
            https_site = web.TCPSite(runner, settings.host, settings.https_port, ssl_context=ssl_context)
            await https_site.start()
            log.info("listening on https://%s:%d (CA cert at /ca.crt)", settings.host, settings.https_port)

        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop.set)
            except NotImplementedError:
                pass
        await stop.wait()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    settings = ServerSettings.from_env()
    if settings.comfyui is None:
        raise SystemExit("set H3_COMFYUI to the ComfyUI checkout")
    app = make_app(settings)
    app["worker"].engine.bootstrap()
    try:
        asyncio.run(run_server(app, settings))
    except KeyboardInterrupt:
        pass
