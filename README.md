# Kazakhstan Trip Planner (classroom prototype)

Flask app: pick a city (Almaty, Astana, Shymkent, Turkistan), number of days,
interests and a budget level. The server asks an AI (Groq, DeepSeek or any
OpenAI-compatible API) for a day-by-day plan, checks the answer, and shows it. You review, edit, confirm and save the trip.

**How it stays safe**
- The AI key stays on the server (`.env`), never in the browser.
- The AI answer must match a strict format. Answers with prices, currencies,
  clock times, opening hours or booking claims are rejected.
- If the AI is missing, slow, wrong or rejected, a **built-in plan** from
  well-known landmarks is shown instead, so the app never blocks.
- A human edits and confirms before anything is saved.

**Limits of this prototype**
- Saved trips live in server memory and disappear when the server restarts.
- No sign-in, no maps, no prices, no opening hours.
- Place names and short notes in `places.py` are general knowledge. Check them
  (and hours and prices) before real travel.

## Run (needs Python 3.10+)

### Windows (PowerShell)
```
cd trip
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env        # then open .env and paste your own AI_API_KEY
python app.py
```
If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` first.

### macOS / Linux
```
cd trip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then open .env and paste your own AI_API_KEY
python app.py
```
Open http://127.0.0.1:5000 . Without a key the app still works with the built-in plan.

## Connect a real AI (any OpenAI-compatible API)
The app needs three settings in `.env`:

| Provider | AI_BASE_URL | AI_MODEL | Where to get a key |
|---|---|---|---|
| Groq (free tier) | `https://api.groq.com/openai/v1` | `openai/gpt-oss-120b` | console.groq.com/keys |
| DeepSeek | `https://api.deepseek.com` | `deepseek-flash` | platform.deepseek.com/api_keys |

Any other service with an OpenAI-style `/chat/completions` endpoint (for example OpenRouter)
works the same way: paste its base URL, a model name from its docs, and your key.
Model names change over time. The old Groq model `llama-3.3-70b-versatile` was shut down in
August 2026, so do not use it. If a model is rejected, copy a current name from the provider's docs.

**Test your settings first:** `python check_ai.py` makes one small real call and prints
either an example plan or the exact reason it failed (wrong key, wrong model name, no balance, network).


## Manual checks (about 5 minutes)
1. Almaty, 2 days, interests Nature and Active, click **Plan my trip**: a plan appears.
2. Edit a place name, remove a stop, tick the confirmation, **Save trip**: it appears under Saved trips.
3. Change the budget after planning: the plan is marked out of date and Save is disabled.
4. Remove `AI_API_KEY` and restart: a built-in plan appears with a clear notice.

## Automated tests
```
python -m unittest discover -s tests -v      # backend, the AI is stubbed (31 tests)
```
Browser checks (needs Playwright): in one terminal `python tests/fake_ai_server.py`
(fake AI on port 5056), in another `python tests/e2e.py`.
In the Notes field, the words OUTAGE, PRICE and SLOW trigger test behaviours on that fake server.

## Not tested live
The real call to an AI provider (`call_ai` in `app.py`) was never run against a live
service, because it needs your API key and network access. Tests replace it with a stub,
mock the HTTP layer and simulate failures. Run `python check_ai.py` once yourself before presenting.
