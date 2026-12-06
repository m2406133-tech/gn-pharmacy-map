"""OpenStreetMap 에서 바탕 지도용 데이터를 한 번 받아 자료/ 에 저장한다 (build_leaflet2.py 가 파일에 넣음).
usage: python fetch_osm_base.py
 - 자료/roads_wide.json : 도로 [{n,h,g}]
 - 자료/base_osm.json   : 바다·숲·공원·학교·건물 면, 이름표
데이터 © OpenStreetMap contributors (ODbL)
"""
import json, re, pathlib, urllib.parse, urllib.request
from collections import defaultdict

S = pathlib.Path(__file__).parent / "자료"
BBOX = "35.0950,128.8040,35.1060,128.8260"  # 남,서,북,동: 합친 지도 칸 범위 + 여백

def overpass(q):
    data = urllib.parse.urlencode({"data": f"[out:json][timeout:90];{q}out geom tags;"}).encode()
    for url in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
                "https://overpass.kumi.systems/api/interpreter"):
        try:
            req = urllib.request.Request(url, data, {"User-Agent": "grid-map-builder"})
            return json.load(urllib.request.urlopen(req, timeout=120))["elements"]
        except Exception as e:
            print("retry:", url, e)
    raise SystemExit("Overpass 서버가 모두 응답하지 않습니다. 잠시 뒤 다시 실행하세요.")

pts = lambda g: [[round(p["lat"], 6), round(p["lon"], 6)] for p in g]

# 도로
roads = [{"n": w["tags"].get("name", ""), "h": w["tags"]["highway"], "g": pts(w["geometry"])}
         for w in overpass(f'way["highway"]({BBOX});')]
(S / "roads_wide.json").write_text(json.dumps(roads, ensure_ascii=False), encoding="utf-8")

# 바탕 면과 이름표
els = overpass("(" + "".join(f'nwr["{k}"]({BBOX});' for k in
               ("building", "landuse", "natural", "leisure", "amenity")) + ");")
layers = defaultdict(list)
labels = []
apt = defaultdict(list)
coast = {}
for e in els:
    t = e.get("tags", {})
    if e["type"] == "node":
        if t.get("name") and "amenity" in t:
            labels.append({"p": [round(e["lat"], 6), round(e["lon"], 6)], "n": t["name"], "k": "poi"})
        continue
    if e["type"] != "way":
        continue  # relation 은 '조선반도' 하나뿐이라 뺌
    g = pts(e["geometry"])
    if t.get("natural") == "coastline":
        coast[e["id"]] = g
    elif "building" in t:
        layers["building"].append(g)
        if t["building"] == "apartments" and t.get("name"):
            apt[re.sub(r"\s*\d+동$", "", t["name"])].extend(g)
    elif t.get("natural") == "wood" or t.get("landuse") == "forest":
        layers["wood"].append(g)
    elif t.get("leisure") in ("park", "pitch", "playground", "stadium") or t.get("landuse") == "village_green":
        layers["park"].append(g)
    elif t.get("amenity") in ("school", "kindergarten"):
        layers["school"].append(g)
    elif t.get("landuse") == "industrial":
        layers["industrial"].append(g)
    elif t.get("landuse") == "residential":
        layers["residential"].append(g)
    else:
        continue
    if t.get("name") and ("building" not in t or t["building"] == "school"):
        labels.append({"p": [sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)], "n": t["name"], "k": "area"})
for n, g in apt.items():
    labels.append({"p": [sum(p[0] for p in g) / len(g), sum(p[1] for p in g) / len(g)], "n": n, "k": "area"})

# 바다: 해안선은 진행 방향 오른쪽이 바다. 두 해안선을 이어 붙이고 남쪽 바깥으로 닫는다.
a, b = coast[304588051], coast[304585073]
assert a[-1] == b[0], "해안선 순서가 바뀌었습니다"
line = a + b[1:]
layers["sea"].append(line + [[35.05, line[-1][1]], [35.05, 128.80], [line[0][0], 128.80]])

out = {"layers": layers, "labels": labels}
(S / "base_osm.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print("roads", len(roads), {k: len(v) for k, v in layers.items()}, "labels", len(labels))
