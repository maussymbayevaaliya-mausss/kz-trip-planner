import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as trip


def good_ai(city, days, interests, budget, notes):
    return {"city": city, "tips": ["Wear comfortable shoes."],
            "days": [{"day": d, "title": f"Day {d} highlights",
                      "stops": [{"slot": "Morning", "name": "Green Bazaar", "note": "Central market."},
                                {"slot": "Afternoon", "name": "Kok Tobe Hill", "note": "City viewpoint."},
                                {"slot": "Evening", "name": "Dinner", "note": "Local dishes."}]}
                     for d in range(1, days + 1)]}


class Base(unittest.TestCase):
    def setUp(self):
        trip.TRIPS.clear(); trip.TOKEN_TO_ID.clear(); trip._counter = 0
        self.orig = trip.call_ai
        trip.call_ai = good_ai
        self.c = trip.app.test_client()

    def tearDown(self):
        trip.call_ai = self.orig

    def plan(self, **kw):
        body = {"city": "Almaty", "days": 2, "interests": [], "budget": "medium", "notes": ""}
        body.update(kw)
        return self.c.post("/api/plan", json=body)


class PlanInput(Base):
    def test_ok_ai(self):
        r = self.plan(); j = r.get_json()
        self.assertEqual(r.status_code, 200); self.assertEqual(j["source"], "ai")
        self.assertEqual(len(j["plan"]["days"]), 2)
        self.assertIn(trip.STANDING_TIP, j["plan"]["tips"])

    def test_bad_inputs(self):
        for kw in ({"city": "Paris"}, {"city": None}, {"days": 0}, {"days": 6}, {"days": "2"}, {"days": True},
                   {"interests": ["magic"]}, {"interests": "food"}, {"budget": "huge"}, {"notes": 5},
                   {"notes": "x" * 301}):
            r = self.plan(**kw)
            self.assertEqual(r.status_code, 400, kw)
            self.assertIn("error", r.get_json())

    def test_not_json(self):
        self.assertEqual(self.c.post("/api/plan", data="hello").status_code, 400)

    def test_oversized(self):
        self.assertEqual(self.c.post("/api/plan", json={"notes": "x" * 70000}).status_code, 413)

    def test_interests_deduped(self):
        seen = {}
        def spy(city, days, interests, budget, notes):
            seen["i"] = interests; return good_ai(city, days, interests, budget, notes)
        trip.call_ai = spy
        self.plan(interests=["food", "food", "nature"])
        self.assertEqual(seen["i"], ["nature", "food"])


class Fallback(Base):
    def test_ai_not_configured(self):
        def boom(*a): raise trip.AIUnavailable("AI is not configured on the server, so a built-in plan is shown.")
        trip.call_ai = boom
        j = self.plan(days=3).get_json()
        self.assertEqual(j["source"], "builtin"); self.assertIn("built-in", j["notice"])
        self.assertEqual(len(j["plan"]["days"]), 3)

    def test_real_call_without_key(self):
        trip.call_ai = self.orig
        os.environ.pop("GROQ_API_KEY", None)
        j = self.plan().get_json()
        self.assertEqual(j["source"], "builtin")

    def test_ai_rejected_cases(self):
        def mut(fn):
            def f(city, days, i, b, n):
                p = good_ai(city, days, i, b, n); fn(p); return p
            return f
        cases = {
            "price": lambda p: p["days"][0]["stops"][0].update(note="Entry costs 2000 tenge."),
            "symbol": lambda p: p["days"][0]["stops"][0].update(note="Tickets from $5."),
            "hours": lambda p: p["days"][0]["stops"][0].update(note="Open daily from 9:00."),
            "booking": lambda p: p["days"][0]["stops"][0].update(note="Your table is booked."),
            "wrong city": lambda p: p.update(city="Astana"),
            "extra key": lambda p: p.update(extra=1),
            "wrong day count": lambda p: p["days"].pop(),
            "bad slot": lambda p: p["days"][0]["stops"][0].update(slot="Night"),
            "one stop": lambda p: p["days"][0].update(stops=p["days"][0]["stops"][:1]),
            "empty name": lambda p: p["days"][0]["stops"][0].update(name=" "),
            "bad day number": lambda p: p["days"][1].update(day=5),
            "too many tips": lambda p: p.update(tips=["a"] * 5),
        }
        for name, fn in cases.items():
            trip.call_ai = mut(fn)
            j = self.plan().get_json()
            self.assertEqual(j["source"], "builtin", name)
            self.assertIn("rejected", j["notice"], name)

    def test_non_dict_ai(self):
        trip.call_ai = lambda *a: ["not", "a", "dict"]
        self.assertEqual(self.plan().get_json()["source"], "builtin")


class Builtin(unittest.TestCase):
    def test_all_combinations_valid_and_clean(self):
        for city in trip.CITIES:
            for d in range(1, 6):
                for ints in ([], ["food"], list(trip.INTERESTS)):
                    for b in trip.BUDGETS:
                        p = trip.builtin_plan(city, d, ints, b)
                        self.assertIsNotNone(trip.validate_plan(p, city, d, ai=False))
                        texts = [t for t in p["tips"] if t != trip.STANDING_TIP]
                        texts += [s["name"] + " " + s["note"] for dd in p["days"] for s in dd["stops"]]
                        self.assertFalse([t for t in texts if trip.CLAIM_RE.search(t)])

    def test_interest_order(self):
        p = trip.builtin_plan("Almaty", 1, ["active"], "low")
        names = [s["name"] for s in p["days"][0]["stops"]]
        self.assertTrue(set(names) <= {"Medeu", "Shymbulak", "Big Almaty Lake"}, names)

    def test_no_repeats_until_pool_ends(self):
        p = trip.builtin_plan("Almaty", 3, [], "low")
        names = [s["name"] for d in p["days"] for s in d["stops"]]
        self.assertEqual(len(names), len(set(names)))

    def test_free_time_when_pool_ends(self):
        p = trip.builtin_plan("Turkistan", 5, [], "low")
        names = [s["name"] for d in p["days"] for s in d["stops"]]
        self.assertIn("Free time", names)


class Trips(Base):
    def save(self, plan=None, **kw):
        plan = plan or self.plan().get_json()["plan"]
        body = {"plan": plan, "source": "ai", "confirmed": True, "idempotency_token": "tok-12345678"}
        body.update(kw)
        return self.c.post("/api/trips", json=body)

    def test_save_list_delete(self):
        r = self.save(); self.assertEqual(r.status_code, 201)
        self.assertEqual(r.get_json()["trip"]["id"], "TRIP-001")
        self.assertEqual(len(self.c.get("/api/trips").get_json()["trips"]), 1)
        self.assertEqual(self.c.delete("/api/trips/TRIP-001").status_code, 200)
        self.assertEqual(self.c.get("/api/trips").get_json()["trips"], [])
        self.assertEqual(self.c.delete("/api/trips/TRIP-001").status_code, 404)
        self.assertEqual(self.c.delete("/api/trips/bad").status_code, 404)

    def test_idempotent(self):
        self.save(); r = self.save()
        self.assertEqual(r.status_code, 200); self.assertTrue(r.get_json()["duplicate"])
        self.assertEqual(len(trip.TRIPS), 1)

    def test_two_tokens_two_trips(self):
        self.save(); r = self.save(idempotency_token="tok-87654321")
        self.assertEqual(r.get_json()["trip"]["id"], "TRIP-002")

    def test_requires_confirmation_and_token(self):
        self.assertEqual(self.save(confirmed=False).status_code, 400)
        self.assertEqual(self.save(confirmed="yes").status_code, 400)
        self.assertEqual(self.save(idempotency_token="x").status_code, 400)
        self.assertEqual(self.save(source="robot").status_code, 400)
        self.assertEqual(len(trip.TRIPS), 0)

    def test_edited_plan_is_validated(self):
        plan = self.plan().get_json()["plan"]
        plan["days"][0]["stops"][0]["name"] = "  "
        self.assertEqual(self.save(plan=plan).status_code, 400)
        plan = self.plan().get_json()["plan"]
        plan["days"][0]["stops"][0]["slot"] = "Night"
        self.assertEqual(self.save(plan=plan).status_code, 400)
        plan = self.plan().get_json()["plan"]
        for d in plan["days"]: d["stops"] = []
        self.assertEqual(self.save(plan=plan).status_code, 400)
        self.assertEqual(self.save(plan="nope").status_code, 400)
        self.assertEqual(self.save(plan={"city": "Paris"}).status_code, 400)

    def test_user_may_remove_stops_and_clear_notes(self):
        plan = self.plan().get_json()["plan"]
        plan["days"][0]["stops"] = plan["days"][0]["stops"][:1]
        plan["days"][1]["stops"][0]["note"] = ""
        r = self.save(plan=plan); self.assertEqual(r.status_code, 201)

    def test_limit(self):
        for i in range(trip.MAX_TRIPS):
            self.assertEqual(self.save(idempotency_token=f"token-{i:08d}").status_code, 201)
        self.assertEqual(self.save(idempotency_token="token-overflow").status_code, 400)


class Headers(Base):
    def test_page_and_headers(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Kazakhstan Trip Planner", r.get_data(as_text=True))
        self.assertIn("script-src 'self'", r.headers["Content-Security-Policy"])
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.plan().headers["Cache-Control"], "no-store")

    def test_errors_are_json(self):
        self.assertEqual(self.c.get("/nope").get_json(), {"error": "Not found."})
        self.assertEqual(self.c.get("/api/plan").status_code, 405)


import io, json as _json, urllib.error
from unittest import mock


class FakeResp:
    def __init__(self, content): self.body = _json.dumps({"choices": [{"message": {"content": content}}]}).encode()
    def read(self, n=-1): return self.body
    def __enter__(self): return self
    def __exit__(self, *a): return False


def http_error(code, text=b"{}"):
    return urllib.error.HTTPError("https://x", code, "err", {}, io.BytesIO(text))


class CallAI(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {"AI_API_KEY": "k-123", "AI_BASE_URL": "https://api.example.com/v1",
                                                "AI_MODEL": "m1"}, clear=False)
        self.env.start()
        self.plan_json = _json.dumps(good_ai("Almaty", 1, [], "low", ""))

    def tearDown(self): self.env.stop()

    def call(self): return trip.call_ai("Almaty", 1, [], "low", "")

    def test_success_and_request_shape(self):
        with mock.patch("app.urllib.request.urlopen", return_value=FakeResp(self.plan_json)) as uo:
            self.assertEqual(self.call()["city"], "Almaty")
        req = uo.call_args[0][0]
        self.assertEqual(req.full_url, "https://api.example.com/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"), "Bearer k-123")
        sent = _json.loads(req.data); self.assertEqual(sent["model"], "m1")
        self.assertIn("response_format", sent)

    def test_fenced_json_is_accepted(self):
        with mock.patch("app.urllib.request.urlopen", return_value=FakeResp("```json\n" + self.plan_json + "\n```")):
            self.assertEqual(self.call()["city"], "Almaty")
        with mock.patch("app.urllib.request.urlopen", return_value=FakeResp("Here you go: " + self.plan_json + " Enjoy!")):
            self.assertEqual(self.call()["city"], "Almaty")

    def test_json_mode_rejected_retries_without_it(self):
        calls = []
        def fake(req, timeout=None):
            calls.append(_json.loads(req.data))
            if len(calls) == 1: raise http_error(400)
            return FakeResp(self.plan_json)
        with mock.patch("app.urllib.request.urlopen", side_effect=fake):
            self.assertEqual(self.call()["city"], "Almaty")
        self.assertIn("response_format", calls[0]); self.assertNotIn("response_format", calls[1])

    def test_errors_become_ai_unavailable(self):
        cases = [(http_error(401, b'{"error":"bad key"}'), "did not accept"), (http_error(403), "did not accept"),
                 (http_error(429), "busy"), (http_error(500), "returned an error"),
                 (urllib.error.URLError("no network"), "could not be reached"),
                 (TimeoutError(), "took too long")]
        for exc, word in cases:
            with mock.patch("app.urllib.request.urlopen", side_effect=exc):
                with self.assertRaises(trip.AIUnavailable) as ctx:
                    self.call()
            self.assertIn(word, str(ctx.exception))
            self.assertNotIn("k-123", str(ctx.exception) + ctx.exception.detail)

    def test_error_detail_kept_for_check_script(self):
        with mock.patch("app.urllib.request.urlopen", side_effect=http_error(401, b'{"error":"bad key"}')):
            with self.assertRaises(trip.AIUnavailable) as ctx: self.call()
        self.assertIn("HTTP 401", ctx.exception.detail)

    def test_unreadable_answers(self):
        for content in ("not json at all", "[1,2,3]", ""):
            with mock.patch("app.urllib.request.urlopen", return_value=FakeResp(content)):
                try:
                    out = self.call()
                except trip.AIUnavailable:
                    continue
                self.assertFalse(isinstance(out, dict) and out.get("city"))

    def test_missing_key_and_bad_base(self):
        with mock.patch.dict(os.environ, {"AI_API_KEY": "", "GROQ_API_KEY": ""}):
            with self.assertRaises(trip.AIUnavailable): self.call()
        with mock.patch.dict(os.environ, {"AI_BASE_URL": "ftp://evil"}):
            with self.assertRaises(trip.AIUnavailable): self.call()

    def test_old_groq_names_still_work(self):
        with mock.patch.dict(os.environ, {"AI_API_KEY": "", "GROQ_API_KEY": "old-key", "AI_MODEL": "",
                                          "GROQ_MODEL": "old-model"}):
            key, base, model, _ = trip.ai_settings()
        self.assertEqual((key, model), ("old-key", "old-model"))

    def test_default_model_is_not_the_retired_one(self):
        with mock.patch.dict(os.environ, {"AI_MODEL": "", "GROQ_MODEL": ""}):
            self.assertEqual(trip.ai_settings()[2], "openai/gpt-oss-120b")


if __name__ == "__main__":
    unittest.main()
