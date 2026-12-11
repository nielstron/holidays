"""GeoJSON (LV95) -> compact {"<bfs>": [[x0, y0, dx1, dy1, ...], ...]} with delta-encoded rings."""
import json, sys

src, out = sys.argv[1:]
res = {}
for f in json.load(open(src))["features"]:
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        for ring in poly:  # outer and holes; even-odd test in the browser handles holes
            flat, px, py = [], 0, 0
            for x, y in ring:
                x, y = round(x), round(y)
                flat += [x - px, y - py]; px, py = x, y
            res.setdefault(str(int(f["properties"]["BFS_NUMMER"])), []).append(flat)
json.dump(res, open(out, "w"), separators=(",", ":"))
print(f"{len(res)} municipalities, {sum(len(r) for v in res.values() for r in v) // 2} points -> {out}")
