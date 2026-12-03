"""Cold-start setup and controlled configuration writes through the HTTP API."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import PropertyMock, patch

from aiohttp.test_utils import TestClient, TestServer

from api_support import APIAppTestCase, server
from environment_config import read_config, setup_key
from server_settings import ServerSettings
from studio_environment import StudioEnvironment


class EnvironmentSetupTest(APIAppTestCase):
    async def asyncSetUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.settings = ServerSettings(None, self.root / "data", self.root / "web")
        state = patch.dict("os.environ", {"H3_STATE_DIR": str(self.root / "settings")})
        state.start()
        self.addCleanup(state.stop)
        diagnostics = patch.object(StudioEnvironment, "check")
        diagnostics.start()
        self.addCleanup(diagnostics.stop)
        engine = SimpleNamespace(family=None, unet=None)
        self.settings.web_dist.mkdir()
        (self.settings.web_dist / "index.html").write_text("Studio")
        app = server.make_app(self.settings, engine=engine, start_worker=False, manage_environment=True)
        self.store, self.worker = app["store"], app["worker"]
        self.environment = app["environment"]
        self.client = TestClient(TestServer(app))
        await self.client.start_server()

    async def test_missing_configuration_keeps_web_online_and_blocks_inference(self):
        self.assertEqual((await self.client.get("/environment")).status, 200)
        health = await (await self.client.get("/api/health")).json()
        self.assertTrue(health["setup_required"])
        status = await (await self.client.get("/api/environment")).json()
        self.assertTrue(status["admin"])
        self.assertIn("ComfyUI", status["issue"])
        self.assertEqual(status["runtimes"][0]["id"], "audio-cpp-runtime")
        self.assertEqual(status["default_paths"], {
            "audio_cpp_dir": str(self.settings.data / "audio_cpp_runtime"),
            "audio_tools_dir": str(self.settings.data / "audio_tools"),
        })
        response = await self.client.post("/api/jobs", data={"prompt": "Moon over water"})
        self.assertEqual(response.status, 503)
        self.assertEqual((await response.json())["environment_url"], "/environment")
        self.assertEqual(self.store.queued_ids(), [])

    async def test_save_is_private_and_waits_for_active_jobs(self):
        values = self.environment.configuration()
        values.update(comfyui=str(self.root / "ComfyUI"), python=str(self.root / "venv/bin/python"))
        path = "/api/environment/configuration"
        for headers in ({"Origin": "http://other.invalid"}, {"Host": "studio.invalid"}):
            self.assertEqual((await self.client.post(path, json=values, headers=headers)).status, 403)
        self.assertTrue(setup_key())
        self.assertEqual(read_config(), {})
        self.worker.running_id = "active"
        self.assertEqual((await self.client.post(path, json=values)).status, 409)
        self.worker.running_id = None
        self.assertEqual((await self.client.post(path, json={**values, "data": "relative"})).status, 400)
        response = await self.client.post(path, json=values)
        self.assertEqual(response.status, 202)
        self.assertTrue((await response.json())["restarting"])
        self.assertEqual(read_config()["comfyui"], str(Path(values["comfyui"]).resolve()))
        self.assertEqual((self.root / "settings/settings.json").stat().st_mode & 0o777, 0o600)

    async def test_audio_placeholders_report_defaults_even_with_custom_paths(self):
        self.environment.settings = replace(
            self.settings,
            comfyui=self.root / "runtimes/ComfyUI",
            audio_cpp_dir=self.root / "custom-audio-cpp",
        )
        status = await (await self.client.get("/api/environment")).json()
        self.assertEqual(status["configuration"]["audio_cpp_dir"], str(self.root / "custom-audio-cpp"))
        self.assertEqual(status["default_paths"]["audio_cpp_dir"], str(self.root / "runtimes/audio_cpp"))

    async def test_audio_runtime_install_uses_its_own_bundle(self):
        with (
            patch.object(StudioEnvironment, "supported_host", new_callable=PropertyMock, return_value=True),
            patch.object(self.environment.models, "prepare") as prepare,
        ):
            target = "/api/environment/install/audio-cpp-runtime"
            self.assertEqual((await self.client.post(target, json={"source": "huggingface"})).status, 202)
            prepare.assert_called_once_with("audio-cpp-runtime", "huggingface")
            self.assertEqual((await self.client.post("/api/environment/install/driver", json={})).status, 409)
            self.assertEqual((await self.client.post("/api/models/audio-cpp-runtime/prepare")).status, 404)
