import os
import unittest
from app.services.pipeline import execute_floor_plan_pipeline


class TestRealFloorPlanSample(unittest.TestCase):
    def test_real_plan_sample(self):
        sample_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "assets", "perfect_floorplan.png")
        )
        if not os.path.exists(sample_path):
            self.skipTest(f"Sample file not found at {sample_path}")

        with open(sample_path, "rb") as f:
            img_bytes = f.read()

        result = execute_floor_plan_pipeline(img_bytes, "external_real_blueprint.png")

        self.assertTrue(result["success"])
        layout = result["layout"]
        self.assertGreaterEqual(layout["dimensions"]["width"], 6.0)
        self.assertGreaterEqual(layout["dimensions"]["length"], 6.0)
        self.assertGreaterEqual(len(layout["rooms"]), 3)
        self.assertGreaterEqual(len(layout["walls"]), 6)

        ext_walls = [w for w in layout["walls"] if w["isExterior"]]
        self.assertGreaterEqual(len(ext_walls), 4)

        diag = result["diagnostics"]
        self.assertGreater(len(diag["semanticImageBase64"]), 1000)
        self.assertGreater(len(diag["overlayImageBase64"]), 1000)


if __name__ == "__main__":
    unittest.main()
