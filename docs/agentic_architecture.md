# MANDI MITRA AI - Agentic Architecture

```mermaid
flowchart TD
    U[Farmer request / crop image] --> S[Coordinator / Supervisor Agent]
    S --> F[Farm Analysis Agent]
    S --> C[Crop Intelligence Agent]
    S --> M[Market Research Agent]
    S --> W[Weather Intelligence Agent]
    S --> R[Resource Planning Agent]
    F --> V[Validation & Safety Agent]
    C --> V
    M --> V
    W --> V
    R --> V
    C <--> KB[(Local RAG Knowledge Base)]
    M <--> DG[Data.gov.in / AGMARKNET]
    W <--> OM[Open-Meteo]
    F <--> SB[(Supabase Farmer Profile)]
    R --> CALC[Deterministic calculations]
    V --> G[Gemini response generation]
    G --> MEM[(Supabase assistant_memory)]
    G --> OUT[Farmer-friendly answer + sources + review notice]
```

## Agent roles

1. **Coordinator / Supervisor Agent**: classifies the request, chooses relevant specialists and creates an execution plan. It always includes farm context and final validation.
2. **Farm Analysis Agent**: loads the signed-in farmer profile and recent interaction memory; identifies missing context.
3. **Crop Intelligence Agent**: retrieves relevant passages from the local agriculture knowledge base (RAG), including the crop guides already shipped with the app; handles crop-image context with uncertainty safeguards.
4. **Market Research Agent**: calls the existing Data.gov.in / AGMARKNET tool only for mandi/price queries; never invents unavailable prices.
5. **Weather Intelligence Agent**: calls existing Open-Meteo geocoding and forecast functions when a weather query is detected.
6. **Resource Planning Agent**: performs deterministic calculations only when required farmer-provided inputs exist; otherwise asks for missing values.
7. **Validation & Safety Agent**: checks source/tool availability, missing inputs and high-impact recommendations. Crop treatment and chemical-use decisions are explicitly gated for qualified local agriculture officer/KVK review.

The six specialized agents are implemented as separate Python workflows. The coordinator activates only the specialists relevant to each request; this avoids unnecessary API calls. Gemini generates the final farmer-facing response using the validated agent outputs. Agent metadata, executed roles, sources and review flags are returned as structured API fields while the existing frontend continues to display the `answer` field.

## RAG scope and limits

The RAG retriever uses local BM25-lite lexical ranking over `backend/knowledge_base/`. The included `crop_guides.json` is sourced from the app's existing built-in crop guide content; it is not represented as an official ICAR publication. Add vetted ICAR / State Agricultural University / KVK / government extension documents (Markdown, text, JSON or text-extractable PDF) to that directory and restart the backend to index them. Scanned PDFs require text extraction before ingestion.

## Persistent state

Persistent per-account conversation state uses a new `public.assistant_memory` table protected by owner-only Supabase RLS. Apply `sql/agentic_ai_migration.sql` once. This migration adds one table and does not modify or delete existing farmer tables or rows. Until it is applied, the assistant still works but reports that persistent memory is unavailable.

## Human oversight

For crop disease, pest, pesticide, chemical and fertiliser-rate questions, Validation marks `human_review_required` and the final assistant response must direct the farmer to confirm with a qualified local agriculture officer/KVK before acting. The current prototype does not provide a separate expert portal or capture an expert's digital signature; that remains a deployment-level oversight limitation.
