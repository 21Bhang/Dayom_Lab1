from nuer_app.routes import *
from unittest.mock import Mock
import unittest


class Tests(unittest.TestCase):
    def test_check_health_status(self):
        self.assertEqual(get(Mock(), HEALTH)[0], 200)

    def test_show_unready_empty_service(self):
        self.assertFalse(health(Mock(models={}))["ready"])

    def test_show_installed_service_readiness(self):
        self.assertTrue(health(Mock(models={"v4": 1}))["ready"])

    def test_check_catalog_envelope(self):
        m = Mock()
        m.catalog.return_value = []
        self.assertEqual(catalog(m), {"models": []})

    def test_return_catalog_status(self):
        self.assertEqual(get(Mock(), CATALOG)[0], 200)

    def test_reject_get_chat(self):
        self.assertEqual(get(Mock(), CHAT)[0], 404)

    def test_reject_post_health(self):
        self.assertEqual(post(Mock(), HEALTH, {})[0], 404)

    def test_reject_unknown_paths(self):
        self.assertEqual(get(Mock(), "/bad"), missing())

    def test_structure_api_errors(self):
        self.assertEqual(error("x"), {"error": "x"})

    def test_forward_request_exactly_once(self):
        m = Mock()
        post(m, CHAT, {"a": 2})
        m.complete.assert_called_once_with({"a": 2})

    def test_avoid_invoking_generation_for_a_misdirected_request(self):
        service = Mock()
        self.assertEqual(post(service, CATALOG, {})[0], 404)
        service.complete.assert_not_called()
