"""심평원 '전국 병의원 및 약국 현황' 엑셀에서 중소병원과 로컬 의원·약국을 뽑아 local.json을 만든다.

    python tools/build_local.py "<엑셀 폴더>" 2026-06-30 ["<인허가 JSON>"] ["<영업시간 JSON>"]

- 중소병원: 7개 시의 병원·종합병원 중 index.html의 병원권 28곳(의과전문의 15명 이상)에 들지 않은 곳.
  요양·정신·한방·치과병원은 넣지 않는다.
- 로컬 의원: 7개 시의 의과 의원(종별 '의원'). index.html의 병원권 28곳에 든 의원은 뺀다.
- 로컬 약국: 7개 시의 약국 중 병원권 186곳(이름과 좌표 50m로 대조)을 뺀 나머지.
  병원 500m 안인데 186곳에 없는 약국은 병원권 기준일 전에 문을 닫은 것으로 보고 뺀다.
- id는 암호화요양기호의 해시 앞 8자리다. 다시 빌드해도 같은 기관은 같은 id라서 메모가 그대로 붙는다.
- 인허가 JSON(tools/fetch_license.py로 받는다: 약국·의원·병원)을 주면 tools/licdata.py 규칙으로 기록을 찾아
  · 약국영업면적(㎡)을 로컬 약국 ar, 병원권 약국 hp({ 약국 id: 면적 })에 넣는다. 창고형약국 판정에 쓴다.
  · 폐업·휴업을 로컬 행의 st, 병원권 약국의 hst({ 약국 id: 상태 })에 넣는다. 상태는 '휴업' 또는 폐업일 'YYYY-MM-DD'.
    폐업·휴업한 곳은 p100·c100에서 뺀다. 인허가 자료의 갱신일은 lb에 넣는다.
  · 심평원 기준일 뒤에 연 7개 시 약국·의원(종별 '의원')과, 그 전에 열었어도 심평원에 없는 창고형약국을
    로컬 약국·의원에 더한다(lic: 1, id는 관리번호의 해시). 좌표(EPSG:5174)는 대조된 쌍으로 경위도로 바꾼다.
- 영업시간 JSON(tools/fetch_hours.py로 받는다)을 주면 이름과 도로명주소, 없으면 이름과 좌표 100m로 맞춰 붙인다.
  로컬 약국은 hr, 병원권 약국은 hh({ 약국 id: hr })에 넣는다. hr은 월~일, 공휴일 8칸을 쉼표로 이은 '0900-1730,…'이고 쉬는 날은 빈칸이다.
- 진료과목(5.의료기관별상세정보서비스_03_진료과목정보)은 의원·중소병원의 dp에 과목코드를 ','로 이어 넣는다(00 일반의 제외).
- 치과의원·치과병원은 지도에 그리지 않고 좌표만 dn([[경도, 위도], …])에 넣는다. 매물 찾기의 처방 과목 '치과'에 쓴다.
표준 라이브러리만 쓴다.
"""
import hashlib, json, math, re, sys, zipfile
import dataio
import licdata
from datetime import date, timedelta
from pathlib import Path
import xml.etree.ElementTree as ET

NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REGIONS = ['창원', '진주', '김해', '양산', '거제', '사천', '통영']
ROOT = Path(__file__).resolve().parent.parent


def rows(path):
    """첫 시트를 {머리글: 값} 행으로 읽는다."""
    z = zipfile.ZipFile(path)
    ss = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for _, el in ET.iterparse(z.open('xl/sharedStrings.xml')):
            if el.tag == NS + 'si':
                ss.append(''.join(t.text or '' for t in el.iter(NS + 't')))
                el.clear()
    sheet = sorted(n for n in z.namelist() if n.startswith('xl/worksheets/sheet'))[0]
    head = None
    for _, el in ET.iterparse(z.open(sheet)):
        if el.tag != NS + 'row':
            continue
        row = {}
        for c in el.findall(NS + 'c'):
            col = re.match(r'[A-Z]+', c.get('r')).group()
            v = c.find(NS + 'v')
            if c.get('t') == 's' and v is not None:
                row[col] = ss[int(v.text)]
            elif c.get('t') == 'inlineStr':
                row[col] = ''.join(x.text or '' for x in c.iter(NS + 't'))
            else:
                row[col] = v.text if v is not None else None
        el.clear()
        if head is None:
            head = row
        else:
            yield {name: row.get(col) for col, name in head.items()}


def find(folder, pattern):
    hits = sorted(Path(folder).glob(pattern))
    if not hits:
        sys.exit(f'{folder}에서 {pattern} 파일을 찾지 못했습니다')
    return hits[0]


def region(sgg):
    return next((r for r in REGIONS if (sgg or '').startswith(r)), None)


def opened(v):
    """개설일자는 엑셀 일련번호(30808) 또는 20200210 형식이다."""
    if not v:
        return ''
    v = v.split('.')[0]
    if len(v) == 8:
        return f'{v[:4]}-{v[4:6]}-{v[6:]}'
    return (date(1899, 12, 30) + timedelta(days=int(v))).isoformat()


def gap(a, b):
    k = math.pi / 180
    x = (b['x'] - a['x']) * k * math.cos((a['y'] + b['y']) / 2 * k)
    y = (b['y'] - a['y']) * k
    return 6371000 * math.hypot(x, y)


squash = lambda s: re.sub(r'\s', '', s or '')
addr_key = lambda a: squash(re.split(r'[,(]', a)[0])   # '경상남도 창원시 성산구 중앙대로 123'까지


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def hours(path):
    """fetch_hours.py가 받은 국립중앙의료원 약국 정보에서 요일별 영업시간을 읽는다. 시간이 하나도 없는 곳은 뺀다."""
    out = []
    for r in json.loads(Path(path).read_text(encoding='utf-8')):
        days = [f"{r[f'dutyTime{i}s']}-{r[f'dutyTime{i}c']}" if r.get(f'dutyTime{i}s') and r.get(f'dutyTime{i}c') else ''
                for i in range(1, 9)]
        if any(days) and r.get('wgs84Lon'):
            out.append({'n': r.get('dutyName', ''), 'a': r.get('dutyAddr', ''),
                        'x': float(r['wgs84Lon']), 'y': float(r['wgs84Lat']), 'hr': ','.join(days)})
    return out


def det3(m):
    return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))


def to_lonlat(pairs, X, Y, k=12):
    """EPSG:5174 좌표를 경위도로 바꾼다. 두 자료에 모두 있는 약국 중 가장 가까운 k곳으로 국소 선형식
    (값 = c0 + c1·dX + c2·dY)을 최소제곱으로 맞추고, 그 자리의 값 c0을 쓴다. 측지 변환식과 원점 보정을 직접 쓰지 않아도 된다."""
    near = sorted(pairs, key=lambda q: (q[0] - X) ** 2 + (q[1] - Y) ** 2)[:k]
    rows_ = [(1, q[0] - X, q[1] - Y) for q in near]
    m = [[sum(a[i] * a[j] for a in rows_) for j in range(3)] for i in range(3)]
    d = det3(m)
    out = []
    for col in (2, 3):
        v = [sum(a[i] * q[col] for a, q in zip(rows_, near)) for i in range(3)]
        out.append(det3([[v[i]] + m[i][1:] for i in range(3)]) / d)   # 크라메르 공식으로 c0만 구한다
    return out


def place_of(addr):
    """'경상남도 창원시 성산구 중앙대로 123, ... (중앙동)'에서 심평원 형식의 시군구('창원성산구')와 읍면동을 뽑는다."""
    t = addr.split()
    sgg = '창원' + t[2] if t[1] == '창원시' and t[2].endswith('구') else t[1]
    paren = re.search(r'\(([^,)]+)', addr)
    emd = paren.group(1) if paren else (t[2] if re.search(r'[읍면동]$', t[2]) else '')
    return sgg, emd


def base(r):
    return {
        'id': hashlib.sha1(r['암호화요양기호'].encode()).hexdigest()[:8],
        'n': r['요양기관명'], 'sgg': r['시군구코드명'], 'emd': r['읍면동'] or '', 'r': region(r['시군구코드명']),
        'a': r['주소'] or '', 't': r['전화번호'] or '', 'o': opened(r['개설일자']),
        'x': round(float(r['좌표(X)']), 6), 'y': round(float(r['좌표(Y)']), 6),
    }


def main(folder, basis, license_file=None, hours_file=None):
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    data = json.loads(re.search(r'const DATA = (\{.*?\});\n', html).group(1))
    hosp, hph = data['hosp'], data['ph']
    same = lambda a, b: a['n'] == b['n'] and gap(a, b) < 50

    every = [r for r in rows(find(folder, '1.병원정보서비스*.xlsx'))
             if r['시도코드명'] == '경남' and region(r['시군구코드명']) and r['좌표(X)']]
    inst = [r for r in every if r['종별코드명'] in ('의원', '병원', '종합병원')]
    # 치과는 지도에 그리지 않고 매물 찾기의 처방 과목(치과)에만 쓰므로 좌표만 둔다
    dent = [[round(float(r['좌표(X)']), 6), round(float(r['좌표(Y)']), 6)] for r in every if r['종별코드명'] in ('치과의원', '치과병원')]
    clinics, mids, in28 = [], [], 0
    for r in inst:
        c = base(r)
        # 병원권은 다른 분기 자료로 만들어서 병원 이름이 조금 다를 수 있으므로, 병원끼리는 30m 안이면 같은 기관으로 본다
        hospital = r['종별코드명'] != '의원'
        if any(same(c, h) or (hospital and gap(c, h) < 30) for h in hosp):
            in28 += 1
            continue
        c.update(d=int(float(r['총의사수'] or 0)), sp=int(float(r['의과전문의 인원수'] or 0)))
        if r['종별코드명'] == '의원':
            clinics.append(c)
        else:
            mids.append(dict(c, typ=r['종별코드명']))

    # 진료과목: 일반의만 있는 의원도 과목을 신고하므로 전문의 수가 아니라 신고 과목 목록을 쓴다. 00(일반의)은 뺀다
    keyed = {hashlib.sha1(r['암호화요양기호'].encode()).hexdigest()[:8] for r in inst}
    depts = {}
    for r in rows(find(folder, '5.*진료과목정보*.xlsx')):
        k = hashlib.sha1(r['암호화요양기호'].encode()).hexdigest()[:8]
        if k in keyed and r['진료과목코드'] and r['진료과목코드'] != '00':
            depts.setdefault(k, set()).add(r['진료과목코드'])

    pharm = [r for r in rows(find(folder, '2.약국정보서비스*.xlsx'))
             if r['시도코드명'] == '경남' and region(r['시군구코드명']) and r['좌표(X)']]
    keys = {r['암호화요양기호'] for r in pharm}
    staff = {}
    for r in rows(find(folder, '12.*기타인력정보*.xlsx')):
        if r['암호화요양기호'] in keys and r['기타인력코드명'] in ('약사', '한약사'):
            staff.setdefault(r['암호화요양기호'], {})[r['기타인력코드명']] = int(float(r['기타인력수'] or 0))
    local, matched, closed = [], 0, 0
    for r in pharm:
        p = base(r)
        if any(same(p, q) for q in hph):
            matched += 1
            continue
        if any(gap(p, h) <= 500 for h in hosp):
            closed += 1
            continue
        s = staff.get(r['암호화요양기호'], {})
        p.update(ps=s.get('약사', 0), hs=s.get('한약사', 0))
        local.append(p)

    hp, hst, lb, added, new_c = {}, {}, None, [], []
    if license_file:
        lic = json.loads(Path(license_file).read_text(encoding='utf-8'))
        lb = licdata.updated(lic)
        idx = {k: licdata.Index(v) for k, v in lic.items()}
        used, pairs, seen = set(), [], set()

        def check(x, kind):
            """x의 인허가 기록을 찾아 상태를 돌려주고, 영업 중이면 좌표 대조 쌍을 모은다."""
            recs = licdata.records_of(x, idx[kind])
            used.update(r['MNG_NO'] for r in recs)
            st, r = licdata.status(recs, x.get('o') or ''), licdata.best(recs)
            if st is None and r and num(r.get('CRD_INFO_X')) is not None and (num(r['CRD_INFO_X']), num(r['CRD_INFO_Y'])) not in seen:
                seen.add((num(r['CRD_INFO_X']), num(r['CRD_INFO_Y'])))   # 같은 건물 의원들의 같은 좌표가 12곳을 채우면 맞춤식이 풀리지 않는다
                pairs.append((num(r['CRD_INFO_X']), num(r['CRD_INFO_Y']), x['x'], x['y']))
            return st, r

        for group in (hph, local):
            for p in group:
                st, r = check(p, 'pharmacies')
                ar = num(r.get('PMCY_SALS_AREA')) if r else None
                if group is local:
                    if ar:
                        p['ar'] = round(ar, 1)
                    if st:
                        p['st'] = st
                else:
                    if ar:
                        hp[p['id']] = round(ar, 1)
                    if st:
                        hst[p['id']] = st
        for group, kind in ((clinics, 'clinics'), (mids, 'hospitals')):
            for c in group:
                st, _ = check(c, kind)
                if st:
                    c['st'] = st
        shut = lambda xs: sum('st' in x for x in xs)
        print(f"약국영업면적: 로컬 약국 {sum('ar' in p for p in local)}/{len(local)}곳, 병원권 약국 {len(hp)}/{len(hph)}곳 대조")
        print(f'폐업·휴업: 로컬 약국 {shut(local)}곳, 병원권 약국 {len(hst)}곳, 의원 {shut(clinics)}곳, 중소병원 {shut(mids)}곳 '
              f'(인허가 자료 {lb} 기준)')

        # 좌표 변환은 각 쌍을 빼고 나머지로 맞춰 본 오차로 검증하고, 100m 넘게 어긋나는 쌍(잘못 대조된 곳)은 버린다
        err = [gap({'x': q[2], 'y': q[3]}, dict(zip('xy', to_lonlat(pairs[:i] + pairs[i + 1:], q[0], q[1]))))
               for i, q in enumerate(pairs)]
        pairs = [q for q, e in zip(pairs, err) if e < 100]
        ok = sorted(e for e in err if e < 100)
        print(f'인허가 좌표 변환 검증: {len(ok)}쌍, 오차 중앙값 {ok[len(ok) // 2]:.1f}m, 95% {ok[int(len(ok) * .95)]:.1f}m')

        def row(r, others):
            """인허가 기록 r을 지도 행으로 만든다. 7개 시 밖이거나 이미 있는 곳이면 None."""
            a = r.get('ROAD_NM_ADDR') or ''
            if not a.startswith('경상남도') or r['MNG_NO'] in used:
                return None
            sgg, emd = place_of(a)
            if not region(sgg):
                return None
            lon, lat = to_lonlat(pairs, num(r['CRD_INFO_X']), num(r['CRD_INFO_Y']))
            x = {'id': hashlib.sha1(('lic:' + r['MNG_NO']).encode()).hexdigest()[:8], 'n': r['BPLC_NM'], 'sgg': sgg, 'emd': emd,
                 'r': region(sgg), 'a': a, 't': r.get('TELNO') or '', 'o': r['LCPMT_YMD'], 'x': round(lon, 6), 'y': round(lat, 6)}
            # 주소 표기가 달라 대조되지 않았을 뿐 이미 있는 곳은 뺀다. 상가 건물에는 같은 종류가 여럿이라 좌표만으로는 판단하지 않는다
            if any(squash(q['n']) == squash(x['n']) and gap(x, q) < 50 for q in others):
                return None
            return x

        # 약국: 기준일 뒤에 연 곳과, 그 전에 열었어도 심평원에 없는 창고형약국(기준은 index.html의 WH_SINCE·WH_AREA와 같다)
        for r in lic['pharmacies']:
            ar = num(r.get('PMCY_SALS_AREA')) or 0
            wh = r['SALS_STTS_NM'] == licdata.OPEN and (r.get('LCPMT_YMD') or '') >= '2025-01-01' and ar >= 165 and r.get('CRD_INFO_X')
            if not (licdata.is_new(r, basis) or wh):
                continue
            p = row(r, hph + local)
            if p:
                added.append(dict(p, ps=0, hs=0, ar=round(ar, 1), lic=1))
        # 의원: 종별 '의원'만. 한의원·치과의원·보건소는 지금처럼 넣지 않는다
        for r in lic['clinics']:
            if r.get('MDLCR_INST_BTP_NM') != '의원' or not licdata.is_new(r, basis):
                continue
            c = row(r, clinics)
            if c:
                new_c.append(dict(c, d=0, sp=0, lic=1))
        local += added
        clinics += new_c
        print('인허가 자료로 더한 약국: ' + (', '.join(f"{p['n']}({p['o']})" for p in added) or '없음'))
        print('인허가 자료로 더한 의원: ' + (', '.join(f"{c['n']}({c['o']})" for c in new_c) or '없음'))

    hh = {}
    if hours_file:
        hrs = hours(hours_file)
        by_key = {(squash(h['n']), addr_key(h['a'])): h for h in hrs}
        for group in (hph, local):
            for p in group:
                h = by_key.get((squash(p['n']), addr_key(p['a']))) or next(
                    (h for h in hrs if squash(h['n']) == squash(p['n']) and gap(p, h) < 100), None)
                if h is None:
                    continue
                if group is local:
                    p['hr'] = h['hr']
                else:
                    hh[p['id']] = h['hr']
        print(f"영업시간: 로컬 약국 {sum('hr' in p for p in local)}/{len(local)}곳, 병원권 약국 {len(hh)}/{len(hph)}곳 대조")

    allph = [p for p in hph if p['id'] not in hst] + [p for p in local if 'st' not in p]   # 폐업·휴업은 세지 않는다
    for c in clinics + mids:
        c['p100'] = sum(gap(c, p) <= 100 for p in allph)
    for c in clinics + mids:   # 열 순서를 지키려고 p100 다음에 붙인다
        if c['id'] in depts:
            c['dp'] = ','.join(sorted(depts[c['id']]))
    print(f"진료과목: 의원 {sum('dp' in c for c in clinics)}/{len(clinics)}곳, 중소병원 {sum('dp' in m for m in mids)}/{len(mids)}곳")
    live_c = [c for c in clinics if 'st' not in c]
    for p in local:
        p['c100'] = sum(gap(p, c) <= 100 for c in live_c)
    ids = [x['id'] for x in mids + clinics + local]
    assert len(ids) == len(set(ids)), 'id가 겹칩니다'

    data = {'basis': basis, 'm': mids, 'c': clinics, 'p': local, 'dn': dent}
    if license_file:
        data.update(hp=hp, hst=hst, lb=lb)
    if hours_file:
        data['hh'] = hh

    dataio.write_local(data)   # columns + 값 배열로 local.json을 쓰고 version.json을 갱신한다
    print(f'중소병원 {len(mids)}곳, 의원 {len(clinics)}곳, 로컬 약국 {len(local)}곳 (병원권 28곳과 대조된 기관 {in28}곳, '
          f'병원권 약국과 대조 {matched}곳, 병원 500m 안 미등재 {closed}곳 제외)')
    big = [f"{x['n']}({x['sp']}명)" for x in mids if x['sp'] >= 15]
    if big:
        print('주의: 병원권 기준(의과전문의 15명 이상)인데 병원권에 없는 곳 ' + ', '.join(big))
    out = ROOT / 'local.json'
    print(f'{out} {out.stat().st_size // 1024}KB')


if __name__ == '__main__':
    main(*sys.argv[1:5])
