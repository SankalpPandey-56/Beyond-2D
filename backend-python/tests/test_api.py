import asyncio
import base64
import io
import json
import os
import unittest

from fastapi import HTTPException, UploadFile
from starlette.requests import Request

from app.api.routes import (
    _is_valid_image_bytes,
    analyze_floorplan,
    export_glb,
    export_obj,
    health_check,
    list_presets,
)


def _json_request(payload: dict) -> Request:
    raw = json.dumps(payload).encode("utf-8")

    async def receive():
        return {"type": "http.request", "body": raw, "more_body": False}

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/test",
        "headers": [(b"content-type", b"application/json")],
    }
    return Request(scope, receive)


class TestBeyond2DAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "floorplans", "04_suburban_3bhk_villa.png")
        )

    def test_health(self):
        body = asyncio.run(health_check())
        self.assertEqual(body["status"], "healthy")

    def test_list_presets(self):
        body = asyncio.run(list_presets())
        self.assertEqual(len(body["presets"]), 10)

    def test_image_signature_validation(self):
        self.assertFalse(_is_valid_image_bytes(b""))
        self.assertFalse(_is_valid_image_bytes(b"not-a-real-image-payload"))
        self.assertTrue(_is_valid_image_bytes(b"\x89PNG\r\n\x1a\n12345678"))
        self.assertTrue(_is_valid_image_bytes(b"\xff\xd8\xff\xe012345678"))

    def test_analyze_missing_payload_returns_400(self):
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(analyze_floorplan(_json_request({}), file=None))
        self.assertEqual(ctx.exception.status_code, 400)

    def test_analyze_invalid_image_returns_400(self):
        upload = UploadFile(filename="fake.png", file=io.BytesIO(b"not-a-real-image-payload"))
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(analyze_floorplan(_json_request({}), file=upload))
        self.assertEqual(ctx.exception.status_code, 400)

    def test_analyze_valid_blueprint_and_export(self):
        with open(self.sample_path, "rb") as f:
            img_bytes = f.read()

        # Run real CV pipeline (non-catalog filename)
        upload = UploadFile(filename="custom_user_plan.png", file=io.BytesIO(img_bytes))
        resp = asyncio.run(analyze_floorplan(_json_request({}), file=upload))
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.body.decode("utf-8"))
        self.assertTrue(data.get("success"))
        layout = data["layout"]
        self.assertGreater(len(layout.get("rooms", [])), 0)
        self.assertGreater(len(layout.get("walls", [])), 0)

        # Verify base64 JSON upload path too
        b64 = base64.b64encode(img_bytes).decode("utf-8")
        resp_b64 = asyncio.run(
            analyze_floorplan(_json_request({"imageBase64": b64, "fileName": "custom_b64.png"}), file=None)
        )
        self.assertEqual(resp_b64.status_code, 200)

        # Verify GLB export
        glb_res = asyncio.run(export_glb(_json_request({"layout": layout})))
        self.assertTrue(glb_res.body.startswith(b"glTF"))

        # Verify OBJ export
        obj_res = asyncio.run(export_obj(_json_request({"layout": layout})))
        self.assertIn("v ", obj_res.body.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
