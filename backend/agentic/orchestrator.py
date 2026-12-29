"""Coordinator/supervisor for the MANDI MITRA AI multi-agent workflow."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Awaitable, Callable

from .agents import (
    AgentResult,
    CropIntelligenceAgent,
    FarmAnalysisAgent,
    MarketResearchAgent,
    ResourcePlanningAgent,
    ValidationSafetyAgent,
    WeatherIntelligenceAgent,
)
from .rag import KnowledgeRetriever


class AgenticOrchestrator:
    """Routes requests to six specialized agents, then validates grounded evidence."""

    MARKET_TERMS = (
        "mandi", "market price", "market rate", "sell crop", "selling price", "modal price", "crop price",
        "bhav", "mandi bhav", "fasal bech", "बेच", "मंडी", "भाव", "बाजार भाव", "कीमत",
    )
    NEARBY_ONLY_TERMS = ("nearby", "near me", "closest mandi", "nearest mandi", "पास की मंडी", "नज़दीकी मंडी", "नजदीकी मंडी")
    WEATHER_TERMS = (
        "weather", "rain", "forecast", "temperature", "humidity", "wind", "storm", "barish", "mausam",
        "मौसम", "बारिश", "तापमान", "हवा", "आंधी",
    )
    RESOURCE_TERMS = (
        "profit", "munafa", "cost", "expense", "seed quantity", "seed requirement", "irrigation water",
        "water requirement", "calculate", "calculator", "yield estimate", "लागत", "खर्च", "मुनाफा", "बीज",
        "पानी कितना", "सिंचाई",
    )
    CROP_TERMS = (
        "crop", "plant", "leaf", "disease", "pest", "soil", "fertilizer", "fertiliser", "nutrient", "seed",
        "sowing", "harvest", "wheat", "rice", "mustard", "onion", "tomato", "potato", "cotton", "maize",
        "sugarcane", "chickpea", "groundnut", "fasal", "paudha", "patti", "कीट", "रोग", "पत्ती", "फसल",
        "मिट्टी", "खाद", "बीज", "बुवाई", "कटाई",
    )

    def __init__(self, knowledge_dir: Path):
        self.retriever = KnowledgeRetriever(knowledge_dir)
        self.farm_agent = FarmAnalysisAgent()
        self.crop_agent = CropIntelligenceAgent(self.retriever)
        self.market_agent = MarketResearchAgent()
        self.weather_agent = WeatherIntelligenceAgent()
        self.resource_agent = ResourcePlanningAgent()
        self.validation_agent = ValidationSafetyAgent()
        self.registry = {
            self.farm_agent.name: self.farm_agent,
            self.crop_agent.name: self.crop_agent,
            self.market_agent.name: self.market_agent,
            self.weather_agent.name: self.weather_agent,
            self.resource_agent.name: self.resource_agent,
            self.validation_agent.name: self.validation_agent,
        }

    def plan(self, message: str, image_attached: bool = False) -> dict[str, Any]:
        """Coordinator chooses which specialist workflows are relevant to the request."""
        text = (message or "").casefold()
        selected = [self.farm_agent.name]
        reasons: dict[str, str] = {self.farm_agent.name: "Load signed-in farmer context and relevant memory."}

        if image_attached or not text or any(term in text for term in self.CROP_TERMS):
            selected.append(self.crop_agent.name)
            reasons[self.crop_agent.name] = "Retrieve crop-specific knowledge and inspect any supplied crop context/image." if image_attached else "Retrieve relevant crop and agriculture knowledge passages."
        nearby_only = any(term in text for term in self.NEARBY_ONLY_TERMS) and not any(
            term in text for term in ("price", "rate", "bhav", "भाव", "दाम", "कीमत", "sell", "बेच")
        )
        if any(term in text for term in self.MARKET_TERMS) and not nearby_only:
            selected.append(self.market_agent.name)
            reasons[self.market_agent.name] = "Fetch current government market-price observations only for a price/selling query. Nearby marketplace discovery remains in the separate OSM endpoint."
        if any(term in text for term in self.WEATHER_TERMS):
            selected.append(self.weather_agent.name)
            reasons[self.weather_agent.name] = "Fetch a current local forecast using the saved farm location."
        if any(term in text for term in self.RESOURCE_TERMS):
            selected.append(self.resource_agent.name)
            reasons[self.resource_agent.name] = "Calculate only from values explicitly supplied by the farmer or saved profile."
        # General farming questions should get crop-knowledge retrieval by default.
        if len(selected) == 1:
            selected.append(self.crop_agent.name)
            reasons[self.crop_agent.name] = "Default to retrieval for general farming questions; disclose if no passage matches."
        selected.append(self.validation_agent.name)
        reasons[self.validation_agent.name] = "Validate source availability, missing inputs, tool errors and high-impact topics."
        return {
            "supervisor": "coordinator_supervisor_agent",
            "selected_agents": selected,
            "plan_reasons": reasons,
            "sequence": ["plan", "specialist_tool_workflows", "validation", "final_response", "memory_update"],
        }

    async def execute(
        self,
        *,
        message: str,
        profile: dict[str, Any],
        memory: dict[str, Any],
        fetch_market: Callable[..., Awaitable[dict[str, Any]]],
        geocode: Callable[[str], Awaitable[Any]],
        weather_tool: Callable[[Any], Awaitable[dict[str, Any]]],
        image_attached: bool = False,
    ) -> dict[str, Any]:
        plan = self.plan(message, image_attached=image_attached)
        selected = plan["selected_agents"]
        tasks: list[Awaitable[AgentResult]] = []
        # Farm context is always run first because the other agents use its values.
        farm_result = await self.farm_agent.run(message, profile, memory)
        results: list[AgentResult] = [farm_result]

        pending: list[Awaitable[AgentResult]] = []
        for agent_name in selected:
            if agent_name == self.crop_agent.name:
                pending.append(self.crop_agent.run(message, profile, image_attached=image_attached))
            elif agent_name == self.market_agent.name:
                pending.append(self.market_agent.run(message, profile, fetch_market))
            elif agent_name == self.weather_agent.name:
                pending.append(self.weather_agent.run(profile, geocode, weather_tool))
            elif agent_name == self.resource_agent.name:
                pending.append(self.resource_agent.run(message, profile))
        if pending:
            specialist_results = await asyncio.gather(*pending, return_exceptions=True)
            for item in specialist_results:
                if isinstance(item, AgentResult):
                    results.append(item)
                else:
                    results.append(AgentResult("specialist_agent", status="tool_error", summary=f"Specialist failed ({item.__class__.__name__}).", flags=["No unsupported factual claim should be made."]))

        validation = await self.validation_agent.run(message, results)
        results.append(validation)

        recent_turns = list(memory.get("turns") or [])[-5:]
        context = {
            "supervisor_plan": plan,
            "agent_results": [result.to_dict() for result in results],
            "retrieved_sources": sorted({source for result in results for source in result.sources}),
            "validation": validation.to_dict(),
            "recent_conversation": recent_turns,
            "knowledge_base_documents": self.retriever.document_count,
        }
        updated = dict(memory)
        turns = list(updated.get("turns") or [])
        turns.append({"user": (message or "[crop image submitted]")[:700]})
        updated["turns"] = turns[-12:]
        topics = list(updated.get("recent_topics") or [])
        if message:
            topics.append(message.strip()[:140])
        updated["recent_topics"] = topics[-10:]
        updated["last_agents"] = selected
        updated["last_sources"] = context["retrieved_sources"][:12]
        return {
            "plan": plan,
            "results": results,
            "context": context,
            "memory": updated,
            "human_review_required": any("Human review required" in flag for flag in validation.flags),
        }
