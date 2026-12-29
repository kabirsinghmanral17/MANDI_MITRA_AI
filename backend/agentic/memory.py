"""Per-account persistent conversation state using Supabase REST + RLS."""
from __future__ import annotations

from typing import Any
from datetime import datetime, timezone
import httpx


async def load_memory(supabase_url: str, anon_key: str, token: str, user_id: str) -> tuple[dict[str, Any], str | None]:
    if not (supabase_url and anon_key and token and user_id):
        return {}, "Persistent agent memory is not configured; using request-only context."
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            response = await client.get(
                f"{supabase_url.rstrip('/')}/rest/v1/assistant_memory",
                params={"user_id": f"eq.{user_id}", "select": "memory,updated_at", "limit": "1"},
                headers={"apikey": anon_key, "Authorization": f"Bearer {token}"},
            )
        if response.status_code == 404 or response.status_code == 400:
            return {}, "Persistent agent memory table is not installed yet; run sql/agentic_ai_migration.sql."
        if response.status_code != 200:
            return {}, f"Persistent agent memory could not be loaded (HTTP {response.status_code})."
        rows = response.json()
        if not rows:
            return {}, None
        value = rows[0].get("memory")
        return (value if isinstance(value, dict) else {}), None
    except (httpx.HTTPError, ValueError, TypeError):
        return {}, "Persistent agent memory is temporarily unavailable; current request will still proceed."


async def save_memory(supabase_url: str, anon_key: str, token: str, user_id: str, memory: dict[str, Any]) -> str | None:
    if not (supabase_url and anon_key and token and user_id):
        return "Persistent agent memory is not configured."
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            response = await client.post(
                f"{supabase_url.rstrip('/')}/rest/v1/assistant_memory",
                params={"on_conflict": "user_id"},
                headers={
                    "apikey": anon_key,
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Prefer": "resolution=merge-duplicates,return=minimal",
                },
                json={"user_id": user_id, "memory": memory, "updated_at": datetime.now(timezone.utc).isoformat()},
            )
        if response.status_code in (404, 400):
            return "Persistent agent memory table is not installed; run sql/agentic_ai_migration.sql."
        if response.status_code not in (200, 201, 204):
            return f"Agent memory could not be saved (HTTP {response.status_code}); this answer is still available."
        return None
    except httpx.HTTPError:
        return "Agent memory could not be saved because Supabase is temporarily unavailable."
