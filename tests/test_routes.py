"""Routes regression tests."""

from api_support import APIAppTestCase


class RoutesTests(APIAppTestCase):
    async def test_jobs_before_cursor_survives_new_jobs_and_a_deleted_boundary(self):
        old, middle, boundary, newest = [
            self.store.create(mode="t2v", prompt=prompt)
            for prompt in ("old", "middle", "boundary", "newest")
        ]
        self.store.update(middle["id"], created_at=10)
        self.store.update(boundary["id"], created_at=20)
        self.store.update(old["id"], created_at=5)
        response = await self.client.get("/api/jobs", params={"kind": "video", "limit": 2})
        self.assertEqual([job["id"] for job in await response.json()], [newest["id"], boundary["id"]])
        self.store.create(mode="t2v", prompt="new submission")
        self.store.create(mode="t2i", prompt="excluded", image_model="moss")
        self.store.delete(boundary["id"])
        response = await self.client.get(
            "/api/jobs", params={"kind": "video", "before": f"20,{boundary['id']}", "limit": 2}
        )
        self.assertEqual(response.status, 200)
        self.assertEqual([job["id"] for job in await response.json()], [middle["id"], old["id"]])
        response = await self.client.get("/api/jobs", params={"before": "nan,invalid"})
        self.assertEqual(response.status, 400)

    async def test_cancel_delete_and_upscale_routes_use_injected_paths(self):
        response = await self.client.post("/api/jobs", data=self.form(seed=42))
        job = await response.json()
        uploaded = self.settings.uploads / job["image"]
        response = await self.client.post(f"/api/jobs/{job['id']}/cancel")
        self.assertEqual(response.status, 200)
        self.assertEqual(self.store.get(job["id"])["status"], "canceled")
        response = await self.client.delete(f"/api/jobs/{job['id']}")
        self.assertEqual(response.status, 200)
        self.assertFalse(uploaded.exists())
        source = self.store.create(
            mode="t2v",
            prompt="source",
            status="done",
            video="source.mp4",
            width=960,
            height=544,
        )
        self.store.update(source["id"], status="done")
        response = await self.client.post(
            f"/api/jobs/{source['id']}/upscale",
            data={},
        )
        self.assertEqual(response.status, 201, await response.text())
        upscale = await response.json()
        self.assertEqual(upscale["source"], source["id"])
        self.assertEqual((upscale["upscaler"], upscale["preset"]), ("relayvsr", "2x"))
        response = await self.client.post(
            f"/api/jobs/{source['id']}/upscale",
            data={"upscaler": "flashvsr", "target": "1080p"},
        )
        self.assertEqual(response.status, 400)
        response = await self.client.post(
            f"/api/jobs/{source['id']}/upscale",
            data={"upscaler": "relayvsr", "target": "2x"},
        )
        self.assertEqual(response.status, 201, await response.text())
        upscale = await response.json()
        self.assertEqual((upscale["width"], upscale["height"]), (1920, 1088))
        self.assertEqual(upscale["models"]["unet"], "relayvsr_x2_lightx2v_int8_convrot.safetensors")
        response = await self.client.post(
            f"/api/jobs/{source['id']}/upscale",
            data={"upscaler": "relayvsr", "target": "4x"},
        )
        self.assertEqual(response.status, 400)
        response = await self.client.post(
            f"/api/jobs/{source['id']}/upscale",
            data={"upscaler": "relayvsr", "target": "1080p"},
        )
        self.assertEqual(response.status, 400)
        large = self.store.create(
            mode="t2v", prompt="large", video="large.mp4", width=2136, height=1200
        )
        self.store.update(large["id"], status="done")
        response = await self.client.post(
            f"/api/jobs/{large['id']}/upscale",
            data={"upscaler": "relayvsr", "target": "2x"},
        )
        self.assertEqual(response.status, 400)

    async def test_upscale_upload_queues_an_uploaded_video(self):
        import av
        import io
        import numpy as np
        from aiohttp import FormData

        buf = io.BytesIO()
        with av.open(buf, "w", format="mp4") as out:
            stream = out.add_stream("libx264", rate=24)
            stream.width, stream.height, stream.pix_fmt = 64, 48, "yuv420p"
            for _ in range(24):
                frame = av.VideoFrame.from_ndarray(np.zeros((48, 64, 3), dtype=np.uint8), format="rgb24")
                for packet in stream.encode(frame):
                    out.mux(packet)
            for packet in stream.encode():
                out.mux(packet)

        def upload(**fields):
            form = FormData()
            for k, v in fields.items():
                form.add_field(k, v)
            form.add_field("video", buf.getvalue(), filename="clip.mp4", content_type="video/mp4")
            return form

        response = await self.client.post("/api/upscale", data=upload(upscaler="relayvsr", target="2x"))
        self.assertEqual(response.status, 201, await response.text())
        job = await response.json()
        stored = self.store.get(job["id"])
        self.assertEqual(stored["mode"], "upscale")
        self.assertIsNone(stored["source"])
        self.assertTrue((self.settings.uploads / stored["input_media"]).is_file())
        self.assertEqual((job["width"], job["height"]), (128, 96))

        response = await self.client.post("/api/upscale", data={"upscaler": "relayvsr", "target": "2x"})
        self.assertEqual(response.status, 400)
        response = await self.client.post("/api/upscale", data=upload(upscaler="relayvsr", target="1080p"))
        self.assertEqual(response.status, 400)
