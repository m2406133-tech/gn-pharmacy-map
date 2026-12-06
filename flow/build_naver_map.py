import json, re, sys, pathlib

S = pathlib.Path(__file__).parent / "자료"
src = (S / "build_grid_map.py").read_text(encoding="utf-8")
HTML = re.search(r'HTML = r"""(.*?)"""', src, re.S).group(1)
key = re.search(r"NCP_KEY_ID = '([^']+)'", pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")).group(1)
out = sys.argv[2]

# head: Leaflet -> Naver Maps
HTML = HTML.replace(
    '<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">\n'
    '<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>',
    '<script>window.navermap_authFailure=function(){document.getElementById("authErr").hidden=false}</script>\n'
    f'<script src="https://oapi.map.naver.com/openapi/v3/maps.js?ncpKeyId={key}"></script>')
HTML = HTML.replace('#map .leaflet-tile-pane{filter:grayscale(1) brightness(.75)}',
    '#authErr{background:#fff4cc;border:1px solid #f0dc8c;border-radius:8px;padding:10px 14px;margin:0 18px 8px;font-size:13px}\n'
    '.tip{position:fixed;pointer-events:none;background:#191919;color:#fff;font-size:12px;padding:6px 9px;border-radius:6px;display:none;z-index:9999;line-height:1.5}\n'
    '.pin{background:#fff;border:1px solid #ccc;border-radius:6px;padding:2px 7px;font-size:12px;white-space:nowrap;box-shadow:0 1px 3px rgba(0,0,0,.2);transform:translate(10px,-50%)}\n'
    '.dot{width:12px;height:12px;border-radius:50%;background:#dc3c3d;border:2px solid #fff;box-shadow:0 0 0 1px #999;transform:translate(-50%,-50%)}')
HTML = HTML.replace('#map{height:640px;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;background:#333}',
                    '#map{height:640px;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;overflow:hidden}')
HTML = HTML.replace('<div class="wrap"><div id="map"></div>',
    '<div id="authErr" hidden><b>네이버 지도 인증에 실패했습니다.</b> 이 파일은 네이버 클라우드에 등록된 주소에서만 지도가 나옵니다. '
    '파일을 더블클릭해서 열면(file://) 지도가 나오지 않습니다.</div>\n<div class="wrap"><div id="map"></div>')
HTML = HTML.replace("바탕: Esri 위성사진, 도로선: OpenStreetMap.", "바탕: 네이버 지도.")
HTML = HTML.replace("</body>", '<div class="tip" id="tip"></div></body>')

# script: Leaflet map code -> Naver map code
js_old = HTML[HTML.index("const map=L.map("):HTML.index("function val(")]
js_new = r"""const N=naver.maps, LL=(p)=>new N.LatLng(p[0],p[1]);
const map=new N.Map('map',{center:LL(C),zoom:17,scrollWheel:false,zoomControl:true,zoomControlOptions:{position:N.Position.TOP_LEFT}});
let cellShapes=[];
new N.Circle({map,center:LL(C),radius:200,strokeColor:'#191919',strokeWeight:2,strokeStyle:'shortdash',fillOpacity:0,clickable:false});
new N.Marker({map,position:LL(C),icon:{content:'<div style="position:relative"><div class="dot"></div><div class="pin" style="position:absolute;left:0;top:0">드림빌딩 (안골로 338)</div></div>',anchor:new N.Point(0,0)},zIndex:1000});
const tipEl=document.getElementById('tip');
"""
HTML = HTML.replace(js_old, js_new)
HTML = HTML.replace("function draw(){cellLayer.clearLayers();", "function draw(){cellShapes.forEach(s=>s.setMap(null));cellShapes=[];")
HTML = HTML.replace(
    "  L.polygon(c.poly,{color:'#fff',weight:.6,opacity:.5,fillColor:color(v),fillOpacity:.72}).bindTooltip(tip,{sticky:true}).addTo(cellLayer)});\n"
    " roadLayer.bringToFront&&roadLayer.eachLayer(l=>l.bringToFront&&l.bringToFront());",
    "  const pg=new N.Polygon({map,paths:[c.poly.map(LL)],strokeColor:'#fff',strokeWeight:.8,strokeOpacity:.7,fillColor:color(v),fillOpacity:.6,clickable:true});\n"
    "  N.Event.addListener(pg,'mousemove',e=>{const d=e.domEvent;tipEl.innerHTML=tip;tipEl.style.display='block';tipEl.style.left=(d.clientX+12)+'px';tipEl.style.top=(d.clientY+12)+'px'});\n"
    "  N.Event.addListener(pg,'mouseout',()=>{tipEl.style.display='none'});\n"
    "  cellShapes.push(pg)});")
HTML = HTML.replace("const C50=__C50__, C100=__C100__, ROADS=__ROADS__;", "const C50=__C50__, C100=__C100__;")
assert "L." not in re.sub(r"<style>.*?</style>", "", HTML, flags=re.S).replace("LL(", "").replace("LL=", ""), "leaflet leftovers"

def label(c):
    return f"드림빌딩 {'북' if c['dy']>0 else '남'}{abs(c['dy'])}m·{'동' if c['dx']>0 else '서'}{abs(c['dx'])}m"
cells50 = json.loads((S / "cells50.json").read_text(encoding="utf-8"))
cells100 = json.loads((S / "cells100.json").read_text(encoding="utf-8"))
for c in cells50 + cells100:
    c["label"] = label(c)
HTML = HTML.replace("__C50__", json.dumps(cells50, ensure_ascii=False)).replace("__C100__", json.dumps(cells100, ensure_ascii=False))
pathlib.Path(out).write_text(HTML, encoding="utf-8")
print("ok", len(cells50), len(cells100))
