// Language switch, localized dates and the customary-holidays toggle.
(function () {
  var LANGS = ["en", "de", "fr", "it"];
  var LOCALES = { en: "en-GB", de: "de-CH", fr: "fr-CH", it: "it-CH" };
  var box = document.getElementById("lang");

  function pick() {
    var s = null;
    try { s = localStorage.getItem("lang"); } catch (e) {}
    if (LANGS.indexOf(s) >= 0) return s;
    var prefs = navigator.languages || [navigator.language || "en"];
    for (var i = 0; i < prefs.length; i++) {
      var l = prefs[i].slice(0, 2).toLowerCase();
      if (LANGS.indexOf(l) >= 0) return l;
    }
    return "en";
  }

  function format(iso, opts, l) {
    var p = iso.split("-");
    var s = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])).toLocaleDateString(LOCALES[l], Object.assign({ timeZone: "UTC" }, opts));
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  function apply(l) {
    document.documentElement.lang = l;
    var els = document.querySelectorAll("[data-l]");
    for (var i = 0; i < els.length; i++) els[i].hidden = els[i].getAttribute("data-l") !== l;
    var t = document.querySelector("title");
    if (t.getAttribute("data-title-" + l)) document.title = t.getAttribute("data-title-" + l);
    els = document.querySelectorAll("[data-placeholder-" + l + "]");
    for (i = 0; i < els.length; i++) els[i].placeholder = els[i].getAttribute("data-placeholder-" + l);
    els = document.querySelectorAll("[data-date]");
    for (i = 0; i < els.length; i++) els[i].textContent = format(els[i].getAttribute("data-date"), { day: "numeric", month: "long", year: "numeric" }, l);
    els = document.querySelectorAll("[data-weekday]");
    for (i = 0; i < els.length; i++) els[i].textContent = format(els[i].getAttribute("data-weekday"), { weekday: "long" }, l);
    box.value = l;
    window.siteLang = l;
  }

  box.addEventListener("change", function () {
    try { localStorage.setItem("lang", box.value); } catch (e) {}
    apply(box.value);
  });
  apply(pick());

  var cust = document.getElementById("customary");
  if (cust) {
    var update = function () {
      var rows = document.querySelectorAll("tr[data-customary]");
      for (var i = 0; i < rows.length; i++) rows[i].hidden = !cust.checked;
    };
    cust.addEventListener("change", update);
    update();
  }
})();
