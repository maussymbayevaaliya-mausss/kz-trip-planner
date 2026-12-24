"use strict";
(function () {
  var $ = function (id) { return document.getElementById(id); };
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function call(method, url, body) {
    var opts = { method: method, headers: { "Content-Type": "application/json" } };
    if (body !== undefined) opts.body = JSON.stringify(body);
    return fetch(url, opts).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (!r.ok && !data.reply) { throw new Error(data.error || "Something went wrong."); }
        return data;
      });
    });
  }

  // ---- Weather ----
  var wBox = $("weather-box"), wNote = $("weather-note"), wSeq = 0;
  function dayName(iso) {
    var p = iso.split("-");
    var d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
    return d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
  }
  function loadWeather() {
    var city = $("city").value, days = $("days").value, mine = ++wSeq;
    wNote.textContent = "Loading the forecast...";
    call("GET", "/api/weather?city=" + encodeURIComponent(city) + "&days=" + encodeURIComponent(days)).then(function (r) {
      if (mine !== wSeq) { return; }
      wBox.textContent = "";
      if (!r.available) { wNote.textContent = r.notice; return; }
      r.days.forEach(function (d) {
        var tile = el("div", "wx-day");
        tile.appendChild(el("div", "wx-date", dayName(d.date)));
        var t = (d.max === null ? "?" : d.max + "°") + " / " + (d.min === null ? "?" : d.min + "°");
        tile.appendChild(el("div", "wx-temp", t));
        tile.appendChild(el("div", "wx-sum", d.summary));
        if (d.rain !== null) { tile.appendChild(el("div", "wx-sum", "Rain chance " + d.rain + "%")); }
        wBox.appendChild(tile);
      });
      wNote.textContent = city + ": " + r.notice + " Source: " + r.source + ".";
    }).catch(function () {
      if (mine !== wSeq) { return; }
      wBox.textContent = "";
      wNote.textContent = "The weather forecast is not available right now.";
    });
  }
  $("city").addEventListener("change", loadWeather);
  $("days").addEventListener("change", loadWeather);
  loadWeather();

  // ---- Chat ----
  var log = $("chat-log"), input = $("chat-input"), btn = $("chat-btn"), msg = $("chat-msg");
  var history = [], busy = false;
  function bubble(kind, text) {
    var b = el("div", "bubble " + kind, text);
    log.appendChild(b); log.scrollTop = log.scrollHeight; return b;
  }
  function ask(question) {
    question = question.trim();
    if (!question || busy) { return; }
    busy = true; btn.disabled = true; msg.textContent = "";
    bubble("user", question); input.value = "";
    var wait = bubble("bot", "...");
    call("POST", "/api/chat", { city: $("city").value, message: question, history: history.slice(-6) }).then(function (r) {
      wait.textContent = r.reply;
      if (r.source === "ai") {
        history.push({ role: "user", content: question }); history.push({ role: "assistant", content: r.reply });
        history = history.slice(-6);
      }
    }).catch(function (e) {
      wait.remove(); msg.textContent = e.message;
    }).then(function () { busy = false; btn.disabled = false; });
  }
  $("chat-form").addEventListener("submit", function (ev) { ev.preventDefault(); ask(input.value); });
  $("quick").addEventListener("click", function (ev) {
    var q = ev.target.getAttribute && ev.target.getAttribute("data-q");
    if (q) { ask(q); }
  });
  $("city").addEventListener("change", function () { history = []; });
})();
