# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.
``

Project overview
- Stack: Python 3 + Flask API with optional AI summarization
- Entry point: app.py serves routes for weather, route analysis, simple chat, and health checks
- Optional AI: ai_analysis.py integrates DeepSeek (primary) and Gemini (fallback) for English summaries; deterministic parsing and summaries are used as fallback
- Config: config.py holds constants (major Indian airports, common routes) and optional API endpoints/keys; app.py primarily uses environment variables directly

Architecture and data flow
- Weather retrieval
  - get_airport_info_from_external_apis(icao): pulls airport coordinates/metadata from the OpenFlights airports.dat on GitHub; results cached in-memory for 24h
  - get_weather_data(icao): attempts real METAR via NOAA text, then FAA ADDS JSON; if both fail, emits realistic test METAR strings so the UI never breaks
- Analysis pipeline
  - Severity: analyze_severity(metar_text) returns CLEAR | MODERATE | SEVERE using token presence (TS/CB for severe; RA/SN/BR/FG/BKN/OVC/HZ for moderate)
  - Detailed: create_detailed_analysis(metar_text) produces structured narratives (thunderstorms, clouds/ceiling, visibility, winds, precipitation)
  - English summary: get_english_summary(icao, metar) tries WeatherAIAnalyst if API keys are present; otherwise deterministic tokenization + summary (tokenize_metar, deterministic_summary)
  - Recommendations: build_recommendations(metar_text, severity) creates operational bullet guidance tailored to hazards found
- HTTP API
  - GET /health: basic service status and cache size
  - GET /api/weather/<icao>: airport metadata + METAR/TAF + severity + English summaries + detailed analysis and recommendations; never returns empty METAR
  - GET /api/route?airports=KJFK,KLAX,...: per-airport weather/analysis timeline with overall severity; guarantees renderable content even without AI
  - POST /api/chat: educational Q&A and weather helpers; detects ICAO tokens to return weather blurbs; uses AI if configured, otherwise curated educational responses
  - GET / and GET /<path>: serves index.html and static assets from repo root if present
- AI integration (ai_analysis.py)
  - Provider selection: DeepSeek via OpenAI-compatible client first; Gemini (new google-genai or legacy google-generativeai) fallback
  - Output guardrails: verifies key numeric tokens (visibility, altimeter, wind, ceiling) appear in LLM output; falls back to deterministic summary if not
  - Tokenization: regex-based parse extracts wind/vis/wx/clouds/vv/temp/dew/alt for robust non-AI operation

Commands (Windows PowerShell)
- Create and activate a virtual environment, install dependencies
  ```powershell path=null start=null
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```

- Run the API server (development)
  ```powershell path=null start=null
  python app.py
  ```
  Starts http://localhost:5000 with debug=True.

- Quick API checks
  ```powershell path=null start=null
  # Health
  curl http://localhost:5000/health

  # Weather for an airport (falls back to realistic test METAR if live feeds fail)
  curl http://localhost:5000/api/weather/KTUS

  # Route analysis (comma-separated ICAO codes)
  curl "http://localhost:5000/api/route?airports=KTUS,KLAX,KJFK"

  # Chat helper
  curl -X POST http://localhost:5000/api/chat -H "Content-Type: application/json" -d '{"message":"Weather at KLAX"}'
  ```

- Optional: minimal test server used for sanity
  ```powershell path=null start=null
  python test_flask.py  # runs on port 5001
  ```

Environment configuration
- Optional AI providers
  - DEEPSEEK_API_KEY: enables DeepSeek via OpenAI-compatible client
  - GEMINI_API_KEY: enables Gemini (new google-genai client or legacy google-generativeai)
- Behavior with no keys
  - The app remains fully functional using deterministic parsing/summaries and always-available test METAR fallback
- Set environment variables securely in your shell session before launching the app; avoid printing secrets

Notable implementation details
- Resilience: get_weather_data always returns a METAR string (NOAA → FAA → realistic test) to keep the UI and downstream analysis stable
- Caching: airport metadata cached in-memory for 24h to reduce repeated downloads of the OpenFlights dataset
- Static assets: / returns index.html from the repository root if present; otherwise only API routes will respond

What’s not configured in-repo
- No dedicated linting/formatting or test framework configuration files are present (e.g., no ruff/flake8/black/pytest settings). Commands above focus on running the app and exercising endpoints directly.
