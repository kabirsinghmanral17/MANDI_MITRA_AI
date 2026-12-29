"""Offline tests for MANDI MITRA AI agent routing, RAG and validation."""
from __future__ import annotations

import asyncio
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agentic.agents import ResourcePlanningAgent, ValidationSafetyAgent
from agentic.orchestrator import AgenticOrchestrator
from agentic.rag import KnowledgeRetriever


class AgenticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orchestrator = AgenticOrchestrator(ROOT / "knowledge_base")

    def test_at_least_five_specialized_agents_registered(self):
        self.assertGreaterEqual(len(self.orchestrator.registry), 5)
        self.assertIn("farm_analysis_agent", self.orchestrator.registry)
        self.assertIn("crop_intelligence_agent", self.orchestrator.registry)
        self.assertIn("market_research_agent", self.orchestrator.registry)
        self.assertIn("weather_intelligence_agent", self.orchestrator.registry)
        self.assertIn("resource_planning_agent", self.orchestrator.registry)
        self.assertIn("validation_safety_agent", self.orchestrator.registry)

    def test_market_request_routes_to_market_agent(self):
        plan = self.orchestrator.plan("What is the latest onion mandi price?", False)
        self.assertIn("market_research_agent", plan["selected_agents"])
        self.assertIn("validation_safety_agent", plan["selected_agents"])

    def test_nearby_mandi_request_does_not_call_government_price_agent(self):
        plan = self.orchestrator.plan("Find nearby mandi near me", False)
        self.assertNotIn("market_research_agent", plan["selected_agents"])

    def test_weather_request_routes_to_weather_agent(self):
        plan = self.orchestrator.plan("Will it rain tomorrow in my village?", False)
        self.assertIn("weather_intelligence_agent", plan["selected_agents"])

    def test_crop_image_routes_to_crop_agent(self):
        plan = self.orchestrator.plan("Check this crop photo", True)
        self.assertIn("crop_intelligence_agent", plan["selected_agents"])

    def test_rag_retrieves_existing_wheat_guide(self):
        retriever = KnowledgeRetriever(ROOT / "knowledge_base")
        results = retriever.retrieve("wheat soil water management tillering", crop_hint="Wheat")
        self.assertTrue(results)
        self.assertEqual(results[0]["crop"], "Wheat")
        self.assertIn("crop_guides.json", results[0]["source"])

    def test_resource_agent_does_not_guess_missing_inputs(self):
        result = asyncio.run(ResourcePlanningAgent().run("Calculate my farm profit", {"land": "2"}))
        self.assertFalse(result.evidence)
        self.assertIn("missing", result.summary.lower())

    def test_resource_agent_calculates_only_when_all_values_present(self):
        result = asyncio.run(ResourcePlanningAgent().run(
            "profit area 2 yield 15 price 2000 cost 12000", {}
        ))
        self.assertEqual(result.evidence[0]["gross_revenue"], 60000.0)
        self.assertEqual(result.evidence[0]["estimated_net"], 48000.0)

    def test_orchestrator_runs_tools_then_validation(self):
        calls = {"market": [], "weather": []}

        async def fake_market(**kwargs):
            calls["market"].append(kwargs)
            return {"source": "Fake AGMARKNET", "records": [{
                "market": "Test Market", "district": "Test District", "state": "Uttar Pradesh",
                "commodity": "Rice", "arrival_date": "2026-12-28", "modal_price": "2200"
            }]}

        class Place:
            latitude = 26.8
            longitude = 80.9
            name = "Test Town"

        async def fake_geocode(query):
            return Place()

        async def fake_weather(place):
            calls["weather"].append(place.name)
            return {"location": {"name": "Test Town"}, "current": {"temperature": 22}, "daily": [], "source": "Fake Weather"}

        result = asyncio.run(self.orchestrator.execute(
            message="Show rice mandi price and weather forecast",
            profile={"location": "Test District", "state": "Uttar Pradesh", "crop": "Wheat", "land": "2"},
            memory={"recent_topics": []},
            fetch_market=fake_market,
            geocode=fake_geocode,
            weather_tool=fake_weather,
        ))
        names = [item.agent for item in result["results"]]
        self.assertIn("market_research_agent", names)
        self.assertIn("weather_intelligence_agent", names)
        self.assertEqual(names[-1], "validation_safety_agent")
        self.assertEqual(calls["market"][0]["state"], "Uttar Pradesh")
        self.assertEqual(calls["market"][0]["commodity"], "Rice")
        self.assertIsNone(calls["market"][0]["district"])
        self.assertTrue(calls["weather"])

    def test_high_impact_crop_treatment_requires_human_review(self):
        result = asyncio.run(ValidationSafetyAgent().run("Which pesticide spray should I use for disease?", []))
        self.assertTrue(result.evidence[0]["human_review_required"])
        self.assertTrue(any("Human review required" in flag for flag in result.flags))


if __name__ == "__main__":
    unittest.main(verbosity=2)
