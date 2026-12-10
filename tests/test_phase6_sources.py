"""FIREGUARD AI - Phase 6 Source Registry Tests"""

import unittest
from ml.sources.registry import SourceRegistry
from ml.sources.schemas import VisualSource, SOURCE_STATUS_ONLINE, SOURCE_STATUS_OFFLINE


class TestSourceRegistry(unittest.TestCase):

    def setUp(self):
        self.registry = SourceRegistry(db_path=":memory:")

    def test_register_source(self):
        source = VisualSource(
            source_id="cam_01",
            source_type="AUTHORIZED_CAMERA",
            name="Test Camera 1",
            latitude=37.5,
            longitude=-122.0,
            status=SOURCE_STATUS_ONLINE,
        )
        result = self.registry.register(source)
        self.assertEqual(result.source_id, "cam_01")

    def test_list_sources(self):
        for i in range(3):
            self.registry.register(VisualSource(
                source_id=f"cam_{i}",
                source_type="AUTHORIZED_CAMERA",
                name=f"Camera {i}",
                enabled=True,
            ))
        sources = self.registry.list_all()
        self.assertEqual(len(sources), 3)

    def test_enable_disable(self):
        self.registry.register(VisualSource(
            source_id="cam_toggle",
            source_type="AUTHORIZED_CAMERA",
            name="Toggle Camera",
            enabled=True,
        ))
        result = self.registry.set_enabled("cam_toggle", False)
        self.assertFalse(result.enabled)
        result = self.registry.set_enabled("cam_toggle", True)
        self.assertTrue(result.enabled)

    def test_update_status(self):
        self.registry.register(VisualSource(
            source_id="cam_status",
            source_type="AUTHORIZED_CAMERA",
            name="Status Camera",
        ))
        result = self.registry.update_status("cam_status", SOURCE_STATUS_OFFLINE)
        self.assertEqual(result.status, SOURCE_STATUS_OFFLINE)

    def test_source_dict_no_auth(self):
        source = VisualSource(
            source_id="cam_secret",
            source_type="RTSP",
            name="Secret Camera",
            auth_config="password:secret123",
        )
        d = source.to_dict()
        self.assertNotIn("auth_config", d)
        self.assertNotIn("secret123", str(d))


if __name__ == "__main__":
    unittest.main()
