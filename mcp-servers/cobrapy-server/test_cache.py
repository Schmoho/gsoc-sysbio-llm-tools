"""Offline HTTP tests for the COBRApy server's in-memory model cache."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

import server


class ModelCacheTests(unittest.TestCase):
    def setUp(self):
        self.client = server.app.test_client()
        self.cache = self.enterContext(patch.object(server, "model_cache", {}))
        self.model = SimpleNamespace(
            name="Example", reactions=[1, 2], metabolites=[1], genes=[], compartments={}
        )

    def test_empty_cache(self):
        response = self.client.get("/models")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"cached_models": 0, "models": []})
        self.assertEqual(self.client.get("/health").get_json()["cached_models"], 0)

    @patch("server.load_model")
    def test_loaded_model_is_listed_under_requested_id(self, load_model):
        load_model.return_value = self.model
        response = self.client.post("/tools/load_model", json={"model_id": "sample"})
        self.assertEqual(response.status_code, 200)
        load_model.assert_called_once_with("sample")

        listing = self.client.get("/models").get_json()
        self.assertEqual(listing["cached_models"], 1)
        self.assertEqual(
            listing["models"],
            [
                {
                    "model_id": "sample",
                    "name": "Example",
                    "reactions": 2,
                    "metabolites": 1,
                    "genes": 0,
                }
            ],
        )
        self.assertEqual(self.client.get("/health").get_json()["cached_models"], 1)

    def test_delete_only_removes_requested_model(self):
        self.cache.update(first=self.model, second=self.model)
        response = self.client.delete("/models/first")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["success"])
        listing = self.client.get("/models").get_json()
        self.assertEqual(listing["cached_models"], 1)
        self.assertEqual([item["model_id"] for item in listing["models"]], ["second"])
        self.assertEqual(self.client.get("/health").get_json()["cached_models"], 1)

    def test_unknown_model_returns_404_and_preserves_cache(self):
        self.cache["saved"] = self.model
        response = self.client.delete("/models/missing")
        self.assertEqual(response.status_code, 404)
        self.assertIn("missing", response.get_json()["error"])
        self.assertEqual(self.cache, {"saved": self.model})
