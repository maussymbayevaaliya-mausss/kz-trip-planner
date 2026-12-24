"""Runs the app on port 5056 with a FAKE AI, for browser tests and offline demos only.
Words in the Notes field choose the behaviour: OUTAGE, PRICE, SLOW."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as trip
from places import CITIES


def fake(city, days, interests, budget, notes):
    if "OUTAGE" in notes:
        raise trip.AIUnavailable("The AI service could not be reached, so a built-in plan is shown.")
    if "SLOW" in notes:
        time.sleep(1.5)
    names = list(reversed(CITIES[city]))
    out = []
    for d in range(1, days + 1):
        picks = [names[(3 * (d - 1) + i) % len(names)] for i in range(3)]
        out.append({"day": d, "title": f"Day {d}: {picks[0]['name']}",
                    "stops": [{"slot": s, "name": p["name"], "note": p["note"]}
                              for s, p in zip(("Morning", "Afternoon", "Evening"), picks)]})
    if "PRICE" in notes:
        out[0]["stops"][0]["note"] = "Entry costs 2000 tenge."
    return {"city": city, "days": out, "tips": ["Wear comfortable shoes."]}


trip.call_ai = fake
trip.app.run(port=5056)
