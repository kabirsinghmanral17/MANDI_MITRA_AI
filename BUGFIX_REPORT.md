# MANDI MITRA AI bug-fix pass

This update addresses the reported UI/data issues while preserving the existing pages, APIs, authentication flow, Supabase schema, agentic workflow and feature set.

## Fixes

- Mandi record normalization now accepts the common AGMARKNET field variants (`Modal_Price`, `Min_Price`, `Max_Price`, `Modal_x0020_Price`, and equivalent casing/spacing variants). Numeric strings containing commas or rupee symbols are parsed safely. This restores the highest/lowest overview values and crop market ranking when those fields are returned by the API.
- Greeting-name resolution now checks the saved farm profile, profile form value, Supabase Auth metadata (`full_name`, `name`, `display_name`) and account email as a final fallback.
- Theme application explicitly updates the document color scheme and the theme toggle uses the current rendered theme as its source of truth.
- Login and signup form visibility is explicitly synchronized with `hidden` and `aria-hidden` states; CSS reinforces hidden form behavior.
- Guided tour positioning now recalculates after scrolling, hides stale spotlights when a target is missing, reduces the double-dark overlay, disables Back on the first step and supports Escape to close.
- Scrollbars use a narrow, theme-aware style instead of the browser's oversized default appearance.

## Verification performed

- `node --check app.js` passed.
- Python compilation of `backend/main.py` passed.
- 18 backend unit tests passed.
- Regression checks passed for three AGMARKNET record shapes, including `Modal_Price` and `Modal_x0020_Price`.
- HTML ID uniqueness check passed (177 IDs, no duplicates).
- CSS brace-balance check passed.

Live Supabase, Data.gov.in, browser rendering and deployment checks still require the user's own configured environment. No credentials or `backend/.env` file are included in this archive.
