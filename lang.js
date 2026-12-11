// Language switch: shows elements with data-l="<lang>" and hides the others.
// Picks the saved choice, else the browser's preferred language, else English.
(function () {
  var LANGS = ["en", "de"];
  var box = document.getElementById("lang");

  function saved() {
    try { return localStorage.getItem("lang"); } catch (e) { return null; }
  }

  function pick() {
    var s = saved();
    if (LANGS.indexOf(s) >= 0) return s;
    var prefs = navigator.languages || [navigator.language || "en"];
    for (var i = 0; i < prefs.length; i++) {
      var l = prefs[i].slice(0, 2).toLowerCase();
      if (LANGS.indexOf(l) >= 0) return l;
    }
    return "en";
  }

  function apply(l) {
    document.documentElement.lang = l;
    var els = document.querySelectorAll("[data-l]");
    for (var i = 0; i < els.length; i++) els[i].hidden = els[i].getAttribute("data-l") !== l;
    var t = document.querySelector("title");
    if (t.getAttribute("data-" + l)) document.title = t.getAttribute("data-" + l);
    box.value = l;
  }

  box.addEventListener("change", function () {
    try { localStorage.setItem("lang", box.value); } catch (e) {}
    apply(box.value);
  });
  apply(pick());
})();
