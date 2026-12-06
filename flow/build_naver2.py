"""Naver-map grid of 소상공인365 floating population, with time-band and weekday views.
usage: python build_naver2.py <project index.html> <angol|yongwon> <out.html>
"""
import json, re, sys, pathlib

S = pathlib.Path(__file__).parent / "자료"
key = re.search(r"NCP_KEY_ID = '([^']+)'", pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")).group(1)
site, out = sys.argv[2], sys.argv[3]
load = lambda n: json.loads((S / n).read_text(encoding="utf-8"))

cells50 = load("cells50.json")
def dream_label(c):
    return f"드림빌딩 {'북' if c['dy']>0 else '남'}{abs(c['dy'])}m·{'동' if c['dx']>0 else '서'}{abs(c['dx'])}m"
fit = site != "angol"
if site == "angol":
    c50, c100 = cells50, load("cells100.json")
    agg100 = False
    label = dream_label
    title = "드림빌딩(안골로 338) 주변 골목별 유동인구"
    circle = True
else:
    plan = load("ywplan.json")
    have = {(c["dx"], c["dy"]): c for c in cells50 + load("yw_new.json")}
    c50 = [have[tuple(p)] for p in plan["plan"]]
    road = plan["roadTM"]
    def ry(x):
        for (x0, y0), (x1, y1) in zip(road, road[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return road[0][1] if x < road[0][0] else road[-1][1]
    def label(c):
        east = round((c["dx"] - road[0][0]) / 10) * 10
        side = c["dy"] - ry(c["dx"])
        s = f"용원로 {'북' if side > 0 else '남'}쪽 {abs(round(side / 5) * 5)}m"
        return f"안골로 교차로에서 동쪽 {east}m · {s}"
    if site == "both":  # 드림빌딩 200m 칸 + 용원로 칸 합집합 (겹치는 칸은 같은 값)
        yw = {(c["dx"], c["dy"]) for c in c50}
        c50 = list({(c["dx"], c["dy"]): c for c in cells50 + c50}.values())
        yw_label = label
        def label(c):
            return dream_label(c) + (" / " + yw_label(c) if (c["dx"], c["dy"]) in yw else "")
    # 100m cells = sum of four 50m cells (계산)
    c100 = []
    by = {(c["dx"], c["dy"]): c for c in c50}
    for (dx, dy), c in by.items():
        if (dx - 25) % 100 or (dy - 25) % 100:
            continue  # c must be the SW child of a 100m block
        kids = [by.get(k) for k in [(dx, dy), (dx + 50, dy), (dx + 50, dy + 50), (dx, dy + 50)]]
        if not all(kids):
            continue
        sw, se, ne, nw = kids
        c100.append({"dx": dx + 25, "dy": dy + 25,
                     "time": [sum(k["time"][i] for k in kids) for i in range(6)],
                     "day": [sum(k["day"][i] for k in kids) for i in range(7)],
                     "poly": [sw["poly"][0], se["poly"][1], ne["poly"][2], nw["poly"][3]]})
    agg100 = True
    if site == "both":
        title = "드림빌딩 주변 + 용원로 골목별 유동인구"
        circle = True
    else:
        title = "용원로 골목별 유동인구 (안골로 교차로 ~ 동쪽 끝)"
        circle = False

for c in c50 + c100:
    c["label"] = label(c)

HTML = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ (2026년 9월)</title>
<script>window.navermap_authFailure=function(){document.getElementById("authErr").hidden=false}</script>
<script src="https://oapi.map.naver.com/openapi/v3/maps.js?ncpKeyId=__KEY__"></script>
<style>
*{box-sizing:border-box}
body{margin:0;font:15px/1.6 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#191919;background:#f6f6f4;word-break:keep-all}
header{padding:14px 18px 4px}h1{font-size:20px;margin:0}.sub{color:#666;font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;padding:8px 18px}
.grp{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.grp b{font-size:13px;color:#666;font-weight:600;margin-right:2px}
.grp button{border:1px solid #ddd;background:#fff;border-radius:999px;padding:4px 11px;font:inherit;font-size:13px;cursor:pointer;color:#191919}
.grp button.on{background:#191919;color:#fff;border-color:#191919}
.wrap{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:14px;padding:4px 18px 24px}
#map{height:640px;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;overflow:hidden}
#map.nomap{background:#fff!important}#map.nomap img[src*="map.naver.net/styles"]{visibility:hidden}
.est{display:inline-block;margin-left:6px;font-size:12px;font-weight:600;color:#8a5a00;background:#fff4cc;border-radius:4px;padding:0 5px}
#authErr{background:#fff4cc;border:1px solid #f0dc8c;border-radius:8px;padding:10px 14px;margin:0 18px 8px;font-size:13px}
.tip{position:fixed;pointer-events:none;background:#191919;color:#fff;font-size:12px;padding:6px 9px;border-radius:6px;display:none;z-index:9999;line-height:1.5}
.pin{background:#fff;border:1px solid #ccc;border-radius:6px;padding:2px 7px;font-size:12px;white-space:nowrap;box-shadow:0 1px 3px rgba(0,0,0,.2);transform:translate(10px,-50%)}
.dot{width:12px;height:12px;border-radius:50%;background:#dc3c3d;border:2px solid #fff;box-shadow:0 0 0 1px #999;transform:translate(-50%,-50%)}
.card{background:#fff;border-radius:12px;box-shadow:0 0 0 1px #e6e6e6;padding:14px 16px;margin-bottom:14px;font-size:13px}
.card h2{font-size:15px;margin:0 0 6px}
.lg{display:flex;flex-direction:column;gap:4px}.lg div{display:flex;align-items:center;gap:8px;font-variant-numeric:tabular-nums}
.lg i{width:22px;height:14px;border-radius:3px;display:inline-block}
.note{color:#666;line-height:1.7}
ol{padding-left:18px;margin:4px 0}li{margin:2px 0}
@media(max-width:900px){.wrap{grid-template-columns:minmax(0,1fr)}#map{height:460px}}
</style></head><body>
<header><h1>__TITLE__</h1>
<div class="sub">소상공인365 상세분석을 칸마다 따로 돌려 받은 값 · 2026년 9월 · 유동인구 SKT 추정 · 칸 크기 50m 또는 100m</div></header>
<div id="authErr" hidden><b>네이버 지도 인증에 실패했습니다.</b> 이 파일은 네이버 클라우드에 등록된 주소에서만 지도가 나옵니다. 파일을 더블클릭해서 열면(file://) 지도가 나오지 않습니다.</div>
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
 · __NOTE100__<br>
 · 칸 색은 모두 시간당 인원입니다. 시간당 인원 = 그 시간대 인원 ÷ 시간대 길이(계산).<br>
 · 소상공인365는 요일별 인원과 시간대별 인원을 따로만 줍니다. 그래서 요일과 시간대를 함께 고르면 <b>그 요일 하루 인원 × 그 칸의 시간대 비율</b>로 추정합니다. 요일마다 시간대 흐름이 같다고 가정한 값이라서, 예를 들어 주말 아침이 평일보다 한산한 차이는 반영하지 못합니다.<br>
 · __NOTEMAP__ 바탕: 네이버 지도.</div>
</div></div>
<div class="tip" id="tip"></div>
<script>
const C50=__C50__, C100=__C100__;
const DREAM=[35.101288,128.809938], CIRCLE=__CIRCLE__;
const BANDS=[{k:'하루 전체',h:24},{k:'05~09시',h:4},{k:'09~12시',h:3},{k:'12~14시',h:2},{k:'14~18시',h:4},{k:'18~23시',h:5},{k:'23~05시',h:6}];
const DAYS=['월','화','수','목','금','토','일'];
const STEPS=['#cce3fd','#9dc8f7','#6aabf1','#338ced','#2370cd','#1757ac','#0e3d7e'];
const N=naver.maps, LL=(p)=>new N.LatLng(p[0],p[1]);
const map=new N.Map('map',{center:LL(DREAM),zoom:17,scrollWheel:false,zoomControl:true,zoomControlOptions:{position:N.Position.TOP_LEFT}});
if(__FIT__){const b=new N.LatLngBounds();C50.forEach(c=>c.poly.forEach(p=>b.extend(LL(p))));map.fitBounds(b,{top:10,right:10,bottom:10,left:10});}
if(CIRCLE)new N.Circle({map,center:LL(DREAM),radius:200,strokeColor:'#191919',strokeWeight:2,strokeStyle:'shortdash',fillOpacity:0,clickable:false});
new N.Marker({map,position:LL(DREAM),icon:{content:'<div style="position:relative"><div class="dot"></div><div class="pin" style="position:absolute;left:0;top:0">드림빌딩 (안골로 338)</div></div>',anchor:new N.Point(0,0)},zIndex:1000});
const tipEl=document.getElementById('tip');
let cellShapes=[];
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
function draw(){cellShapes.forEach(s=>s.setMap(null));cellShapes=[];TH=thresholds();const cs=size===50?C50:C100;
 const what=DOPT[day]+' · '+BANDS[band].k;
 cs.forEach(c=>{const v=cur(c);const tot=c.time.reduce((a,x)=>a+x,0);
  const tip='<b>'+c.label+'</b> ('+size+'m 칸)<br><b>'+what+': 시간당 '+fmt(v)+'명'+(isEst()?' (추정)':'')+'</b><br>하루 '+fmt(tot)+'명<br>'+BANDS.slice(1).map((b,i)=>b.k+' '+fmt(c.time[i])+'명 (시간당 '+fmt(c.time[i]/b.h)+')').join('<br>')+'<br>요일별 하루: '+DAYS.map((d,i)=>d+' '+fmt(c.day[i])).join(' · ');
  const pg=new N.Polygon({map,paths:[c.poly.map(LL)],strokeColor:'#fff',strokeWeight:.8,strokeOpacity:.7,fillColor:color(v),fillOpacity:showMap?.6:.95,clickable:true});
  N.Event.addListener(pg,'mousemove',e=>{const d=e.domEvent;tipEl.innerHTML=tip;tipEl.style.display='block';tipEl.style.left=Math.min(d.clientX+12,innerWidth-330)+'px';tipEl.style.top=(d.clientY+12)+'px'});
  N.Event.addListener(pg,'mouseout',()=>{tipEl.style.display='none'});
  cellShapes.push(pg)});
 document.getElementById('lgT').innerHTML='칸 색: '+what+' 시간당 인원'+(isEst()?'<span class="est">추정</span>':'');
 document.getElementById('lgN').textContent='색 구간은 요일과 시간대를 어떻게 골라도 똑같이 씁니다. 그래서 선택을 바꾸면 같은 칸이 진해지거나 옅어지는 정도로 붐비는 변화를 비교할 수 있습니다.'+(isEst()?' 지금 값은 그 요일 하루 인원에 시간대 비율을 곱한 추정입니다.':'');
 document.getElementById('lg').innerHTML=STEPS.map((s,i)=>'<div><i style="background:'+s+'"></i>'+(i===0?(TH[0]+'명 미만'):i===STEPS.length-1?(TH[i-1]+'명 이상'):(TH[i-1]+' ~ '+(TH[i]-1)+'명'))+'</div>').reverse().join('');
 const top=[...cs].sort((a,b)=>cur(b)-cur(a)).slice(0,5);
 document.getElementById('top').innerHTML=top.map(c=>'<li>'+c.label+' · 시간당 '+fmt(cur(c))+'명'+(isEst()?' (추정)':'')+'</li>').join('');
 buttons();}
function buttons(){
 document.querySelectorAll('#gD button').forEach((x,i)=>x.classList.toggle('on',i===day));
 document.querySelectorAll('#gT button').forEach((x,i)=>x.classList.toggle('on',i===band));
 document.querySelectorAll('#gS button').forEach(x=>x.classList.toggle('on',+x.dataset.s===size));}
DOPT.forEach((k,i)=>{const x=document.createElement('button');x.textContent=k;x.onclick=()=>{day=i;draw()};gD.appendChild(x)});
BANDS.forEach((b,i)=>{const x=document.createElement('button');x.textContent=b.k;x.onclick=()=>{band=i;draw()};gT.appendChild(x)});
[50,100].forEach(s=>{const x=document.createElement('button');x.textContent=s+'m';x.dataset.s=s;x.onclick=()=>{size=s;draw()};gS.appendChild(x)});
function setMap(on){showMap=on;document.getElementById('map').classList.toggle('nomap',!on);mapBtn.textContent=on?'바탕 지도 끄기':'바탕 지도 켜기';mapBtn.classList.toggle('on',!on);if(cellShapes.length)draw()}
mapBtn.onclick=()=>setMap(!showMap);
{const h=new URLSearchParams(location.hash.slice(1));if(h.get('b'))band=+h.get('b');if(h.get('d'))day=+h.get('d');if(h.get('s'))size=+h.get('s');if(h.get('map')==='0')setMap(false);}
draw();
</script></body></html>"""

note100 = ("100m 칸은 50m 칸 4개를 더한 값입니다(계산). 드림빌딩 주변에서 두 방식을 비교했을 때 차이가 2.2% 이내였습니다."
           if agg100 else
           "50m 칸 4개를 더하면 같은 자리 100m 칸과 거의 같습니다(차이 2.2% 이내). 두 크기의 값은 서로 맞습니다. 다만 50m 칸은 작아서 오차가 커질 수 있습니다.")
notemap = {"angol": "점선 원: 드림빌딩 반경 200m.",
           "both": "드림빌딩 반경 200m 칸과 용원로 칸(용원로 양쪽 약 100m 폭)을 합쳤습니다. 두 지도에 함께 있던 칸은 같은 값이라 한 번만 그렸습니다. 점선 원: 드림빌딩 반경 200m."
           }.get(site, "칸은 용원로를 가운데 두고 양쪽 약 100m 폭으로 잡았습니다. 빨간 점: 드림빌딩.")
HTML = (HTML.replace("__TITLE__", title).replace("__KEY__", key).replace("__FIT__", "true" if fit else "false")
        .replace("__NOTE100__", note100).replace("__NOTEMAP__", notemap)
        .replace("__CIRCLE__", "true" if circle else "false")
        .replace("__C50__", json.dumps(c50, ensure_ascii=False))
        .replace("__C100__", json.dumps(c100, ensure_ascii=False)))
pathlib.Path(out).parent.mkdir(parents=True, exist_ok=True)
pathlib.Path(out).write_text(HTML, encoding="utf-8")
print("ok", site, len(c50), len(c100))
