"""Checks your AI settings with ONE small real call. Run:  python check_ai.py
It prints which provider and model it used, and either the plan or the reason it failed."""
import app

key, base, model, timeout = app.ai_settings()
print("Address:", base)
print("Model  :", model)
print("Key    :", "set (" + str(len(key)) + " characters)" if key else "MISSING")
try:
    raw = app.call_ai("Almaty", 1, ["nature"], "medium", "")
except app.AIUnavailable as exc:
    print("\nFAILED:", exc)
    print("Reason:", exc.detail)
    raise SystemExit(1)
plan = app.validate_plan(raw, "Almaty", 1, ai=True)
if plan is None:
    print("\nThe AI answered, but the plan did not pass the app's checks (format, or prices/hours/bookings).")
    print("Raw answer:", str(raw)[:500])
    raise SystemExit(2)
print("\nOK. The AI works. Example stops for Almaty:")
for stop in plan["days"][0]["stops"]:
    print(" -", stop["slot"] + ":", stop["name"])
