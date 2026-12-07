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


def status(recs, opened=''):
    """None(영업 중이거나 못 찾음), '휴업', 'YYYY-MM-DD'(폐업일). 폐업·취소·제외는 모두 폐업으로 본다.
    폐업일이 지도 업소의 개설일(opened) 이전이거나 같으면 앞 업소의 기록이므로 None."""
    if not recs or any(r['SALS_STTS_NM'] == OPEN for r in recs):
        return None
    last = max(recs, key=when)
    if last['SALS_STTS_NM'] == '휴업':
        return '휴업'
    end = last.get('CLSBIZ_YMD') or (last.get('DAT_UPDT_PNT') or '')[:10]
    return None if opened and end <= opened else end


def best(recs):
    """면적·좌표를 읽을 기록: 영업 중 기록 중 가장 최근 것, 없으면 가장 최근 기록."""
    live = [r for r in recs if r['SALS_STTS_NM'] == OPEN]
    return max(live or recs, key=when) if recs else None


def updated(lic):
    return max((r.get('DAT_UPDT_PNT') or '')[:10] for v in lic.values() for r in v)


def is_new(r, basis):
    return r['SALS_STTS_NM'] == OPEN and (r.get('LCPMT_YMD') or '') > basis and bool(r.get('CRD_INFO_X'))
