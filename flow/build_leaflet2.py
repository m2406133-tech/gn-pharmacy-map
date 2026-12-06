"""API 키·인터넷 없이 열리는 Leaflet 지도: 드림빌딩 200m 칸 + 용원로 칸, 골목 도로선, 요일·시간대·칸 크기, 바탕 지도 끄기.
Leaflet 코드(자료/leaflet/)와 OSM 바탕 데이터(자료/base_osm.json, fetch_osm_base.py 로 받음)를 파일 안에 넣는다.
usage: python build_leaflet2.py <out.html>
"""
import json, sys, pathlib

S = pathlib.Path(__file__).parent / "자료"
load = lambda n: json.loads((S / n).read_text(encoding="utf-8"))
out = sys.argv[1]

# 칸: build_naver2.py both 와 같은 방식
cells50 = load("cells50.json")
plan = load("ywplan.json")
have = {(c["dx"], c["dy"]): c for c in cells50 + load("yw_new.json")}
yw_cells = [have[tuple(p)] for p in plan["plan"]]
road = plan["roadTM"]
def ry(x):
    for (x0, y0), (x1, y1) in zip(road, road[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return road[0][1] if x < road[0][0] else road[-1][1]
yw = {(c["dx"], c["dy"]) for c in yw_cells}
def label(c):
    s = f"드림빌딩 {'북' if c['dy']>0 else '남'}{abs(c['dy'])}m·{'동' if c['dx']>0 else '서'}{abs(c['dx'])}m"
    if (c["dx"], c["dy"]) in yw:
        east = round((c["dx"] - road[0][0]) / 10) * 10
        side = c["dy"] - ry(c["dx"])
        s += f" / 안골로 교차로에서 동쪽 {east}m · 용원로 {'북' if side > 0 else '남'}쪽 {abs(round(side / 5) * 5)}m"
    return s
c50 = list({(c["dx"], c["dy"]): c for c in cells50 + yw_cells}.values())
by = {(c["dx"], c["dy"]): c for c in c50}
c100 = []
for (dx, dy) in by:
    if (dx - 25) % 100 or (dy - 25) % 100:
        continue
    kids = [by.get(k) for k in [(dx, dy), (dx + 50, dy), (dx + 50, dy + 50), (dx, dy + 50)]]
    if not all(kids):
        continue
    sw, se, ne, nw = kids
    c100.append({"dx": dx + 25, "dy": dy + 25,
                 "time": [sum(k["time"][i] for k in kids) for i in range(6)],
                 "day": [sum(k["day"][i] for k in kids) for i in range(7)],
                 "poly": [sw["poly"][0], se["poly"][1], ne["poly"][2], nw["poly"][3]]})
for c in c50 + c100:
    c["label"] = label(c)

# 도로: OpenStreetMap (자료/roads_wide.json), 보행로·계단은 뺌
roads = [r for r in load("roads_wide.json") if r["h"] not in ("footway", "steps", "path", "cycleway")]

# 바탕: OSM 면·이름표 + Overture 건물 윤곽(OSM 에 없는 상가 건물 포함, fetch_overture_buildings.py)
basemap = load("base_osm.json")
basemap["layers"]["building"] = load("buildings_overture.json")

HTML = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>드림빌딩 주변 + 용원로 골목별 유동인구 (2026년 9월)</title>
<style>__LEAFLET_CSS__</style>
<script>__LEAFLET_JS__</script>
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.6 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#191919;background:#f6f6f4;word-break:keep-all}
header{padding:14px 18px 4px}h1{font-size:20px;margin:0}.sub{color:#666;font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:8px 18px}
.grp{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.grp b{font-size:13px;color:#666;font-weight:600;margin-right:2px}
.grp button{border:1px solid #ddd;background:#fff;border-radius:999px;padding:4px 11px;font:inherit;font-size:13px;cursor:pointer;color:#191919}
.grp button.on{background:#191919;color:#fff;border-color:#191919}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px;padding:4px 18px 24px}
#map{height:640px;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;background:#f2efe9}
#map.nomap{background:#fff}#map.nomap .leaflet-base-pane{visibility:hidden}
.area-lbl,.poi-lbl{background:none;border:none;box-shadow:none;padding:0;color:#555;font-size:11px;text-shadow:0 0 2px #fff,0 0 2px #fff,0 0 2px #fff;display:none}
.area-lbl{color:#4a6b3a;font-weight:600}.area-lbl:before,.poi-lbl:before{display:none}
#map.z16 .area-lbl,#map.z17 .poi-lbl{display:block}#map.nomap .area-lbl,#map.nomap .poi-lbl{display:none}
.est{display:inline-block;margin-left:6px;font-size:12px;font-weight:600;color:#8a5a00;background:#fff4cc;border-radius:4px;padding:0 5px}
.card{background:#fff;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;padding:14px 16px;margin-bottom:14px;font-size:13px}
.card h2{font-size:15px;margin:0 0 6px}
.lg{display:flex;flex-direction:column;gap:4px}.lg div{display:flex;align-items:center;gap:8px;font-variant-numeric:tabular-nums}
.lg i{width:22px;height:14px;border-radius:3px;display:inline-block}
.road-lbl{background:none;border:none;box-shadow:none;color:#191919;font-weight:700;font-size:12px;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff}
.road-lbl:before{display:none}
.note{color:#666;line-height:1.7}
ol{padding-left:18px;margin:4px 0}li{margin:2px 0}
@media(max-width:900px){.wrap{grid-template-columns:minmax(0,1fr)}#map{height:460px}}
</style></head><body>
<header><h1>드림빌딩 주변 + 용원로 골목별 유동인구</h1>
<div class="sub">소상공인365 상세분석을 칸마다 따로 돌려 받은 값 · 2026년 9월 · 유동인구 SKT 추정 · 칸 크기 50m 또는 100m</div></header>
<div class="bar">
 <div class="grp" id="gD"><b>요일</b></div>
 <div class="grp" id="gT"><b>시간대</b></div>
 <div class="grp" id="gS"><b>칸 크기</b></div>
 <div class="grp"><button id="mapBtn">바탕 지도 끄기</button></div>
</div>
<div class="wrap"><div id="map"></div>
<div>
 <div class="card"><h2 id="lgT"></h2><div class="lg" id="lg"></div>
  <p class="note" id="lgN" style="margin:8px 0 0"></p></div>
 <div class="card"><h2>붐비는 칸 순위</h2><ol id="top"></ol><p class="note" style="margin:6px 0 0">칸에 마우스를 올리면 시간대별·요일별 숫자가 나옵니다.</p></div>
 <div class="card note"><b>읽을 때 주의</b><br>
 · 소상공인365는 휴대폰 신호로 인구를 추정합니다. 칸 안의 길에 있었는지, 건물(아파트·상가) 안에 있었는지 구분하지 못합니다.<br>
 · 100m 칸은 50m 칸 4개를 더한 값입니다(계산). 드림빌딩 주변에서 소상공인365의 100m 칸 값과 비교했을 때 차이가 2.2% 이내였습니다.<br>
 · 칸 색은 모두 시간당 인원입니다. 시간당 인원 = 그 시간대 인원 ÷ 시간대 길이(계산).<br>
 · 소상공인365는 요일별 인원과 시간대별 인원을 따로만 줍니다. 그래서 요일과 시간대를 함께 고르면 <b>그 요일 하루 인원 × 그 칸의 시간대 비율</b>로 추정합니다. 요일마다 시간대 흐름이 같다고 가정한 값이라서, 예를 들어 주말 아침이 평일보다 한산한 차이는 반영하지 못합니다.<br>
 · 드림빌딩 반경 200m 칸과 용원로 칸(용원로 양쪽 약 100m 폭)을 합쳤습니다. 점선 원: 드림빌딩 반경 200m. 진한 선: 큰길, 가는 선: 골목.<br>
 · 바탕·도로선: OpenStreetMap 데이터, 건물: Overture Maps 건물 윤곽(2026년 12월에 받음)을 파일 안에 넣어 그렸습니다. 그래서 인터넷 없이도 열립니다. 건물 윤곽 대부분은 위성 사진에서 머신러닝으로 추정한 것이라 실제 모양과 조금 다를 수 있습니다. 확대하면 공원·학교·아파트 이름과 병원 같은 시설 이름이 나옵니다.</div>
</div></div>
<script>
const C50=__C50__, C100=__C100__, ROADS=__ROADS__, BASEMAP=__BASEMAP__;
const DREAM=[35.101288,128.809938];
const BANDS=[{k:'하루 전체',h:24},{k:'05~09시',h:4},{k:'09~12시',h:3},{k:'12~14시',h:2},{k:'14~18시',h:4},{k:'18~23시',h:5},{k:'23~05시',h:6}];
const DAYS=['월','화','수','목','금','토','일'];
const STEPS=['#cce3fd','#9dc8f7','#6aabf1','#338ced','#2370cd','#1757ac','#0e3d7e'];
const map=L.map('map',{scrollWheelZoom:false});
map.attributionControl.setPrefix('Leaflet').addAttribution('© OpenStreetMap contributors · Overture Maps Foundation');
map.createPane('base').style.zIndex=150;
const baseR=L.canvas({pane:'base'});
const lp=map.createPane('lbl');lp.style.zIndex=450;lp.style.pointerEvents='none';
const STYLE={sea:{fillColor:'#aad3df',color:'#aad3df'},wood:{fillColor:'#add19e',color:'#add19e'},residential:{fillColor:'#e0dfdf',color:'#e0dfdf'},
 industrial:{fillColor:'#ebdbe8',color:'#ebdbe8'},park:{fillColor:'#c8facc',color:'#a5d6a7'},school:{fillColor:'#ffffe5',color:'#d9c9a3'},building:{fillColor:'#d9d0c9',color:'#c4b6ab'}};
['sea','wood','residential','industrial','park','school','building'].forEach(k=>(BASEMAP.layers[k]||[]).forEach(g=>
 L.polygon(g,{...STYLE[k],weight:k==='building'?.7:1,fillOpacity:1,renderer:baseR,interactive:false}).addTo(map)));
BASEMAP.labels.forEach(l=>L.tooltip({permanent:true,direction:'center',className:l.k==='poi'?'poi-lbl':'area-lbl',pane:'lbl'}).setLatLng(l.p).setContent(l.n).addTo(map));
function zoomCls(){const z=map.getZoom(),el=document.getElementById('map');el.classList.toggle('z16',z>=16);el.classList.toggle('z17',z>=17)}
map.on('zoomend',zoomCls);
map.fitBounds(L.latLngBounds(C50.flatMap(c=>c.poly)),{padding:[10,10]});zoomCls();
const cellLayer=L.layerGroup().addTo(map);
const roadLayer=L.layerGroup().addTo(map);
const MAIN=['trunk','primary','primary_link','secondary'];
const named={};
ROADS.forEach(r=>{const main=MAIN.includes(r.h);
 L.polyline(r.g,{color:'#3a3a3a',weight:main?3.5:1.6,opacity:main?.85:.7,interactive:false}).addTo(roadLayer);
 if(r.n&&main){(named[r.n]=named[r.n]||[]).push(r.g)}});
const inView=L.latLngBounds(C50.flatMap(c=>c.poly));
Object.entries(named).forEach(([n,ways])=>{const pts=ways.flat().filter(p=>inView.contains(p));if(!pts.length)return;
 L.tooltip({permanent:true,direction:'center',className:'road-lbl'}).setLatLng(pts[Math.floor(pts.length/2)]).setContent(n).addTo(roadLayer)});
L.circle(DREAM,{radius:200,color:'#191919',weight:2,dashArray:'6 6',fill:false,interactive:false}).addTo(map);
L.circleMarker(DREAM,{radius:6,color:'#fff',weight:2,fillColor:'#dc3c3d',fillOpacity:1}).addTo(map).bindTooltip('드림빌딩 (안골로 338)',{permanent:true,direction:'right',offset:[8,0]});
const DOPT=['모든 요일 평균',...DAYS.map(d=>d+'요일')];
let band=0,day=0,size=50,showMap=true;
// day 0 = 모든 요일 평균, 1..7 = 월..일 / band 0 = 하루 전체, 1..6 = 시간대
function val(c,d,b){const tot=c.time.reduce((a,x)=>a+x,0);const dayTot=d===0?tot:c.day[d-1];
 const share=b===0?1:(tot?c.time[b-1]/tot:0);return dayTot*share/BANDS[b].h}
function cur(c){return val(c,day,band)}
const isEst=()=>day>0&&band>0;
function thresholds(){const cs=size===50?C50:C100;const all=[];cs.forEach(c=>{for(let d=0;d<8;d++)for(let b=0;b<7;b++)all.push(val(c,d,b))});all.sort((a,b)=>a-b);
 const q=p=>all[Math.min(all.length-1,Math.floor(p*all.length))];return [q(.3),q(.5),q(.65),q(.78),q(.88),q(.95)].map(v=>Math.max(1,Math.round(v)))}
let TH=[];
function color(v){let i=0;while(i<TH.length&&v>=TH[i])i++;return STEPS[i]}
function fmt(n){return Math.round(n).toLocaleString()}
function draw(){cellLayer.clearLayers();TH=thresholds();const cs=size===50?C50:C100;
 const what=DOPT[day]+' · '+BANDS[band].k;
 cs.forEach(c=>{const v=cur(c);const tot=c.time.reduce((a,x)=>a+x,0);
  const tip='<b>'+c.label+'</b> ('+size+'m 칸)<br><b>'+what+': 시간당 '+fmt(v)+'명'+(isEst()?' (추정)':'')+'</b><br>하루 '+fmt(tot)+'명<br>'+BANDS.slice(1).map((b,i)=>b.k+' '+fmt(c.time[i])+'명 (시간당 '+fmt(c.time[i]/b.h)+')').join('<br>')+'<br>요일별 하루: '+DAYS.map((d,i)=>d+' '+fmt(c.day[i])).join(' · ');
  L.polygon(c.poly,{color:'#fff',weight:.8,opacity:.7,fillColor:color(v),fillOpacity:showMap?.6:.95}).bindTooltip(tip,{sticky:true}).addTo(cellLayer)});
 roadLayer.eachLayer(l=>l.bringToFront&&l.bringToFront());
 document.getElementById('lgT').innerHTML='칸 색: '+what+' 시간당 인원'+(isEst()?'<span class="est">추정</span>':'');
 document.getElementById('lgN').textContent='색 구간은 요일과 시간대를 어떻게 골라도 똑같이 씁니다. 그래서 선택을 바꾸면 같은 칸이 진해지거나 옅어지는 정도로 붐비는 변화를 비교할 수 있습니다.'+(isEst()?' 지금 값은 그 요일 하루 인원에 시간대 비율을 곱한 추정입니다.':'');
 document.getElementById('lg').innerHTML=STEPS.map((s,i)=>'<div><i style="background:'+s+'"></i>'+(i===0?(TH[0]+'명 미만'):i===STEPS.length-1?(TH[i-1]+'명 이상'):(TH[i-1]+' ~ '+(TH[i]-1)+'명'))+'</div>').reverse().join('');
 const top=[...cs].sort((a,b)=>cur(b)-cur(a)).slice(0,5);
 document.getElementById('top').innerHTML=top.map(c=>'<li>'+c.label+' · 시간당 '+fmt(cur(c))+'명'+(isEst()?' (추정)':'')+'</li>').join('');
 document.querySelectorAll('#gD button').forEach((x,i)=>x.classList.toggle('on',i===day));
 document.querySelectorAll('#gT button').forEach((x,i)=>x.classList.toggle('on',i===band));
 document.querySelectorAll('#gS button').forEach(x=>x.classList.toggle('on',+x.dataset.s===size));}
DOPT.forEach((k,i)=>{const x=document.createElement('button');x.textContent=k;x.onclick=()=>{day=i;draw()};gD.appendChild(x)});
BANDS.forEach((b,i)=>{const x=document.createElement('button');x.textContent=b.k;x.onclick=()=>{band=i;draw()};gT.appendChild(x)});
[50,100].forEach(s=>{const x=document.createElement('button');x.textContent=s+'m';x.dataset.s=s;x.onclick=()=>{size=s;draw()};gS.appendChild(x)});
function setMap(on){showMap=on;document.getElementById('map').classList.toggle('nomap',!on);mapBtn.textContent=on?'바탕 지도 끄기':'바탕 지도 켜기';mapBtn.classList.toggle('on',!on);draw()}
mapBtn.onclick=()=>setMap(!showMap);
{const h=new URLSearchParams(location.hash.slice(1));if(h.get('b'))band=+h.get('b');if(h.get('d'))day=+h.get('d');if(h.get('s'))size=+h.get('s');if(h.get('map')==='0')showMap=false;}
setMap(showMap);
</script></body></html>"""

html = (HTML.replace("__C50__", json.dumps(c50, ensure_ascii=False))
        .replace("__C100__", json.dumps(c100, ensure_ascii=False))
        .replace("__ROADS__", json.dumps(roads, ensure_ascii=False))
        .replace("__BASEMAP__", json.dumps(basemap, ensure_ascii=False))
        .replace("__LEAFLET_CSS__", (S / "leaflet" / "leaflet.css").read_text(encoding="utf-8"))
        .replace("__LEAFLET_JS__", (S / "leaflet" / "leaflet.js").read_text(encoding="utf-8")))
pathlib.Path(out).write_text(html, encoding="utf-8")
print("ok", len(c50), len(c100), "roads", len(roads))
