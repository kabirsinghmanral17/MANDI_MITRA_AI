# MANDI MITRA AI — V2.4 Agentic AI Project

A farmer-support web application with Supabase authentication and cloud persistence, a FastAPI backend, Gemini-powered farming assistant and crop-image check, Open-Meteo geocoding/weather, and Data.gov.in/AGMARKNET mandi data integration. The website retains a clearly labelled guest preview.

## 1. What is implemented

- Supabase email/password login, signup, session restore and sign-out.
- Farm profile (name, village/district, state, main crop, land size/unit and field details) syncs to `farmer_profiles`. Name edits update the profile row and Supabase Auth user metadata.
- Farm records create/read/delete through `farm_records` for signed-in users.
- Community posts publish/read through `community_posts`; authenticated users can read posts, while owners can create/update/delete their own. Guest community notes and records stay private in guest browser storage.
- Account data is stored in a per-account local cache, separate from guest cache. The Supabase database is the signed-in source of truth.
- User-entered village, state, crop, land size, soil/irrigation/crop-stage/sowing notes are passed to Mitra. For signed-in AI requests, the backend first fetches the profile row through Supabase under the user's access token and uses that saved profile when available.
- Gemini text assistant and image-based crop observation, now routed through a coordinator and six specialized agent workflows. The image result is an uncertain assessment, not a confirmed diagnosis.
- Crop Intelligence includes selectable crop field guides. The guide panel uses the full available width, and the Show crop guide button renders the selected crop guide instead of replacing it with preview text.
- Farm calculators page includes editable profit/selling, seed requirement, fertiliser cost and irrigation-water estimators. Results update automatically in the browser; no extra Supabase tables or API keys are needed.
- Open-Meteo Geocoding API resolves a village/town/district name to coordinates. Open-Meteo Forecast API uses those coordinates for current weather and a seven-day forecast. No key is required for the current free API integration.
- Data.gov.in/AGMARKNET mandi query is server-side and reads the key from `backend/.env`. On Windows it uses `curl.exe` with the same GET + `--data-urlencode` request style as the previously working project; on other platforms it uses equivalent `httpx` parameters. Sample rows are clearly labelled when the live API fails.
- Guided walkthrough starts after the dashboard opens following login, signup with a session, or guest entry. It has a versioned completion key and a viewport-contained walkthrough card.
- Preferred-language dictionaries cover navigation, common form labels, account controls and frequently used messages in English, Hindi, Punjabi, Marathi, Gujarati, Bengali, Telugu, Tamil and Kannada. Gemini receives the selected language for AI answers. Remaining long descriptions, live source content and some detailed labels may stay English.
- Interface scale 90%–160%, large-text toggle, dark mode, high contrast and reduced motion.
- Marketplace remains Coming Soon. My Crops is not included.

## 2. Project structure

```text
V2/
  index.html
  styles.css
  app.js
  config.js
  README.md
  backend/
    main.py
    requirements.txt
    .env.example
    agentic/
      agents.py
      orchestrator.py
      rag.py
      memory.py
    knowledge_base/
      crop_guides.json
    tests/
      test_agentic.py
      test_api_contract.py
      TEST_SCENARIOS.md
  docs/
    agentic_architecture.md
    CAPSTONE_REQUIREMENT_MATRIX.md
  assets/
    agentic-architecture.svg
  sql/
    supabase_migration.sql
    schema.sql
```

## 3. Supabase setup (required for accounts and cloud data)

1. Open your existing project in the [Supabase dashboard](https://supabase.com/dashboard).
2. In **Project Settings → API Keys** (or the project Connect panel), copy the **Project URL** and the **publishable key** (or legacy anon key). Do not use `service_role` or secret keys in the browser.
3. Put the Project URL and publishable/anon key in `config.js`.
4. Put the same Project URL and publishable/anon key in `backend/.env` as `SUPABASE_URL` and `SUPABASE_ANON_KEY`. The frontend uses `config.js` for browser login; the backend independently uses `.env` to validate the login token and read the saved profile. Both locations must point to the same Supabase project.
5. In the Supabase **SQL Editor**, review and run `sql/supabase_migration.sql`. Back up your project first. The script is additive/re-runnable: it creates required tables, adds compatible missing columns, enables RLS and creates this app's named policies. It does not drop tables.
6. Check **Authentication → Providers** and enable Email/password. Configure email confirmation as desired. When confirmation is required, signup may ask the user to confirm by email before they can sign in.

Important: if an old `farm_records` table has rows with no `user_id`, the migration deliberately does not guess which account owns them. Those legacy rows are not automatically shown to a farmer. Assign ownership only after verifying the correct owner.

### `config.js`

```js
window.MANDI_CONFIG = {
  API_BASE_URL: "http://127.0.0.1:8000",
  SUPABASE_URL: "YOUR_SUPABASE_PROJECT_URL",
  SUPABASE_ANON_KEY: "YOUR_SUPABASE_PUBLISHABLE_KEY"
};
```

Only public Supabase project values belong here. Never put Gemini, Data.gov or Supabase service-role/secret keys in `config.js`.

## 4. Backend and API keys

Create a local `backend/.env` by copying `backend/.env.example`. On Windows PowerShell, run `Copy-Item .env.example .env` from inside the `backend` folder. On macOS/Linux, run `cp .env.example .env`. Then open `.env` and enter your own actual keys. The archive deliberately excludes any local `.env` file. It contains only `.env.example`; never share or upload your real `.env`.

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-3.1-flash-lite
DATA_GOV_API_KEY=YOUR_DATA_GOV_API_KEY
DATA_GOV_RESOURCE_ID=9ef84268-d588-465a-a308-a864a43d0070
DATA_GOV_RESOURCE_URL=https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070
SUPABASE_URL=YOUR_SUPABASE_PROJECT_URL
SUPABASE_ANON_KEY=YOUR_SUPABASE_PUBLISHABLE_KEY
FRONTEND_ORIGINS=http://127.0.0.1:5500,http://localhost:5500
```

Gemini key: create/manage it in [Google AI Studio](https://aistudio.google.com/app/apikey). The configured model identifier preserves the model already selected in the supplied project, `gemini-3.1-flash-lite`. Google developer support states that model is active, but has announced a scheduled shutdown date of **May 7, 2027** and recommends `gemini-3.5-flash-lite` for new integrations. You can switch by changing only `GEMINI_MODEL` in `.env`, after confirming the model is available for your API project. Model access, quotas and image input must still be confirmed using your own key.

Data.gov.in: create/manage an API key through [data.gov.in](https://data.gov.in/). This build uses the same `curl.exe -G --data-urlencode` request structure as the supplied previously working test script on Windows. If the provider returns 403 or another non-200 response, check the key/resource permissions and quota; the backend now includes a sanitized provider response in its error to make diagnosis easier. The frontend labels fallback rows as sample data.

Open-Meteo: the backend uses `https://geocoding-api.open-meteo.com/v1/search` and `https://api.open-meteo.com/v1/forecast`. No API key is required for the free public endpoint. Open-Meteo currently limits its free API to non-commercial use (under 10,000 daily calls, plus hourly/minute limits) and requires CC BY 4.0 attribution. For a commercial app, obtain an appropriate paid licence or self-host before launch. The geocoder supports place names and postal codes, but not every Indian PIN/village is guaranteed to resolve; try a nearby town or district when needed.

## 5. Run locally

Requires Python 3.10+ and a recent Node.js only if you want to run JS syntax checks.

```bash
# Terminal 1: backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# In another terminal or before starting Uvicorn, copy .env.example to .env and fill in real credentials.
python -m uvicorn main:app --reload --port 8000
```

Backend health: `http://127.0.0.1:8000/health`

```bash
# Terminal 2: frontend, from the project root
python -m http.server 5500
```

Open `http://127.0.0.1:5500`. A VS Code Live Server on port 5500 also works. If you host the frontend on another domain, add that exact origin to `FRONTEND_ORIGINS` in `backend/.env` and restart the backend. Update `API_BASE_URL` in `config.js` when the backend is deployed separately.

## 6. Backend endpoints

| Endpoint | Purpose | Credentials |
|---|---|---|
| `GET /health` | Reports backend and key-config status without revealing values | None |
| `GET /api/geocode?q=...` | Resolve an Indian village/town/district | Open-Meteo, no key |
| `GET /api/weather?q=...` | Geocode then fetch current + seven-day weather | Open-Meteo, no key |
| `GET /api/mandi` | Fetch AGMARKNET price records and optional filters | Data.gov.in key |
| `GET /api/mandi/nearby?lat=...&lon=...&radius_km=...` | Find OSM-mapped agricultural / wholesale markets through strict Overpass filters and sort by straight-line distance | OpenStreetMap / Overpass |
| `POST /api/assistant` | Multi-agent chat or crop image check; returns answer plus agent/source/validation metadata | Gemini + Supabase |
| `GET /api/agentic/status` | Lists supervisor, specialist agents and RAG index status without secrets | None |

Nearby Mandi discovery is an independent OpenStreetMap / Overpass search by coordinates. Government mandi price records are used only by the separate Mandi Prices and Price Trends features.

## 7. AI profile and image behaviour

- Chat requests send the current selected language and profile context. The backend prefers the signed-in user's `farmer_profiles` row, including village/district, state, primary crop, land size, soil, irrigation, crop stage and sowing notes.
- Image check accepts JPG/JPEG, PNG and WEBP, up to 7 MB. The image is sent to Gemini only after the signed-in user submits the check.
- The AI should describe what is visibly observed, list possible causes and uncertainty, suggest safe next checks, and ask for missing context. It should not claim a certain diagnosis from one image or prescribe pesticide mixtures/dosage. Confirm important decisions with a local agriculture expert/KVK.
- Guest mode has no AI chat or image diagnosis. The backend independently rejects requests without a valid signed-in Supabase bearer token.

## 8. Data storage and privacy

- Signed-in profile: `farmer_profiles` (one row per Supabase user).
- Signed-in preferences: `farmer_preferences` (one row per Supabase user).
- Signed-in farm records: `farm_records`, owner-only RLS.
- Community posts: `community_posts`; signed-in read, owner-only mutations.
- Guest profile, records, preferences and community notes: local browser storage only and are not uploaded automatically when someone signs in. Guest and each signed-in account use separate local cache keys.
- Never commit `backend/.env`. `.gitignore` excludes it. Rotate credentials if a real secret was ever placed in an archive or public repository.

## 9. Known limits

- The supplied API key values were fake placeholders. They are removed from this ZIP. Live Gemini/Data.gov behaviour cannot be activated until you enter valid credentials and confirm provider access. The Mandi connector now prefers `curl.exe` on Windows to match the transport from the old working project.
- External network access was unavailable in the build environment, so Open-Meteo and Data.gov could not be live-verified from this run. Weather/geocoding endpoints are implemented, but need a network-enabled local run to confirm the provider response.
- Data.gov resource access, filters and quotas depend on the resource's actual API activation and current provider response. The UI falls back to clearly labelled sample data when live data is unavailable.
- Price trend chart is based on dated AGMARKNET observations. Marketplace is Coming Soon. Crop RAG currently indexes the app-authored built-in crop guides; add reviewed official publications to extend it.
- Localization is substantially expanded for common controls and labels, not a complete translation of every paragraph, table value, scheme detail or server-generated status. Gemini replies are requested in the selected language.
- Real browser end-to-end testing with a real Supabase project, Gemini key and Data.gov account has not been performed.

## 10. Local checks

```bash
node --check app.js
python -m compileall -q backend
python -m unittest discover -s backend/tests -v
```

Apply the SQL migration once, add valid credentials, start the backend and test sign-in, profile edits, record add/delete, community post/read, weather, mandi and AI separately.


## Final usability update (29 Dec 2026)

This update adds:
- Price trends built from dated AGMARKNET modal-price observations through `/api/mandi/trends`. It does not fabricate history; the chart stays empty when there are insufficient dates.
- Nearby mandi discovery through browser GPS / Photon-selected coordinates and OpenStreetMap / Overpass marketplace features; the nearby list is independent of AGMARKNET.
- Crop intelligence guides for 11 crops with season, soil, growth stages, water, nutrient-planning, pest/disease scouting and harvest topics. These are general educational guides, not local prescriptions.
- Structured Farm Records form with record type, title, date, amount, quantity, unit, crop and notes. Signed-in records save to Supabase; guest records stay on the device.
- Farmer Community feed with add, edit and delete controls. Signed-in posts are stored in Supabase; guest posts remain local.
- Overview now avoids sample prices/weather and shows live values only. Mandi watchlist is populated from live records; weather card gets a matching live-weather background.

### Required Supabase migration for this update
Run `sql/supabase_migration.sql` in the existing project's Supabase SQL Editor. The script is non-destructive and adds missing tables/columns/policies; it does not drop tables or delete rows. Back up the database first. New Farm Records fields require the added columns. The Community table is also created if it is missing.

### Validation performed
- `node --check app.js`
- Python compile check for `backend/main.py`
- DOM ID reference check (no missing direct JS element IDs)
- Mocked trend endpoint test (dated observations aggregated correctly)
- Private `.env` is excluded from shared ZIPs; copy your own local credentials into `backend/.env` after extraction.

Live API, browser interaction, and the user's Supabase project were not accessible for end-to-end testing from this packaging environment. Test each integration in the user's local setup after applying the SQL migration.

## 8. Sharing and credentials

The private `backend/.env` file is intentionally not included in shared ZIPs. Copy `backend/.env.example` to `backend/.env` on your own machine and enter your own API credentials there. Keep `.env` files private. Configure the browser-safe Supabase Project URL and publishable key in `config.js`; do not place secret or service-role keys in frontend files.


## Location search (v2.3)
- Current location: browser Geolocation API, requested only when the farmer presses “Use current location”. Requires HTTPS and user permission.
- Manual place suggestions and GPS reverse lookup: Photon geocoder using OpenStreetMap data, accessed through the FastAPI backend and cached briefly.
- Attribution shown in the UI: © OpenStreetMap contributors.
- Photon public demo is intended for occasional/reasonable project use and has no uptime guarantee; for sustained/high traffic, self-host Photon or choose a supported provider.
- Location selection is India-only and requires an explicit suggestion selection.
- Nearby Mandi discovery uses only qualified OpenStreetMap / Overpass agricultural-market features and straight-line distance; AGMARKNET is reserved for separate price pages.


## Nearby mandi discovery (OpenStreetMap)

The **Find nearby mandis** page uses browser GPS or a manually selected Photon place, then calls the backend `/api/mandi/nearby` endpoint. That endpoint searches OpenStreetMap through Overpass, but only accepts features with specific agricultural / wholesale evidence: `marketplace=wholesale|agricultural|farmers`, `marketplace:type=agricultural|wholesale|farmers|farmers_market|produce`, or marketplace features whose names explicitly identify a mandi, sabzi market, grain market, APMC, or produce market. Road features, worship places, generic marketplaces, and unrelated names such as “Mandir” or “Mandi Marg” are rejected. Same-name map objects within 150 metres are collapsed to reduce duplicate cards. The result list is sorted by straight-line distance. It does **not** use AGMARKNET or data.gov.in records to build the nearby list. The separate Mandi Prices and Price Trends pages continue to use the configured government price-data integration.

OpenStreetMap coverage varies by location, so unmapped real-world mandis will not appear. Strict filtering can also omit a real mandi if its OSM tags do not identify it as a marketplace / wholesale feature. Add attribution to OpenStreetMap contributors. The public Overpass endpoints are community services and may occasionally be slow or unavailable; the backend caches nearby responses for 10 minutes. An alternate endpoint can be set with `OVERPASS_API_URL` in `backend/.env`.

## Agentic AI capstone architecture (v2.4.0-agentic)

The AI Assistant now runs through a coordinator/supervisor and six specialized Python agent workflows:

1. Farm Analysis Agent - reads the authenticated farmer profile and saved conversation context.
2. Crop Intelligence Agent - retrieves relevant crop guidance from the local RAG knowledge base and supports tentative image context.
3. Market Research Agent - uses the existing Data.gov.in / AGMARKNET fetcher only for market-price requests.
4. Weather Intelligence Agent - uses the existing Open-Meteo geocoding and forecast tools for weather requests.
5. Resource Planning Agent - performs deterministic estimates only when the farmer has supplied the required values.
6. Validation & Safety Agent - checks evidence availability, tool errors, missing inputs and human-review requirements.

The coordinator selects only the relevant specialist workflows for a request, then Gemini generates the final response from the collected evidence. This is a custom Python agent architecture; a framework such as LangGraph/CrewAI is not required by the capstone guidelines. Agent execution metadata, sources, validation status and review flags are returned in the existing `/api/assistant` response without changing the current frontend contract (`answer`).

### RAG knowledge base

The local retriever uses BM25-lite lexical retrieval over `backend/knowledge_base/`. The included `crop_guides.json` is exported from the existing 11 built-in crop guides. It is an app-authored knowledge source, not an official ICAR document. Add vetted ICAR, State Agricultural University, KVK or government extension material as `.md`, `.txt`, `.json` or text-extractable `.pdf` files, then restart the backend. See `backend/knowledge_base/README.md`.

### Persistent agent memory - required one-time database migration

Run `sql/agentic_ai_migration.sql` in the Supabase SQL Editor. It adds a new owner-protected `assistant_memory` table and does not alter or delete existing tables or farmer data. The app degrades gracefully if the migration has not been applied, but cross-request persistent agent memory will not be saved until the table exists.

### Agentic API diagnostics

- `GET /api/agentic/status` - lists the supervisor, six specialist roles and RAG index status without exposing secrets.
- `POST /api/assistant` - executes the coordinator workflow and returns the existing `answer` plus an `agentic` metadata object.

### Tests and architecture docs

Run `python -m unittest discover -s backend/tests -v` from the `V2` directory. Test scenarios are in `backend/tests/TEST_SCENARIOS.md`; architecture is in `docs/agentic_architecture.md`.

### Human review limitation

For high-impact crop-treatment and chemical-use topics, the Validation & Safety Agent marks the response as requiring review by a qualified local agriculture officer/KVK and the final answer must say so. This version does not include a separate expert portal or digital approval signature; such a portal would require explicit expert identity/role management before it could be represented as formal approval.
