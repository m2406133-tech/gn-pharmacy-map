"""Overture Maps 건물 윤곽(OSM + 머신러닝 추정 건물)을 받아 자료/buildings_overture.json 에 저장한다.
OSM 에는 용원 상가 건물이 거의 없어서 이 데이터로 바탕 지도의 건물을 그린다 (build_leaflet2.py).
usage: pip install duckdb  →  python fetch_overture_buildings.py [릴리스, 기본 2026-11-18.0]
데이터 © Overture Maps Foundation, OpenStreetMap contributors (ODbL)
"""
import json, sys, pathlib
import duckdb

S = pathlib.Path(__file__).parent / "자료"
release = sys.argv[1] if len(sys.argv) > 1 else "2026-11-18.0"
W, SO, E, N = 128.8040, 35.0950, 128.8260, 35.1060  # fetch_osm_base.py 의 BBOX 와 같은 범위

con = duckdb.connect()
con.sql("INSTALL spatial; LOAD spatial; INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
rows = con.sql(f"""SELECT ST_AsGeoJSON(geometry) FROM read_parquet(
  's3://overturemaps-us-west-2/release/{release}/theme=buildings/type=building/*', hive_partitioning=1)
  WHERE bbox.xmin BETWEEN {W} AND {E} AND bbox.ymin BETWEEN {SO} AND {N}""").fetchall()

out = []
for (gj,) in rows:
    g = json.loads(gj)
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for poly in polys:  # 바깥 테두리만 씀
        out.append([[round(y, 6), round(x, 6)] for x, y in poly[0]])
(S / "buildings_overture.json").write_text(json.dumps(out), encoding="utf-8")
print("buildings", len(out))
