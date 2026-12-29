# Capstone requirement matrix - MANDI MITRA AI

Status describes the code in this project ZIP, not live deployment verification.

| Guideline requirement | Implementation in this project | Status / caveat |
|---|---|---|
| At least one autonomous AI agent | Coordinator / Supervisor routes requests to relevant specialist workflows | Implemented as custom Python policy/planner |
| Preferably at least three specialized roles | Six specialist agents: Farm Analysis, Crop Intelligence, Market Research, Weather Intelligence, Resource Planning, Validation & Safety | Implemented; relevant specialists are activated per request |
| Minimum recommended two tools | AGMARKNET fetch, Open-Meteo geocoding/forecast, Supabase profile/memory, deterministic calculators, local RAG | Implemented as tool callbacks/functions |
| Knowledge source / operational data | Existing crop guides plus live/operational services and farmer profile | Implemented |
| RAG | Local retrieval over `backend/knowledge_base/` with source-labelled passages | Implemented with BM25-lite lexical retrieval; existing guide corpus is app-authored, not official ICAR content |
| Agent memory / state | Per-user `assistant_memory` JSON state in Supabase | Code implemented; requires one-time `sql/agentic_ai_migration.sql` execution |
| Multi-step agent workflow | Plan → specialist workflows/tools → validation → Gemini response → memory save | Implemented |
| User interface | Existing web UI and AI Assistant preserved; API remains compatible with `answer` field | Implemented; no new AI workflow UI added |
| Validation layer | Checks tool failures, missing inputs, source availability and high-impact queries | Implemented as a validation agent |
| Human-in-the-loop for high-impact cases | Crop-treatment/chemical advice requires local agriculture officer/KVK review and exposes a review flag | Partial: no separate expert portal or digitally recorded expert sign-off |
| Explainability | Source metadata, agent names, tool calls, flags and limitations returned in API; final answer instructed to name evidence | Implemented in response metadata; UI does not render a separate trace panel |
| At least five test scenarios | Seven documented scenarios plus eleven automated offline tests | Implemented; live external-provider tests still need deployment credentials/network |
| Architecture diagram | Mermaid workflow and SVG diagram | Implemented |
| GitHub repository | No GitHub remote/repository connection supplied in this task | Not verified / user submission action |
| README, setup instructions and `.env.example` | Updated README and example environment file | Implemented |
| Source code / working application | Existing FastAPI + HTML/CSS/JS app preserved and extended | Code-level verified; live app not end-to-end verified |

## Remaining actions before submission

1. Run `sql/agentic_ai_migration.sql` in the Supabase SQL Editor to enable persistent cross-request agent memory.
2. Add verified official ICAR / State Agricultural University / KVK reference documents to `backend/knowledge_base/` and restart the backend. The included crop guides are app-authored, so do not describe them as official publications.
3. Configure private backend credentials locally; do not commit `.env` or provider keys.
4. Run the documented test scenarios against live Gemini, Supabase, AGMARKNET and Open-Meteo services, and include genuine screenshots/logs in the final repository.
5. Create or update the GitHub repository and add the architecture SVG, README, tests and setup materials.
