"use strict";
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var form = $("trip-form"), planBtn = $("plan-btn"), formMsg = $("form-msg");
  var planCard = $("plan-card"), planBox = $("plan"), tipsBox = $("tips");
  var sourceNote = $("source-note"), staleNote = $("stale-note");
  var confirmBox = $("confirm"), saveBtn = $("save-btn"), saveMsg = $("save-msg");
  var savedBox = $("saved");
  var baseline = null, planSeq = 0, hasPlan = false, source = "builtin", token = newToken();

  function newToken() {
    var a = new Uint8Array(12);
    (window.crypto || window.msCrypto).getRandomValues(a);
    return Array.prototype.map.call(a, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function formData() {
    var interests = [];
    form.querySelectorAll('input[name="interests"]:checked').forEach(function (c) { interests.push(c.value); });
    return { city: $("city").value, days: parseInt($("days").value, 10), interests: interests,
             budget: $("budget").value, notes: $("notes").value.trim() };
  }
  function snapshot() { return JSON.stringify(formData()); }
  function api(method, url, body) {
    var opts = { method: method, headers: { "Content-Type": "application/json" } };
    if (body !== undefined) opts.body = JSON.stringify(body);
    return fetch(url, opts).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (!r.ok) { var e = new Error(data.error || "Something went wrong."); e.status = r.status; throw e; }
        return data;
      });
    });
  }

  function renderPlan(plan) {
    planBox.textContent = "";
    plan.days.forEach(function (day) {
      var card = el("div", "day");
      card.setAttribute("data-day", day.day);
      var head = el("p", "day-title", "Day " + day.day);
      var title = el("input", "day-name"); title.type = "text"; title.maxLength = 80; title.value = day.title;
      title.setAttribute("aria-label", "Title of day " + day.day);
      card.appendChild(head); card.appendChild(title);
      var list = el("div", "stops");
      day.stops.forEach(function (s) { list.appendChild(stopRow(s)); });
      card.appendChild(list);
      planBox.appendChild(card);
    });
    tipsBox.textContent = "";
    plan.tips.forEach(function (t) { tipsBox.appendChild(el("li", null, t)); });
  }
  function stopRow(s) {
    var row = el("div", "stop");
    row.setAttribute("data-slot", s.slot);
    row.appendChild(el("span", "slot", s.slot));
    var box = el("div");
    var name = el("input", "stop-name"); name.type = "text"; name.maxLength = 80; name.value = s.name;
    name.setAttribute("aria-label", s.slot + " place");
    var note = el("textarea", "stop-note"); note.rows = 2; note.maxLength = 200; note.value = s.note;
    note.setAttribute("aria-label", s.slot + " note");
    box.appendChild(name); box.appendChild(note);
    var rm = el("button", "rm", "Remove"); rm.type = "button";
    rm.addEventListener("click", function () { row.remove(); planEdited(); });
    row.appendChild(box); row.appendChild(rm);
    return row;
  }
  function collectPlan() {
    var days = [];
    planBox.querySelectorAll(".day").forEach(function (d, i) {
      var stops = [];
      d.querySelectorAll(".stop").forEach(function (r) {
        stops.push({ slot: r.getAttribute("data-slot"), name: r.querySelector(".stop-name").value.trim(),
                     note: r.querySelector(".stop-note").value.trim() });
      });
      days.push({ day: i + 1, title: d.querySelector(".day-name").value.trim(), stops: stops });
    });
    var tips = [];
    tipsBox.querySelectorAll("li").forEach(function (li) { tips.push(li.textContent); });
    return { city: baselineCity, days: days, tips: tips };
  }
  var baselineCity = "";

  function updateSave() {
    var stale = hasPlan && snapshot() !== baseline;
    staleNote.classList.toggle("hidden", !stale);
    saveBtn.disabled = !hasPlan || stale || !confirmBox.checked;
  }
  function planEdited() { confirmBox.checked = false; saveMsg.textContent = ""; updateSave(); }

  form.addEventListener("input", function () { formMsg.textContent = ""; if (hasPlan) { confirmBox.checked = false; } updateSave(); });
  form.addEventListener("change", function () { if (hasPlan) { confirmBox.checked = false; } updateSave(); });
  planBox.addEventListener("input", planEdited);
  confirmBox.addEventListener("change", updateSave);

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    var data = formData(), snap = snapshot(), mySeq = ++planSeq;
    formMsg.textContent = ""; formMsg.className = "msg";
    planBtn.disabled = true; planBtn.textContent = "Planning...";
    api("POST", "/api/plan", data).then(function (res) {
      if (mySeq !== planSeq || snap !== snapshot()) return;  // form changed while waiting: ignore the old answer
      baseline = snap; baselineCity = data.city; hasPlan = true; source = res.source; token = newToken();
      renderPlan(res.plan);
      planCard.classList.remove("hidden");
      sourceNote.className = res.source === "ai" ? "note" : "note warn";
      sourceNote.textContent = res.source === "ai"
        ? "Suggested by AI. AI can make mistakes: review every stop."
        : (res.notice || "Built-in plan from well-known landmarks (AI not used).");
      confirmBox.checked = false; saveMsg.textContent = "";
      updateSave();
    }).catch(function (e) {
      if (mySeq !== planSeq) return;
      formMsg.textContent = e.message;
    }).then(function () { planBtn.disabled = false; planBtn.textContent = "Plan my trip"; });
  });

  saveBtn.addEventListener("click", function () {
    saveMsg.className = "msg"; saveMsg.textContent = "";
    saveBtn.disabled = true;
    api("POST", "/api/trips", { plan: collectPlan(), source: source, confirmed: confirmBox.checked,
                                idempotency_token: token }).then(function (res) {
      saveMsg.className = "msg ok";
      saveMsg.textContent = "Saved as " + res.trip.id + (res.duplicate ? " (already saved)." : ".");
      token = newToken(); confirmBox.checked = false; loadTrips();
    }).catch(function (e) { saveMsg.textContent = e.message; }).then(updateSave);
  });

  function renderTrips(trips) {
    savedBox.textContent = "";
    if (!trips.length) { savedBox.appendChild(el("p", "empty", "No saved trips yet.")); return; }
    trips.forEach(function (t) {
      var d = el("details", "trip");
      d.appendChild(el("summary", null, t.id + " - " + t.city + ", " + t.days + (t.days === 1 ? " day" : " days") +
                       (t.source === "ai" ? " (AI plan)" : " (built-in plan)")));
      t.plan.days.forEach(function (day) {
        d.appendChild(el("strong", null, "Day " + day.day + ": " + day.title));
        var ul = el("ul");
        day.stops.forEach(function (s) { ul.appendChild(el("li", null, s.slot + ": " + s.name)); });
        d.appendChild(ul);
      });
      var del = el("button", "del", "Delete trip"); del.type = "button";
      del.addEventListener("click", function () {
        api("DELETE", "/api/trips/" + encodeURIComponent(t.id)).then(loadTrips).catch(function (e) { saveMsg.className = "msg"; saveMsg.textContent = e.message; });
      });
      d.appendChild(del);
      savedBox.appendChild(d);
    });
  }
  function loadTrips() {
    api("GET", "/api/trips").then(function (r) { renderTrips(r.trips); }).catch(function () {});
  }
  loadTrips();
})();
