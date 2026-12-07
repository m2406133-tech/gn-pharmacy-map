# 인허가 자료로 폐업·휴업·신규 표시 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 행정안전부 인허가 자료(2026-12-05 기준)로 지도의 폐업·휴업한 약국·의원·중소병원을 표시하고 계산에서 빼며, 심평원 기준일 뒤 새로 연 약국·의원을 지도에 더한다.

**Architecture:** 판정은 새 순수 모듈 `tools/licdata.py`에 두고 unittest로 시험한다. `tools/build_local.py`가 이 모듈로 local.json의 행에 `st`(상태), 병원권 약국에 `hst`, 전체에 `lb`(인허가 자료 기준일)를 붙이고 신규 행(`lic: 1`)을 더한다. index.html은 local.json을 읽은 직후 폐업·휴업한 곳을 `LOC.m·c·p`와 `P`에서 빼서 `LOC.shut`에 따로 두므로, 그 배열을 쓰는 계산(개수, 100m, 반경 분석, 메디컬 빌딩, 매물 찾기, AI로 특정)에서 한꺼번에 빠진다. 캔버스는 `LOC.shut`을 점선 표지로 따로 그린다.

**Tech Stack:** Python 3 표준 라이브러리(unittest), 정적 HTML/JS(네이버 지도 v3, 캔버스 OverlayView), node:test(기존 JS 시험).

**설계 문서:** `docs/superpowers/specs/2026-12-07-license-status-design.md`

## Global Constraints

- 저장소는 PUBLIC이다. 받은 인허가 원본(`C:/Users/hj/Downloads/license_gn.json`)과 서비스키는 저장소에 넣지 않는다. local.json에는 지금처럼 가공한 값만 넣는다.
- 기본 브랜치(main)에 커밋하지 않는다. 작업 브랜치는 `feat/license-status`이고, main 병합은 사용자 승인을 받은 뒤 한다.
- Python은 표준 라이브러리만 쓴다(build_local.py 머리말 규칙).
- 상태 값: 행에 `st`가 없으면 영업 중, `'휴업'`이면 휴업, `'YYYY-MM-DD'`이면 그날 폐업.
- 병원권 약국(DATA.ph)의 상태는 `hst`({ 약국 id: 상태 })에 넣는다. `hs`는 한약사 수로 이미 쓰고 있다.
- 정보창 문구: 폐업 "2026-07-10 폐업 (인허가 자료 2026-12-05 기준)", 휴업 "휴업 중 (인허가 자료 2026-12-05 기준)", 신규 "심평원 자료에 아직 없어 인허가 자료로 넣은 약국(개설일 개설)"(의원은 '의원').
- 표지: 폐업은 점선 윤곽 안 빨간 '폐', 휴업은 같은 윤곽 안 회색 '휴', 신규는 주황 NEW 딱지(오른쪽 위). 폐업·휴업 표지는 평소보다 크게(캡슐 길이 22→30, 의원 점 지름 12→19의 비율). 확대 15 미만에서는 글자와 NEW 딱지를 빼고 점선 윤곽만 그린다.
- 빌드 입력: 엑셀 폴더 `C:/Users/hj/Downloads/전국 병의원 및 약국 현황 2026.6`, 기준일 `2026-06-30`, 인허가 `C:/Users/hj/Downloads/license_gn.json`, 영업시간 `C:/Users/hj/Downloads/nmc_pharmacy_hours_gn.json`.
- 커밋 메시지 끝에 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`를 붙인다.

## 파일 구조

| 파일 | 할 일 |
|---|---|
| `tools/licdata.py` (새로 만듦) | 인허가 기록 찾기(규칙 1·2·3), 상태 판정, 갱신일, 신규 판정. 화면·파일 입출력 없음 |
| `tests/test_license.py` (새로 만듦) | licdata 시험(unittest) |
| `tools/build_local.py` | 약국 CSV 입력(`licenses`, `license_of`)을 인허가 JSON 입력으로 바꾸고, `st`·`hst`·`lb`·신규 행을 넣는다. p100·c100에서 폐업·휴업을 뺀다 |
| `local.json`, `version.json` | 다시 빌드한 결과 |
| `index.html` | 읽은 뒤 나누기, 캔버스 표지, 범례, 정보창·상세·말풍선 문구 |

---

### Task 1: 상태 판정 모듈 `tools/licdata.py`

**Files:**
- Create: `tools/licdata.py`
- Test: `tests/test_license.py`

**Interfaces:**
- Produces:
  - `Index(records: list[dict])`: 이름·전화로 찾는 색인. 속성 `name: dict[str, list]`, `tel: dict[str, list]`
  - `records_of(x: dict, idx: Index) -> list[dict]`: x는 local.json 행 형식(`n`, `a`, `t`)
  - `status(recs: list[dict]) -> str | None`: None(영업 중이거나 못 찾음), `'휴업'`, `'YYYY-MM-DD'`
  - `best(recs: list[dict]) -> dict | None`: 영업 중 기록 우선, 없으면 가장 최근 기록(면적·좌표를 읽을 기록)
  - `updated(lic: dict) -> str`: 세 목록의 DAT_UPDT_PNT 중 가장 늦은 날짜 `'YYYY-MM-DD'`
  - `is_new(r: dict, basis: str) -> bool`: 기준일 뒤 인허가, 영업 중, 좌표 있음
  - 상수 `OPEN = '영업/정상'`

- [ ] **Step 1: 실패하는 시험을 쓴다**

`tests/test_license.py`:

```python
"""tools/licdata.py 시험. 실행: python -m unittest discover -s tests -p "test_*.py" """
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import licdata as L


def rec(n, a, st='영업/정상', o='2020-01-01', c='', t='', no=None, up='2026-12-05 21:30:00'):
    return {'BPLC_NM': n, 'ROAD_NM_ADDR': a, 'LOTNO_ADDR': '', 'TELNO': t, 'SALS_STTS_NM': st,
            'LCPMT_YMD': o, 'CLSBIZ_YMD': c, 'MNG_NO': no or n + a + o, 'DAT_UPDT_PNT': up,
            'CRD_INFO_X': '300000.0', 'CRD_INFO_Y': '180000.0', 'PMCY_SALS_AREA': '50'}


ROW = {'n': '아이맘약국', 'a': '경상남도 거제시 거제중앙로 1, 1층 (상동동)', 't': '055-111-2222'}


class Status(unittest.TestCase):
    def test_open_record_wins(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '폐업', c='2019-05-01'),
                rec('아이맘약국', '경상남도 거제시 거제중앙로 1, 2층')]
        self.assertIsNone(L.status(L.records_of(ROW, L.Index(recs))))

    def test_closed_gives_date(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1 (상동동)', '폐업', c='2026-07-10')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '2026-07-10')

    def test_cancelled_counts_as_closed(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '취소/말소/만료/정지/중지', c='2026-08-01')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '2026-08-01')

    def test_suspended(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '휴업')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '휴업')

    def test_latest_record_decides(self):
        # 2015년에 폐업한 옛 기록보다 2022년에 다시 연 뒤 휴업한 기록이 최근이다
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '폐업', o='2010-01-01', c='2015-03-01'),
                rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '휴업', o='2022-01-01')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '휴업')

    def test_not_found_is_open(self):
        self.assertEqual(L.records_of(ROW, L.Index([rec('다른약국', '경상남도 거제시 거제중앙로 1')])), [])
        self.assertIsNone(L.status([]))

    def test_found_by_phone(self):
        recs = [rec('새이름약국', '경상남도 거제시 거제중앙로 1', '폐업', c='2026-09-01', t='055-111-2222')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '2026-09-01')

    def test_moved_lot_number_stays_open(self):
        # 진주 해동약국: 지도 주소(263번지)에는 옛 폐업 기록만 있고, 같은 시의 259번지에 영업 기록이 있다
        row = {'n': '해동약국', 'a': '경상남도 진주시 진주대로 263 (칠암동)', 't': ''}
        recs = [rec('해동약국', '경상남도 진주시 진주대로 263', '폐업', c='2001-01-01'),
                rec('해동약국', '경상남도 진주시 진주대로 259')]
        self.assertIsNone(L.status(L.records_of(row, L.Index(recs))))

    def test_same_name_other_city_ignored(self):
        recs = [rec('아이맘약국', '경상남도 김해시 김해대로 5', '폐업', c='2026-07-01')]
        self.assertEqual(L.records_of(ROW, L.Index(recs)), [])


class Helpers(unittest.TestCase):
    def test_best_prefers_open(self):
        a, b = rec('가', 'x', '폐업', c='2026-01-01'), rec('가', 'x')
        self.assertIs(L.best([a, b]), b)
        self.assertIsNone(L.best([]))

    def test_updated(self):
        lic = {'pharmacies': [rec('가', 'x', up='2026-12-05 21:30:12')], 'clinics': [rec('나', 'y', up='2026-11-01 10:00:00')],
               'hospitals': []}
        self.assertEqual(L.updated(lic), '2026-12-05')

    def test_is_new(self):
        self.assertTrue(L.is_new(rec('가', 'x', o='2026-08-01'), '2026-06-30'))
        self.assertFalse(L.is_new(rec('가', 'x', o='2026-06-30'), '2026-06-30'))
        self.assertFalse(L.is_new(rec('가', 'x', '폐업', o='2026-08-01', c='2026-10-01'), '2026-06-30'))
        self.assertFalse(L.is_new(dict(rec('가', 'x', o='2026-08-01'), CRD_INFO_X=''), '2026-06-30'))


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: 시험이 실패하는지 본다**

Run: `python -m unittest discover -s tests -p "test_*.py" -v`
Expected: `ModuleNotFoundError: No module named 'licdata'`

- [ ] **Step 3: 모듈을 쓴다**

`tools/licdata.py`:

```python
"""행정안전부 인허가 자료(tools/fetch_license.py가 받은 JSON)로 지도 업소의 영업상태를 정하는 순수 함수.

build_local.py가 쓰고, tests/test_license.py로 시험한다. 파일을 읽거나 쓰지 않는다.
지도 업소마다 인허가 기록을 찾는다(앞 단계에서 찾으면 멈춘다).
  1. 이름(공백·괄호 제거)과 건물(도로명주소의 쉼표·괄호 앞)이 같다.
  2. 전화번호(숫자만)와 건물이 같다.
  3. 이름이 같고 같은 시에 있다.
1·2단계에서 찾은 기록이 모두 영업 중이 아니면 3단계의 영업 기록도 본다. 번지만 바뀐 곳(진주 해동약국)을 폐업으로 잘못 보지 않게 한다.
"""
import re

OPEN = '영업/정상'
nm = lambda s: re.sub(r'[\s()（）]', '', s or '').replace('주식회사', '')
bk = lambda a: re.sub(r'\s', '', re.split(r'[,(]', a or '')[0])
tel = lambda t: re.sub(r'\D', '', t or '')
city = lambda a: ' '.join((a or '').split()[:2])   # '경상남도 창원시'
addr = lambda r: r.get('ROAD_NM_ADDR') or r.get('LOTNO_ADDR') or ''
when = lambda r: max(r.get('CLSBIZ_YMD') or '', r.get('LCPMT_YMD') or '')   # 그 기록의 마지막 사건 날짜


class Index:
    def __init__(self, records):
        self.name, self.tel = {}, {}
        for r in records:
            self.name.setdefault(nm(r['BPLC_NM']), []).append(r)
            if tel(r.get('TELNO')):
                self.tel.setdefault(tel(r['TELNO']), []).append(r)


def records_of(x, idx):
    """지도 업소 x(n·a·t)의 인허가 기록 목록. 못 찾으면 빈 목록."""
    b, same = bk(x['a']), idx.name.get(nm(x['n']), [])
    near = [r for r in same if bk(addr(r)) == b] or [r for r in idx.tel.get(tel(x.get('t')), []) if bk(addr(r)) == b]
    if any(r['SALS_STTS_NM'] == OPEN for r in near):
        return near
    town = [r for r in same if city(addr(r)) == city(x['a'])]
    return near + [r for r in town if r['SALS_STTS_NM'] == OPEN] if near else town


def status(recs):
    """None(영업 중이거나 못 찾음), '휴업', 'YYYY-MM-DD'(폐업일). 폐업·취소·제외는 모두 폐업으로 본다."""
    if not recs or any(r['SALS_STTS_NM'] == OPEN for r in recs):
        return None
    last = max(recs, key=when)
    if last['SALS_STTS_NM'] == '휴업':
        return '휴업'
    return last.get('CLSBIZ_YMD') or (last.get('DAT_UPDT_PNT') or '')[:10]


def best(recs):
    """면적·좌표를 읽을 기록: 영업 중 기록 중 가장 최근 것, 없으면 가장 최근 기록."""
    live = [r for r in recs if r['SALS_STTS_NM'] == OPEN]
    return max(live or recs, key=when) if recs else None


def updated(lic):
    return max((r.get('DAT_UPDT_PNT') or '')[:10] for v in lic.values() for r in v)


def is_new(r, basis):
    return r['SALS_STTS_NM'] == OPEN and (r.get('LCPMT_YMD') or '') > basis and bool(r.get('CRD_INFO_X'))
```

- [ ] **Step 4: 시험이 통과하는지 본다**

Run: `python -m unittest discover -s tests -p "test_*.py" -v`
Expected: 12개 모두 `ok`, 마지막 줄 `OK`

- [ ] **Step 5: 커밋**

```bash
git add tools/licdata.py tests/test_license.py
git commit -m "feat: 인허가 기록으로 영업상태를 정하는 licdata 모듈과 시험"
```

---

### Task 2: build_local.py가 인허가 JSON으로 상태와 신규를 넣는다

**Files:**
- Modify: `tools/build_local.py` (머리말 docstring, `import`, `licenses`·`license_of` 삭제, `main`의 `if license_file:` 블록과 p100·c100 계산, `data` 조립)
- Output: `local.json`, `version.json`

**Interfaces:**
- Consumes: Task 1의 `licdata.Index`, `records_of`, `status`, `best`, `updated`, `is_new`, `licdata.OPEN`
- Produces (index.html이 읽는 local.json 키):
  - `m`·`c`·`p` 행의 `st` (없으면 영업)
  - `c`·`p` 신규 행의 `lic: 1` (의원 신규 행은 `d: 0`, `sp: 0`, `dp` 없음)
  - `hst`: `{ 병원권 약국 id: 상태 }`
  - `lb`: `'YYYY-MM-DD'`

- [ ] **Step 1: 머리말과 import를 고친다**

docstring의 인허가 줄 세 개(`- 인허가 약국 파일(행정안전부 전국약국표준데이터)을 주면 …` ~ `… (lic: 1, id는 관리번호의 해시).`)와 실행 줄을 다음으로 바꾼다.

```python
    python tools/build_local.py "<엑셀 폴더>" 2026-06-30 ["<인허가 JSON>"] ["<영업시간 JSON>"]
```

```python
- 인허가 JSON(tools/fetch_license.py로 받는다: 약국·의원·병원)을 주면 tools/licdata.py 규칙으로 기록을 찾아
  · 약국영업면적(㎡)을 로컬 약국 ar, 병원권 약국 hp({ 약국 id: 면적 })에 넣는다. 창고형약국 판정에 쓴다.
  · 폐업·휴업을 로컬 행의 st, 병원권 약국의 hst({ 약국 id: 상태 })에 넣는다. 상태는 '휴업' 또는 폐업일 'YYYY-MM-DD'.
    폐업·휴업한 곳은 p100·c100에서 뺀다. 인허가 자료의 갱신일은 lb에 넣는다.
  · 심평원 기준일 뒤에 연 7개 시 약국·의원(종별 '의원')과, 그 전에 열었어도 심평원에 없는 창고형약국을
    로컬 약국·의원에 더한다(lic: 1, id는 관리번호의 해시). 좌표(EPSG:5174)는 대조된 쌍으로 경위도로 바꾼다.
```

import 줄은 `import csv, hashlib, io, json, math, re, sys, zipfile` → `import hashlib, json, math, re, sys, zipfile`로, 그 아래 `import dataio` 다음 줄에 `import licdata`를 더한다. (`csv`·`io`는 지울 `licenses`만 쓴다. 지우기 전에 `grep -n "csv\.\|io\." tools/build_local.py`로 다른 사용처가 없는지 확인한다.)

- [ ] **Step 2: `licenses`와 `license_of` 함수를 지운다**

`def licenses(path):` 부터 그 함수 끝(`return out`)까지, `def license_of(p, by_key, by_name):`부터 `return lic`까지 지운다. `num`은 아래에서 계속 쓴다.

- [ ] **Step 3: `if license_file:` 블록을 바꾼다**

`hp, added = {}, []` 줄부터 `print('인허가 자료로 더한 창고형약국: ' …)` 줄까지를 다음으로 바꾼다.

```python
    hp, hst, lb, added, new_c = {}, {}, None, [], []
    if license_file:
        lic = json.loads(Path(license_file).read_text(encoding='utf-8'))
        lb = licdata.updated(lic)
        idx = {k: licdata.Index(v) for k, v in lic.items()}
        used, pairs = set(), []

        def check(x, kind):
            """x의 인허가 기록을 찾아 상태를 돌려주고, 영업 중이면 좌표 대조 쌍을 모은다."""
            recs = licdata.records_of(x, idx[kind])
            used.update(r['MNG_NO'] for r in recs)
            st, r = licdata.status(recs), licdata.best(recs)
            if st is None and r and num(r.get('CRD_INFO_X')) is not None:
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
```

- [ ] **Step 4: p100·c100에서 폐업·휴업을 뺀다**

`allph = hph + local` 줄과 `p['c100'] = …` 줄을 다음처럼 바꾼다(그 사이 줄은 그대로).

```python
    allph = [p for p in hph if p['id'] not in hst] + [p for p in local if 'st' not in p]   # 폐업·휴업은 세지 않는다
```

```python
    live_c = [c for c in clinics if 'st' not in c]
    for p in local:
        p['c100'] = sum(gap(p, c) <= 100 for c in live_c)
```

- [ ] **Step 5: local.json에 `hst`·`lb`를 넣는다**

```python
    if license_file:
        data['hp'] = hp
```
를 다음으로 바꾼다.

```python
    if license_file:
        data.update(hp=hp, hst=hst, lb=lb)
```

- [ ] **Step 6: 시험과 빌드를 돌린다**

Run: `python -m unittest discover -s tests -p "test_*.py"` → `OK`

먼저 지금의 local.json을 비교용으로 스크래치에 복사한 뒤 빌드한다.

```bash
cp local.json "C:/Users/hj/AppData/Local/Temp/claude/s/444759691353/scratchpad/local.before.json"
PYTHONIOENCODING=utf-8 python tools/build_local.py "C:/Users/hj/Downloads/전국 병의원 및 약국 현황 2026.6" 2026-06-30 "C:/Users/hj/Downloads/license_gn.json" "C:/Users/hj/Downloads/nmc_pharmacy_hours_gn.json"
```

Expected(2026-12-07 대조 결과와 비교):
- `폐업·휴업:` 로컬 약국+병원권 약국 합이 약 22곳(27곳 중 번지·상호만 바뀐 5곳은 빠져야 한다), 의원 약 21~23곳, 중소병원 약 4곳, `인허가 자료 2026-12-05 기준`
- `인허가 좌표 변환 검증:` 오차 중앙값 10m 안
- `인허가 자료로 더한 약국:` 16곳 안팎이고 `메디큰약국`과 `양산메가약국`이 들어 있다

- [ ] **Step 7: 예전 local.json과 비교한다**

```bash
PYTHONIOENCODING=utf-8 python -I - "C:/Users/hj/AppData/Local/Temp/claude/s/444759691353/scratchpad/local.before.json" local.json <<'EOF'
import json, sys
def load(f):
    d = json.load(open(f, encoding='utf-8'))
    return d, {g: {r[0]: dict(zip(d['columns'][g], r)) for r in d[g]} for g in 'mcp'}
(a, A), (b, B) = load(sys.argv[1]), load(sys.argv[2])
for g in 'mcp':
    gone = set(A[g]) - set(B[g]); new = set(B[g]) - set(A[g])
    print(g, '없어진 id', len(gone), '새 id', len(new), [B[g][i]['n'] for i in new][:20])
    print('  st', sorted((B[g][i]['n'], B[g][i]['st']) for i in B[g] if B[g][i].get('st'))[:40])
print('hst', b.get('hst'), 'lb', b.get('lb'))
EOF
```

Expected: `없어진 id`는 `p`에서 0이어야 한다(창고형으로 더했던 양산메가약국 id 0791a12a도 그대로). 거제 `아이맘약국`이 `st`에 있고 `미즈맘소아청소년과` 계열 의원이 `c`의 `st`에 있다. 목록을 사용자에게 보여 줄 수 있게 출력 그대로 둔다. `해동약국`이 `st`에 없어야 한다.

- [ ] **Step 8: 커밋**

```bash
git add tools/build_local.py local.json version.json
git commit -m "feat: 인허가 자료로 폐업·휴업 상태와 신규 약국·의원을 local.json에 넣음"
```

---

### Task 3: index.html이 폐업·휴업을 계산에서 뺀다

**Files:**
- Modify: `index.html` — local.json을 받는 `Promise.all([...]).then(([L, poi, bn]) => {` 블록(지금 약 1600줄)

**Interfaces:**
- Consumes: Task 2의 `st`, `hst`, `lb`
- Produces:
  - `LOC.shut`: `[{ k: 'l' | 'c' | 'm', x }]` (x는 merc 좌표 `x.m`을 가진 행). 병원권 약국도 `k: 'l'`로 들어간다
  - `LOC.P`·`LOC.C`·`LOC.M`: 폐업·휴업을 포함한 id 색인(정보창·상세가 쓴다)
  - `LOC.m`·`LOC.c`·`LOC.p`, `P`: 영업 중인 곳만
  - `LOC.lb`: 인허가 자료 기준일

- [ ] **Step 1: 블록을 고친다**

지금 코드:

```js
  L.m.concat(L.c, L.p).forEach(x => { x.m = merc(x.x, x.y); });
  assignTilt(L.p, P);   // 병원권 약국과 가까운 로컬 약국도 그 약국과 반대로 기울인다
  L.m.forEach(m => { m.zr = zoneR(m.d); });   // 중소병원은 의사가 적어 ZONE과 거의 같다
  Object.assign(LOC, L, { M: byId(L.m), C: byId(L.c), P: byId(L.p) });
  applyZones();   // 로컬 의원 자료가 와야 병원권과 의원권에 함께 든 약국을 가를 수 있다
  assignKind(L.p, L.m);
  assignKind(P.filter(p => p.pk !== 'h'), L.m);   // 병원권 병원에서 멀거나 의원에 딸린 약국도 중소병원 반경 안이면 중소병원 약국이다
  P.forEach(paintPm);
  LOC.B = Bldg.medicalBuildings(L.c, bn, MED_MIN);
```

바꾼 코드:

```js
  L.m.concat(L.c, L.p).forEach(x => { x.m = merc(x.x, x.y); });
  /* 인허가 자료로 폐업·휴업이 확인된 곳(행의 st, 병원권 약국은 hst)은 지도에만 점선 표지로 남기고 계산에서 뺀다.
     개수·100m·반경 분석·메디컬 빌딩·매물 찾기·AI로 특정은 모두 LOC.m·c·p와 P를 쓰므로, 그 배열에서 빼고 LOC.shut에 따로 둔다.
     병원권 약국은 P와 HTML 마커에서 빼고 로컬 약국 색인(LOC.P)에 넣어, 캔버스 표지·정보창·상세를 로컬 약국과 같이 쓴다 */
  const hst = L.hst || {};
  P.filter(p => hst[p.id]).forEach(p => {
    P.splice(P.indexOf(p), 1);
    const o = state.pm[p.id]; if (o) { o.m.setMap(null); delete state.pm[p.id]; }
    L.p.push(Object.assign(p, { st: hst[p.id], m: merc(p.x, p.y) }));
  });
  assignTilt(L.p, P);   // 병원권 약국과 가까운 로컬 약국도 그 약국과 반대로 기울인다
  L.m.forEach(m => { m.zr = zoneR(m.d); });   // 중소병원은 의사가 적어 ZONE과 거의 같다
  Object.assign(LOC, L, { M: byId(L.m), C: byId(L.c), P: byId(L.p),
    shut: [['m', 'm'], ['c', 'c'], ['p', 'l']].flatMap(([g, k]) => L[g].filter(x => x.st).map(x => ({ k, x }))) });
  ['m', 'c', 'p'].forEach(g => { LOC[g] = L[g].filter(x => !x.st); });
  applyZones();   // 로컬 의원 자료가 와야 병원권과 의원권에 함께 든 약국을 가를 수 있다
  assignKind(LOC.p, LOC.m);
  assignKind(P.filter(p => p.pk !== 'h'), LOC.m);   // 병원권 병원에서 멀거나 의원에 딸린 약국도 중소병원 반경 안이면 중소병원 약국이다
  P.forEach(paintPm);
  LOC.B = Bldg.medicalBuildings(LOC.c, bn, MED_MIN);
```

`const LOC = { basis:'', err:false, m:[], c:[], p:[], B:[], M:{}, C:{}, P:{} };` 줄은 `shut:[]`을 더해 `const LOC = { basis:'', err:false, m:[], c:[], p:[], B:[], M:{}, C:{}, P:{}, shut:[] };`로 바꾼다(지도가 자료보다 먼저 그려질 때 `LOC.shut.forEach`가 깨지지 않게).

- [ ] **Step 2: 미리보기로 계산에서 빠졌는지 확인한다**

`preview_start {name: "static"}`로 `http://localhost:8765`를 연다. 지도가 뜬 뒤 javascript_tool로 다음을 실행한다.

```js
const sk = new Set(LOC.shut.map(s => s.x.id + ''));
({ shut: LOC.shut.length,
   inLists: LOC.m.concat(LOC.c, LOC.p).filter(x => x.st).length,
   inP: P.filter(p => (LOC.hst || {})[p.id]).length,
   inCands: adCandidates().filter(c => sk.has(c.key.slice(2))).length,
   inBldg: LOC.B.flatMap(b => b.c).filter(c => c.st).length })
```

Expected: `shut`은 Task 2 Step 6의 합계와 같고, 나머지 넷은 모두 0. read_console_messages(onlyErrors)에 오류가 없다.

- [ ] **Step 3: 커밋**

```bash
git add index.html
git commit -m "feat: 폐업·휴업한 곳을 개수·반경·매물 찾기 계산에서 뺌"
```

---

### Task 4: 캔버스 표지(폐·휴·NEW)와 범례

**Files:**
- Modify: `index.html` — `PILL_C` 상수 근처(약 956줄), `addDots`의 `draw()`, 범례(약 440~455줄), CSS(약 171줄 `.lg-p` 다음)

**Interfaces:**
- Consumes: Task 3의 `LOC.shut`, 행의 `lic`
- Produces: `SHUT_K = 30 / 22`, `SHUT_C = 19 / 12`, 상수 `NEW_C = '#E8590C'`. 폐업·휴업 점은 `this.pts`에 `{ px, py, rad, kind: k, id }`로 들어가 기존 클릭(`tapPh`/`selectPlace`)과 말풍선이 그대로 동작한다

- [ ] **Step 1: 상수를 더한다**

`const PILL_Y = '#F6B80A', PILL_ROT = -50, PILL_S = 1.45;` 줄 바로 아래에:

```js
// 폐업·휴업 표지는 글자('폐'·'휴')가 들어가도록 평소보다 크게 그린다: 캡슐 길이 22→30, 의원 점 지름 12→19의 비율. 신규는 주황 NEW 딱지
const SHUT_K = 30 / 22, SHUT_C = 19 / 12, SHUT_RED = '#C62828', SHUT_GRAY = '#6B6B6B', NEW_C = '#E8590C';
```

- [ ] **Step 2: 신규 딱지 위치를 모은다**

`draw()` 안의 `const pills = [], poops = [];`를 `const pills = [], poops = [], news = [];`로 바꾼다.

`put` 함수 안 `this.pts.push({ px, py, rad, kind, id: x.id });` 다음 줄에:

```js
        if (x.lic && zoom >= 15) news.push([px + rad, py - rad]);
```

창고형 분기의 `poops.push([px, py, L, zs]); this.pts.push({ px, py, rad: half, kind: 'l', id: p.id });` 다음 줄과, 캡슐 분기의 `pills.push(…); this.pts.push(…);` 다음 줄에 각각:

```js
        if (p.lic && zoom >= 15) news.push([px + half, py - L.hh * zs]);
```

- [ ] **Step 3: 폐업·휴업 표지와 NEW 딱지를 그린다**

`if (tags.length) {   // 이름표는 …` 블록 바로 앞에 넣는다.

```js
      // 폐업·휴업(LOC.shut): 점선 윤곽 안에 빨간 '폐'·회색 '휴'. 약국은 캡슐 모양, 의원·중소병원은 동그라미.
      // 글자가 읽히지 않는 확대 15 미만에서는 점선 윤곽(동그라미)만 그린다. 영업 중인 점 위에 그려 겹쳐도 보이게 한다
      const shutOn = { l: document.getElementById('optPh').checked, c: state.groups.loc, m: state.groups.mid };
      const fam = getComputedStyle(document.body).fontFamily;
      LOC.shut.forEach(({ k, x }) => {
        if (!shutOn[k]) return;
        const px = this.px(x.m), py = this.py(x.m);
        if (px < -30 || py < -30 || px > W + 30 || py > Hh + 30) return;
        const big = zoom >= 15, closed = x.st !== '휴업';
        g.save(); g.translate(px, py); g.setLineDash([3, 2]); g.lineWidth = 1.4; g.strokeStyle = SHUT_GRAY; g.fillStyle = 'rgba(255,255,255,.9)';
        let rad, font;
        if (k === 'l' && big) {   // 평소 캡슐(길이 15·두께 6.4에 PILL_S·pillZoom 배)의 SHUT_K배, 두께는 글자가 들어가게 1.4배 더
          const s = PILL_S * pillZoom(zoom) * SHUT_K, len = 15 * s, th = 6.4 * s * 1.4;
          g.save(); g.rotate(PILL_ROT * Math.PI / 180); g.beginPath(); g.roundRect(-len / 2, -th / 2, len, th, th / 2); g.fill(); g.stroke(); g.restore();
          rad = len / 2; font = th * .62;
        } else {
          rad = (k === 'l' ? r * .85 : k === 'm' ? r * 1.25 : r) * SHUT_C;
          g.beginPath(); g.arc(0, 0, rad, 0, 7); g.fill(); g.stroke();
          font = rad * 1.15;
        }
        if (big) {
          g.setLineDash([]); g.fillStyle = closed ? SHUT_RED : SHUT_GRAY; g.font = `700 ${Math.round(font)}px ${fam}`;
          g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(closed ? '폐' : '휴', 0, 1);
        }
        g.restore();
        this.pts.push({ px, py, rad, kind: k, id: x.id });
      });
      if (news.length) {   // 신규(lic: 1): 표지 오른쪽 위에 주황 NEW 딱지
        g.save(); g.font = `700 9px ${fam}`; g.textAlign = 'center'; g.textBaseline = 'middle';
        news.forEach(([x, y]) => {
          g.fillStyle = NEW_C; g.beginPath(); g.roundRect(x - 3, y - 12, 25, 12, 3); g.fill();
          g.fillStyle = '#fff'; g.fillText('NEW', x + 9.5, y - 5.5);
        });
        g.restore();
      }
```

- [ ] **Step 4: 범례를 더한다**

CSS의 `.lg-p{--c:#24479A}.lg-mp{--c:#A8432A}.lg-lp{--c:#17753F}` 줄 다음에:

```css
.lg-new{font-style:normal;font-size:9px;font-weight:700;color:#fff;background:#E8590C;border-radius:3px;padding:1px 3px;line-height:1.2}
```

범례의 `<span id="lgWh" hidden>…</span></div>` 줄에서 `</div>` 앞에 다음을 넣는다(창고형 줄 다음, 로컬 묶음 안).

```html
      <b>인허가 자료</b>
      <span><svg width="22" height="20" viewBox="-11 -10 22 20" aria-hidden="true"><rect x="-10" y="-6" width="20" height="12" rx="6" transform="rotate(-50)" fill="#fff" stroke="#6B6B6B" stroke-width="1.2" stroke-dasharray="3 2"/><text x="0" y="1" text-anchor="middle" dominant-baseline="middle" font-size="9" font-weight="700" fill="#C62828">폐</text></svg>폐업 (계산에서 뺌)</span>
      <span><svg width="22" height="20" viewBox="-11 -10 22 20" aria-hidden="true"><circle r="8" fill="#fff" stroke="#6B6B6B" stroke-width="1.2" stroke-dasharray="3 2"/><text x="0" y="1" text-anchor="middle" dominant-baseline="middle" font-size="9" font-weight="700" fill="#6B6B6B">휴</text></svg>휴업 (계산에서 뺌)</span>
      <span><i class="lg-new">NEW</i>심평원 자료 뒤 새로 연 곳</span>
```

- [ ] **Step 5: 미리보기로 확인한다**

페이지를 다시 읽고, 거제 상동동(아이맘약국)으로 확대 18에서 본다. javascript_tool:

```js
const x = LOC.shut.find(s => s.x.n === '아이맘약국').x;
// 사이트 지도 객체는 state.map이다
state.map.setCenter(new naver.maps.LatLng(x.y, x.x)); state.map.setZoom(18); 'ok'
```

screenshot으로 확인할 것:
- 아이맘약국: 점선 캡슐 안 빨간 '폐'
- 미즈맘소아청소년과: 점선 동그라미 안 빨간 '폐'
- 메디큰약국: 평소 캡슐 오른쪽 위에 주황 NEW 딱지
- 범례에 세 줄이 보인다

확대 14로 바꿔 '폐' 글자와 NEW 딱지가 사라지고 점선 동그라미만 남는지 본다. 표지를 눌러 정보창(약국)·상세(의원)가 열리고 콘솔 오류가 없는지 본다. 승인 디자인 `C:\Users\hj\.gstack\projects\gn-pharmacy-map\designs\closed-new-markers-20261207\variant-B3.jpg`와 나란히 비교한다.

- [ ] **Step 6: 커밋**

```bash
git add index.html
git commit -m "feat: 폐업·휴업은 점선 표지에 폐·휴, 신규는 NEW 딱지로 지도에 그림"
```

---

### Task 5: 정보창·상세·말풍선 문구

**Files:**
- Modify: `index.html` — `phTitle` 근처(약 1022줄), `focusLoc`(로컬 약국 정보창), `renderPh`(약국 상세), `renderPlace`(의원·중소병원 상세), 지도 `mousemove` 말풍선, CSS

**Interfaces:**
- Consumes: Task 3의 `LOC.lb`, 행의 `st`, `lic`
- Produces: `stText(x) -> string` (영업 중이면 `''`)

- [ ] **Step 1: 문구 함수를 더한다**

`const phTitle = …` 줄 바로 아래에:

```js
// 인허가 자료로 확인한 폐업·휴업 문구. 영업 중이면 빈 글이다
const stText = x => !x.st ? '' : `${x.st === '휴업' ? '휴업 중' : x.st + ' 폐업'} (인허가 자료 ${LOC.lb} 기준)`;
```

CSS(`.lg-new` 다음 줄)에:

```css
.st-line{color:#C62828;font-weight:600}
```

- [ ] **Step 2: 로컬 약국 정보창(focusLoc)**

`focusLoc`의 `state.iw.setContent(\`<div class="iw"><strong>${esc(p.n)}${whTag('l:' + id)}</strong>` 바로 뒤에 다음을 끼워 넣는다.

```js
${p.st ? `<span class="st-line">${esc(stText(p))}</span><br>` : ''}
```

- [ ] **Step 3: 약국 상세(renderPh)**

`renderPh`의 `${hrs ? \`<p class="addr">영업시간 ${esc(hrs)}</p>\` : ''}` 줄 앞에:

```js
    ${p.st ? `<p class="addr st-line">${esc(stText(p))}</p>` : ''}
    ${p.lic ? `<p class="addr">심평원 자료에 아직 없어 인허가 자료로 넣은 약국(${esc(p.o)} 개설)</p>` : ''}
```

(정보창의 lic 문구는 이미 있다. 상세에는 없어서 같은 문구를 쓴다.)

- [ ] **Step 4: 의원·중소병원 상세(renderPlace)**

`renderPlace`의 `<dl class="facts n3 …">` 줄 앞에:

```js
    ${c.st ? `<p class="addr st-line">${esc(stText(c))}</p>` : ''}
    ${c.lic ? `<p class="addr">심평원 자료에 아직 없어 인허가 자료로 넣은 의원(${esc(c.o)} 개설). 의사 수와 진료과목은 다음 심평원 자료에서 채워집니다.</p>` : ''}
```

- [ ] **Step 5: 지도 말풍선**

`mousemove` 처리의

```js
    const text = p ? (p.kind === 'l' ? phTitle('l:' + p.id, LOC.P[p.id]) : (p.kind === 'm' ? LOC.M : LOC.C)[p.id].n) : flowTip(e.coord);
```

를 다음으로 바꾼다.

```js
    const x = p && (p.kind === 'l' ? LOC.P : p.kind === 'm' ? LOC.M : LOC.C)[p.id];
    const text = p ? (p.kind === 'l' ? phTitle('l:' + p.id, x) : x.n) + (x.st ? ` · ${x.st === '휴업' ? '휴업' : '폐업'}` : '') : flowTip(e.coord);
```

- [ ] **Step 6: 미리보기로 확인한다**

거제 상동동에서 확인한다.
- 아이맘약국을 누르면 정보창에 빨간 "2026-…-… 폐업 (인허가 자료 2026-12-05 기준)"이 보이고, 약국 상세에도 같은 줄이 있다.
- 미즈맘소아청소년과를 누르면 의원 상세에 같은 형식의 줄이 있다.
- 신규 의원 하나(빌드 출력의 `인허가 자료로 더한 의원` 중 첫 곳)를 이름 검색으로 열어 인허가 문구가 보인다.
- 마우스를 폐업 표지에 올리면 말풍선 끝에 "· 폐업"이 붙는다.
- read_console_messages(onlyErrors)에 오류가 없다.

- [ ] **Step 7: 커밋**

```bash
git add index.html
git commit -m "feat: 정보창·상세·말풍선에 폐업·휴업·신규 문구 표시"
```

---

### Task 6: 전체 확인과 마무리

**Files:** 없음(확인만)

- [ ] **Step 1: 모든 시험을 돌린다**

Run: `python -m unittest discover -s tests -p "test_*.py"` → `OK`
Run: `node --test tests/` → 실패 0 (매물 찾기 규칙 admatch.js는 바꾸지 않았으므로 기존 시험이 그대로 통과해야 한다)

- [ ] **Step 2: 매물 찾기에서 폐업 약국이 빠지는지 본다**

미리보기에서 매물 찾기에 지역 '거제', 동 '상동동'을 넣고 찾기를 누른다. 결과 목록에 `아이맘약국`이 없고 `메디큰약국`이 있는지 read_page로 확인한다.

- [ ] **Step 3: 휴대폰 폭에서 범례와 표지를 본다**

resize_window `mobile`로 바꾸고 범례를 열어 세 줄이 잘리지 않는지 screenshot으로 본다. 끝나면 `desktop`으로 되돌린다.

- [ ] **Step 4: 메모를 갱신한다**

`memory/service-key-at-pc.md`의 "대기 중인 일" 문장을 "2026-12-07 인허가 대조와 지도 반영 완료. 다음 갱신은 PC 앞에서 fetch_license.py → build_local.py 네 인자로 다시 빌드한다"로 바꾼다.

- [ ] **Step 5: 사용자에게 병합 여부를 묻는다**

`feat/license-status`의 커밋 목록과 확인 결과(폐업·휴업·신규 수, 화면 사진)를 보여 주고 main 병합·푸시를 물어본다. 승인 전에는 병합하지 않는다.

---

## 알려진 한계

- 병원권 약국이 폐업·휴업이면 로컬 약국 색인으로 옮기므로, 그 약국의 비공개 메모(`memo.p`)는 정보창에 보이지 않는다. 다음 심평원 자료로 다시 빌드하면 그 약국이 빠지므로 따로 옮기지 않는다.
- 신규 의원은 의사 수가 0으로 보인다. 상세의 문구로 설명한다.
- 병원권 28곳(DATA.hosp)의 폐업은 이번 범위가 아니다.
