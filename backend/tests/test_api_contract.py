"""Mocked API contract test for the existing /api/assistant frontend contract."""
from __future__ import annotations
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import main
from fastapi.testclient import TestClient


class AssistantApiContractTests(unittest.TestCase):
    def test_agentic_response_keeps_existing_answer_contract(self):
        async def fake_require(_authorization):
            return {"id": "00000000-0000-0000-0000-000000000123"}

        async def fake_profile(_token, _account_id):
            return {"name": "Test Farmer", "location": "Test District", "state": "Uttar Pradesh", "crop": "Wheat", "land": "2", "unit": "Acres"}

        with (
            patch.object(main, "require_signed_in_user", new=AsyncMock(side_effect=fake_require)),
            patch.object(main, "load_account_profile", new=AsyncMock(side_effect=fake_profile)),
            patch.object(main, "load_memory", new=AsyncMock(return_value=({}, None))),
            patch.object(main, "save_memory", new=AsyncMock(return_value=None)),
            patch.object(main, "_gemini_generate", new=AsyncMock(return_value=("Use the crop guide as general information and confirm local practices with KVK.", "mock-model"))),
        ):
            client = TestClient(main.app)
            response = client.post(
                "/api/assistant",
                headers={"Authorization": "Bearer test-token"},
                json={"message": "How should I manage wheat crop growth?", "language": "English", "profile": {}},
            )
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertIn("answer", payload)
        self.assertIn("agentic", payload)
        self.assertIn("crop_intelligence_agent", payload["agentic"]["agents_executed"])
        self.assertTrue(payload["agentic"]["rag_enabled"])
        self.assertGreaterEqual(payload["agentic"]["rag_retrieved_count"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
