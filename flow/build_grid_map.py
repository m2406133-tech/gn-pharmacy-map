import json, sys, pathlib
S = pathlib.Path(__file__).parent / "자료"

cells50 = json.load(open(S / "cells50.json", encoding="utf-8"))
cells100 = json.load(open(S / "cells100.json", encoding="utf-8"))
roads = json.load(open(S / "roads.json", encoding="utf-8"))
roads = [r for r in roads if r["h"] not in ("footway", "steps", "path", "cycleway")]
out = sys.argv[1]

HTML = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>드림빌딩 주변 골목별 유동인구 (2026년 9월)</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.6 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#191919;background:#f6f6f4;word-break:keep-all}
header{padding:14px 18px 4px}h1{font-size:20px;margin:0}.sub{color:#666;font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:8px 18px}
.grp{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.grp b{font-size:13px;color:#666;font-weight:600;margin-right:2px}
.grp button{border:1px solid #ddd;background:#fff;border-radius:999px;padding:4px 11px;font:inherit;font-size:13px;cursor:pointer;color:#191919}
.grp button.on{background:#191919;color:#fff;border-color:#191919}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px;padding:4px 18px 24px}
#map{height:640px;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;background:#333}
#map .leaflet-tile-pane{filter:grayscale(1) brightness(.75)}
.card{background:#fff;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;padding:14px 16px;margin-bottom:14px;font-size:13px}
.card h2{font-size:15px;margin:0 0 6px}
.lg{display:flex;flex-direction:column;gap:4px}.lg div{display:flex;align-items:center;gap:8px;font-variant-numeric:tabular-nums}
.lg i{width:22px;height:14px;border-radius:3px;display:inline-block}
.road-lbl{background:none;border:none;box-shadow:none;color:#fff;font-weight:700;font-size:12px;text-shadow:0 0 3px #000,0 0 3px #000}
.road-lbl:before{display:none}
.note{color:#666;line-height:1.7}
ol{padding-left:18px;margin:4px 0}li{margin:2px 0}
@media(max-width:900px){.wrap{grid-template-columns:minmax(0,1fr)}#map{height:460px}}
</style></head><body>
<header><h1>드림빌딩(안골로 338) 주변 골목별 유동인구</h1>
<div class="sub">소상공인365 상세분석을 칸마다 따로 돌려 받은 값 · 2026년 9월 · 유동인구 SKT 추정 · 칸 크기 50m 또는 100m</div></header>
<div class="bar">
 <div class="grp" id="gT"><b>시간대</b></div>
 <div class="grp" id="gS"><b>칸 크기</b></div>
</div>
<div class="wrap"><div id="map"></div>
<div>
 <div class="card"><h2 id="lgT">칸 색: 시간당 인원</h2><div class="lg" id="lg"></div>
  <p class="note" style="margin:8px 0 0">색 구간은 모든 시간대에 똑같이 씁니다. 그래서 시간대를 바꾸면 같은 칸이 진해지거나 옅어지는 정도로 붐비는 변화를 비교할 수 있습니다.</p></div>
 <div class="card"><h2>붐비는 칸 순위</h2><ol id="top"></ol><p class="note" style="margin:6px 0 0">칸에 마우스를 올리면 시간대별·요일별 숫자가 나옵니다.</p></div>
 <div class="card note"><b>읽을 때 주의</b><br>
 · 소상공인365는 휴대폰 신호로 인구를 추정합니다. 칸 안의 길에 있었는지, 건물(아파트·상가) 안에 있었는지 구분하지 못합니다.<br>
 · 50m 칸 4개를 더하면 같은 자리 100m 칸과 거의 같습니다(차이 2.2% 이내). 두 크기의 값은 서로 맞습니다. 다만 50m 칸은 작아서 오차가 커질 수 있습니다.<br>
 · 시간당 인원 = 그 시간대 인원 ÷ 시간대 길이(계산).<br>
 · 흰 원: 드림빌딩 반경 200m. 바탕: Esri 위성사진, 도로선: OpenStreetMap.</div>
</div></div>
<script>
const C50=__C50__, C100=__C100__, ROADS=__ROADS__;
const C=[35.101288,128.809938];
const BANDS=[{k:'하루 전체',h:24},{k:'05~09시',h:4},{k:'09~12시',h:3},{k:'12~14시',h:2},{k:'14~18시',h:4},{k:'18~23시',h:5},{k:'23~05시',h:6}];
const DAYS=['월','화','수','목','금','토','일'];
const STEPS=['#cce3fd','#9dc8f7','#6aabf1','#338ced','#2370cd','#1757ac','#0e3d7e'];
const map=L.map('map',{scrollWheelZoom:false}).setView(C,17);
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',{maxZoom:19,attribution:'Imagery © Esri · Roads © OpenStreetMap contributors'}).addTo(map);
const cellLayer=L.layerGroup().addTo(map);
const roadLayer=L.layerGroup().addTo(map);
const named={};
ROADS.forEach(r=>{const main=['primary','secondary','tertiary'].includes(r.h);
 L.polyline(r.g,{color:'#fff',weight:main?3:1.5,opacity:main?.9:.6,interactive:false}).addTo(roadLayer);
 if(r.n){(named[r.n]=named[r.n]||[]).push(...r.g)}});
Object.entries(named).forEach(([n,pts])=>{if(!/^(안골로|용원로|진해대로|용원서로|용원중로|용원북로)$/.test(n))return;
 const p=pts[Math.floor(pts.length/2)];L.tooltip({permanent:true,direction:'center',className:'road-lbl'}).setLatLng(p).setContent(n).addTo(roadLayer)});
L.circle(C,{radius:200,color:'#fff',weight:2,dashArray:'6 6',fill:false,interactive:false}).addTo(map);
L.circleMarker(C,{radius:6,color:'#fff',weight:2,fillColor:'#dc3c3d',fillOpacity:1}).addTo(map).bindTooltip('드림빌딩 (안골로 338)',{permanent:true,direction:'right',offset:[8,0]});
function val(c,b){return b===0?c.time.reduce((a,x)=>a+x,0)/24:c.time[b-1]/BANDS[b].h}
let band=0,size=50;
function thresholds(){const cs=size===50?C50:C100;const all=[];cs.forEach(c=>{for(let b=0;b<7;b++)all.push(val(c,b))});all.sort((a,b)=>a-b);
 const q=p=>all[Math.min(all.length-1,Math.floor(p*all.length))];return [q(.3),q(.5),q(.65),q(.78),q(.88),q(.95)].map(v=>Math.round(v))}
let TH=[];
function color(v){let i=0;while(i<TH.length&&v>=TH[i])i++;return STEPS[i]}
function fmt(n){return Math.round(n).toLocaleString()}
function draw(){cellLayer.clearLayers();TH=thresholds();const cs=size===50?C50:C100;
 cs.forEach(c=>{const v=val(c,band);const day=c.time.reduce((a,x)=>a+x,0);
  const tip='<b>'+(size)+'m 칸</b> · 하루 '+fmt(day)+'명<br>'+BANDS.slice(1).map((b,i)=>b.k+' '+fmt(c.time[i])+'명 (시간당 '+fmt(c.time[i]/b.h)+')').join('<br>')+'<br>요일: '+DAYS.map((d,i)=>d+' '+fmt(c.day[i])).join(' · ');
  L.polygon(c.poly,{color:'#fff',weight:.6,opacity:.5,fillColor:color(v),fillOpacity:.72}).bindTooltip(tip,{sticky:true}).addTo(cellLayer)});
 roadLayer.bringToFront&&roadLayer.eachLayer(l=>l.bringToFront&&l.bringToFront());
 document.getElementById('lgT').textContent='칸 색: '+BANDS[band].k+' 시간당 인원';
 document.getElementById('lg').innerHTML=STEPS.map((s,i)=>'<div><i style="background:'+s+'"></i>'+(i===0?(TH[0]+'명 미만'):i===STEPS.length-1?(TH[i-1]+'명 이상'):(TH[i-1]+' ~ '+(TH[i]-1)+'명'))+'</div>').reverse().join('');
 const top=[...cs].sort((a,b)=>val(b,band)-val(a,band)).slice(0,5);
 document.getElementById('top').innerHTML=top.map(c=>'<li>'+c.label+' · 시간당 '+fmt(val(c,band))+'명</li>').join('');
 document.querySelectorAll('#gT button').forEach((x,i)=>x.classList.toggle('on',i===band));
 document.querySelectorAll('#gS button').forEach(x=>x.classList.toggle('on',+x.dataset.s===size));}
BANDS.forEach((b,i)=>{const x=document.createElement('button');x.textContent=b.k;x.onclick=()=>{band=i;draw()};gT.appendChild(x)});
[50,100].forEach(s=>{const x=document.createElement('button');x.textContent=s+'m';x.dataset.s=s;x.onclick=()=>{size=s;draw()};gS.appendChild(x)});
{const h=new URLSearchParams(location.hash.slice(1));if(h.get('b'))band=+h.get('b');if(h.get('s'))size=+h.get('s');}
draw();
</script></body></html>"""

def label(c):
    ns = "북" if c["dy"] > 0 else "남"
    ew = "동" if c["dx"] > 0 else "서"
    return f"드림빌딩 {ns}{abs(c['dy'])}m·{ew}{abs(c['dx'])}m"

for cs in (cells50, cells100):
    for c in cs:
        c["label"] = label(c)

html = (HTML.replace("__C50__", json.dumps(cells50, ensure_ascii=False))
        .replace("__C100__", json.dumps(cells100, ensure_ascii=False))
        .replace("__ROADS__", json.dumps(roads, ensure_ascii=False)))
open(out, "w", encoding="utf-8").write(html)
print("cells50", len(cells50), "cells100", len(cells100), "roads", len(roads))
