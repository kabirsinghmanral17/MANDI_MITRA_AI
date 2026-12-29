"""Specialized, tool-using agent workflows for MANDI MITRA AI."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

from .rag import KnowledgeRetriever


@dataclass
class AgentResult:
    agent: str
    status: str = "completed"
    summary: str = ""
    evidence: list[dict[str, Any]] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    tool_calls: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "status": self.status,
            "summary": self.summary,
            "evidence": self.evidence,
            "sources": self.sources,
            "flags": self.flags,
            "tool_calls": self.tool_calls,
        }


class FarmAnalysisAgent:
    name = "farm_analysis_agent"

    async def run(self, message: str, profile: dict[str, Any], memory: dict[str, Any]) -> AgentResult:
        missing = [key for key in ("location", "state", "crop", "land") if not profile.get(key)]
        evidence = [{"type": "farmer_profile", "fields": profile}] if profile else []
        if memory.get("recent_topics"):
            evidence.append({"type": "memory", "recent_topics": memory["recent_topics"][-5:]})
        summary = "Farmer context loaded from the signed-in profile."
        if missing:
            summary += " Missing profile details: " + ", ".join(missing) + ". Do not assume these values."
        return AgentResult(self.name, summary=summary, evidence=evidence, sources=["Supabase farmer_profiles"] if profile else [], tool_calls=["load_farmer_profile"])


class CropIntelligenceAgent:
    name = "crop_intelligence_agent"

    def __init__(self, retriever: KnowledgeRetriever):
        self.retriever = retriever

    async def run(self, message: str, profile: dict[str, Any], image_attached: bool = False) -> AgentResult:
        crop = str(profile.get("crop") or "").strip() or None
        known_crops = ["Wheat", "Rice", "Mustard", "Onion", "Tomato", "Potato", "Cotton", "Maize", "Sugarcane", "Chickpea", "Groundnut"]
        requested_crop = next((item for item in known_crops if item.casefold() in (message or "").casefold()), None)
        if requested_crop:
            crop = requested_crop
        docs = self.retriever.retrieve(message, crop_hint=crop, limit=5)
        flags = []
        if image_attached:
            flags.append("Image observations are tentative and cannot establish a confirmed diagnosis.")
        if not docs:
            flags.append("No relevant local knowledge-base passage was retrieved; answer must disclose this limitation.")
        return AgentResult(
            self.name,
            summary=f"Retrieved {len(docs)} relevant agriculture knowledge passage(s).",
            evidence=docs,
            sources=[f"Knowledge base: {item['source']} · {item['title']}" for item in docs],
            flags=flags,
            tool_calls=["local_rag_retrieval"],
        )


class MarketResearchAgent:
    name = "market_research_agent"

    async def run(self, message: str, profile: dict[str, Any], fetch_market: Callable[..., Awaitable[dict[str, Any]]]) -> AgentResult:
        state = profile.get("state")
        district = profile.get("location")
        crop = profile.get("crop")
        crops = ["wheat", "rice", "mustard", "onion", "tomato", "potato", "cotton", "maize", "sugarcane", "chickpea", "groundnut"]
        requested_crop = next((item for item in crops if item in message.casefold()), None)
        if requested_crop:
            crop = requested_crop.title()
        if not state and not district:
            return AgentResult(self.name, status="needs_input", summary="A state or district is needed before querying mandi records.", flags=["Do not invent local market prices."])
        try:
            # Profile location may be a village, not a district; do not apply it as an exact district filter.
            data = await fetch_market(state=state, commodity=crop, district=None, limit=30, offset=0)
            rows = data.get("records") or []
            cleaned = []
            for row in rows[:15]:
                cleaned.append({
                    "market": row.get("market") or row.get("Market"),
                    "district": row.get("district") or row.get("District"),
                    "state": row.get("state") or row.get("State"),
                    "commodity": row.get("commodity") or row.get("Commodity"),
                    "variety": row.get("variety") or row.get("Variety"),
                    "arrival_date": row.get("arrival_date") or row.get("Arrival_Date"),
                    "min_price": row.get("min_price") or row.get("Min_x0020_Price"),
                    "max_price": row.get("max_price") or row.get("Max_x0020_Price"),
                    "modal_price": row.get("modal_price") or row.get("Modal_x0020_Price"),
                })
            return AgentResult(
                self.name,
                status="completed" if cleaned else "no_data",
                summary=f"Government mandi feed returned {len(rows)} row(s); {len(cleaned)} concise observations attached.",
                evidence=cleaned,
                sources=[data.get("source", "Data.gov.in / AGMARKNET")],
                flags=[] if cleaned else ["No matching mandi price observations were returned. Do not treat this as proof that no mandi exists."],
                tool_calls=["data_gov_agmarknet_fetch"],
            )
        except Exception as exc:
            return AgentResult(self.name, status="tool_error", summary=f"Mandi data could not be fetched ({exc.__class__.__name__}).", flags=["Do not invent or estimate current mandi prices."], tool_calls=["data_gov_agmarknet_fetch"])


class WeatherIntelligenceAgent:
    name = "weather_intelligence_agent"

    async def run(self, profile: dict[str, Any], geocode: Callable[[str], Awaitable[Any]], weather_tool: Callable[[Any], Awaitable[dict[str, Any]]]) -> AgentResult:
        location = ", ".join(str(profile.get(k)).strip() for k in ("location", "state") if profile.get(k))
        if not location:
            return AgentResult(self.name, status="needs_input", summary="A village, town or district is needed for a local forecast.")
        try:
            place = await geocode(location + ", India")
            forecast = await weather_tool(place)
            return AgentResult(
                self.name,
                summary="Retrieved current conditions and forecast for the farmer's saved location.",
                evidence=[{"location": forecast.get("location"), "current": forecast.get("current"), "daily": (forecast.get("daily") or [])[:4]}],
                sources=[forecast.get("source", "Open-Meteo")],
                tool_calls=["open_meteo_geocoding", "open_meteo_forecast"],
            )
        except Exception as exc:
            return AgentResult(self.name, status="tool_error", summary=f"Weather tool could not retrieve a forecast ({exc.__class__.__name__}).", flags=["Do not invent local weather conditions."], tool_calls=["open_meteo_geocoding", "open_meteo_forecast"])


class ResourcePlanningAgent:
    name = "resource_planning_agent"

    def _number(self, pattern: str, text: str) -> float | None:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match:
            return None
        try:
            return float(match.group(1).replace(",", ""))
        except ValueError:
            return None

    async def run(self, message: str, profile: dict[str, Any]) -> AgentResult:
        # Only compute if the farmer explicitly provided all required values.
        area = self._number(r"(?:area|land|कितने?\s*एकड़)\s*[:=]?\s*([\d,.]+)", message)
        yield_q = self._number(r"(?:yield|उपज)\s*[:=]?\s*([\d,.]+)", message)
        price = self._number(r"(?:price|rate|भाव|दाम)\s*[:=]?\s*([\d,.]+)", message)
        cost = self._number(r"(?:cost|expense|खर्च)\s*[:=]?\s*([\d,.]+)", message)
        if area is None and profile.get("land") not in (None, ""):
            try:
                area = float(profile["land"])
            except (ValueError, TypeError):
                area = None
        evidence: list[dict[str, Any]] = []
        missing: list[str] = []
        if any(term in message.casefold() for term in ("profit", "munafa", "लाभ", "कमाई")):
            for name, value in (("area", area), ("yield per area", yield_q), ("selling price", price), ("total cost", cost)):
                if value is None:
                    missing.append(name)
            if not missing:
                gross = area * yield_q * price
                evidence.append({"calculation": "gross revenue = area × yield per area × selling price", "gross_revenue": round(gross, 2), "total_cost": cost, "estimated_net": round(gross - cost, 2), "units": "based on farmer-provided units"})
        if missing:
            summary = "A profit estimate was requested, but required inputs are missing: " + ", ".join(missing) + "."
        elif evidence:
            summary = "Calculated an illustrative profit estimate using only farmer-provided inputs."
        else:
            summary = "No supported calculation was triggered; no quantities or costs were assumed."
        return AgentResult(self.name, summary=summary, evidence=evidence, sources=["Farmer-provided inputs; deterministic calculation"] if evidence else [], flags=["Estimate only; excludes unentered costs and depends on the units provided."] if evidence else [], tool_calls=["deterministic_resource_calculator"])


class ValidationSafetyAgent:
    name = "validation_safety_agent"
    HIGH_IMPACT_TERMS = (
        "pesticide", "insecticide", "fungicide", "chemical", "chemical mix", "dose", "dosage", "spray", "fertilizer rate",
        "fertiliser rate", "fertilizer", "fertiliser", "disease", "pest", "रोग", "कीट", "दवाई", "दवाई", "dawai", "zehar", "कीटनाशक", "दवा", "स्प्रे", "खुराक", "मात्रा", "उर्वरक की मात्रा",
    )

    async def run(self, message: str, results: list[AgentResult]) -> AgentResult:
        lowered = message.casefold()
        human_review = any(term in lowered for term in self.HIGH_IMPACT_TERMS)
        all_sources = sorted({source for result in results for source in result.sources})
        errors = [f"{result.agent}: {result.summary}" for result in results if result.status in {"tool_error", "no_data", "needs_input"}]
        flags = []
        if human_review:
            flags.append("Human review required: confirm crop-treatment or input-use decisions with a qualified local agriculture officer/KVK before action.")
        if not all_sources:
            flags.append("No external or knowledge-base source was retrieved. Clearly state that the answer is general guidance.")
        if errors:
            flags.extend(errors[:5])
        return AgentResult(
            self.name,
            summary="Validation completed: source availability, tool failures, missing inputs and high-impact topics checked.",
            evidence=[{"source_count": len(all_sources), "tool_or_data_issues": errors, "human_review_required": human_review}],
            sources=all_sources,
            flags=flags,
            tool_calls=["source_and_safety_validation"],
        )
