// Search by municipality, postcode or street. Everything runs in the browser:
// municipalities/postcodes from search-index.json, streets from local-street-db,
// street -> municipality by point-in-polygon on data/boundaries.json.
(function () {
  var input = document.getElementById("q");
  var list = document.getElementById("results");
  var index = null, bounds = null, seq = 0, timer = null;
  var streets = new StreetLookup({ maxResults: 5000 });

  fetch(input.getAttribute("data-index")).then(function (r) { return r.json(); }).then(function (j) { index = j; run(); });

  function norm(s) {
    return s.normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  }

  function placeLabel(p) {
    var m = index.m[p[2]];
    return p[0] + " " + (norm(p[1]) === norm(m[0]) ? label(p[2]) : p[1] + ", " + label(p[2]));
  }

  function label(bfs) {
    var m = index.m[bfs];
    return /\(..\)$/.test(m[0]) ? m[0] : m[0] + " (" + m[1] + ")";
  }

  function local(q) {
    var out = [], seen = {}, nq = norm(q);
    if (!nq) return out;
    function add(bfs, text) {
      var key = bfs + "|" + text;
      if (!seen[key]) { seen[key] = 1; out.push({ bfs: bfs, text: text }); }
    }
    if (/^\d+$/.test(nq)) {
      index.p.forEach(function (p) { if (p[0].indexOf(nq) === 0) add(p[2], placeLabel(p)); });
      return out;
    }
    var starts = [], contains = [];
    Object.keys(index.m).forEach(function (bfs) {
      var n = norm(index.m[bfs][0]);
      if (n.indexOf(nq) === 0) starts.push(bfs);
      else if (n.indexOf(" " + nq) >= 0) contains.push(bfs);
    });
    starts.concat(contains).forEach(function (bfs) { add(bfs, label(bfs)); });
    index.p.forEach(function (p) {
      var n = norm(p[1]);
      if (n !== norm(index.m[p[2]][0]) && n.indexOf(nq) === 0) add(p[2], placeLabel(p));
    });
    return out;
  }

  // ---- boundaries ----
  function loadBounds() {
    if (bounds) return Promise.resolve(bounds);
    return fetch("data/boundaries.json").then(function (r) { return r.json(); }).then(function (j) {
      bounds = Object.keys(j).map(function (bfs) {
        var box = [Infinity, Infinity, -Infinity, -Infinity];
        var rings = j[bfs].map(function (flat) {
          var pts = new Float64Array(flat.length), x = 0, y = 0;
          for (var i = 0; i < flat.length; i += 2) {
            x += flat[i]; y += flat[i + 1]; pts[i] = x; pts[i + 1] = y;
            if (x < box[0]) box[0] = x; if (y < box[1]) box[1] = y;
            if (x > box[2]) box[2] = x; if (y > box[3]) box[3] = y;
          }
          return pts;
        });
        return { bfs: bfs, box: box, rings: rings };
      });
      return bounds;
    });
  }

  // WGS84 -> Swiss LV95 (swisstopo approximate formulas, ~1 m)
  function lv95(lon, lat) {
    var p = (lat * 3600 - 169028.66) / 10000, l = (lon * 3600 - 26782.5) / 10000;
    return [2600072.37 + 211455.93 * l - 10938.51 * l * p - 0.36 * l * p * p - 44.54 * l * l * l,
            1200147.07 + 308807.95 * p + 3745.25 * l * l + 76.63 * p * p - 194.56 * l * l * p + 119.79 * p * p * p];
  }

  function municipalityAt(lon, lat) {
    var e = lv95(lon, lat), x = e[0], y = e[1];
    for (var k = 0; k < bounds.length; k++) {
      var b = bounds[k];
      if (x < b.box[0] || x > b.box[2] || y < b.box[1] || y > b.box[3]) continue;
      var inside = false;
      b.rings.forEach(function (r) {
        for (var i = 0, j = r.length - 2; i < r.length; j = i, i += 2) {
          if ((r[i + 1] > y) !== (r[j + 1] > y) && x < (r[j] - r[i]) * (y - r[i + 1]) / (r[j + 1] - r[i + 1]) + r[i]) inside = !inside;
        }
      });
      if (inside) return b.bfs;
    }
    return null;
  }

  // Find streets; the query may end with a house number and/or a town ("Seestrasse 12 Wädenswil").
  // Tries the longest word prefix as street name first, the remaining words filter by town.
  function streetSearch(q, id) {
    var words = q.replace(/,/g, " ").split(/\s+/).filter(function (w) { return w && !/\d/.test(w); });
    return loadBounds().then(function () { return trySplit(words, words.length, id); });
  }

  function trySplit(words, k, id) {
    if (k < 1 || id !== seq) return Promise.resolve([]);
    var street = words.slice(0, k).join(" "), town = norm(words.slice(k).join(" "));
    if (street.replace(/\s/g, "").length < 3) return Promise.resolve([]);
    return streets.lookup(street).then(function (r) {
      var out = [], seen = {}, ns = norm(street);
      if (id !== seq || r.status !== "ready") return out;
      r.results.forEach(function (s) {
        if (!s.location || norm(s.display).indexOf(ns) !== 0) return;
        var bfs = municipalityAt(s.location[0], s.location[1]);
        if (!bfs || !index.m[bfs]) return;
        if (town && norm(index.m[bfs][0] + " " + s.placeLabel).indexOf(town) < 0) return;
        var text = s.display + ", " + label(bfs);
        if (!seen[text]) { seen[text] = 1; out.push({ bfs: bfs, text: text }); }
      });
      return out.length || k === 1 ? out : trySplit(words, k - 1, id);
    });
  }

  var LOADING = { en: "Searching\u2026", de: "Suche\u2026", fr: "Recherche\u2026", it: "Ricerca\u2026" };

  function show(items, loading) {
    list.innerHTML = "";
    items.slice(0, 15).forEach(function (it) {
      var li = document.createElement("li"), a = document.createElement("a");
      a.href = index.m[it.bfs][2];
      a.textContent = it.text;
      li.appendChild(a);
      list.appendChild(li);
    });
    if (loading) {
      var li = document.createElement("li");
      li.textContent = LOADING[window.siteLang] || LOADING.en;
      list.appendChild(li);
    }
  }

  function run() {
    if (!index) { if (input.value) show([], true); return; }
    var q = input.value, id = ++seq;
    var found = local(q).slice(0, 8);
    var streetQuery = q.replace(/[\d,\s]/g, "").length >= 3;
    show(found, streetQuery);
    clearTimeout(timer);
    if (!streetQuery) return;
    timer = setTimeout(function () {
      streetSearch(q, id).then(function (more) {
        if (id === seq) show(found.concat(more.slice(0, 15 - found.length)));
      }).catch(function () { if (id === seq) show(found); });
    }, 250);
  }

  input.addEventListener("input", run);
  input.addEventListener("keydown", function (e) {
    var first = list.querySelector("a");
    if (e.key === "Enter" && first) location.href = first.href;
  });
})();
