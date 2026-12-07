"""행정안전부 인허가 자료(공공데이터포털 15154822 약국, 15154874 의원, 15154458 병원)에서 경남 업소를 받아 JSON으로 저장한다.

    python tools/fetch_license.py "<저장할 JSON 경로>"

- 인허가일자, 영업상태(폐업 포함), 사업장명, 소재지·도로명주소, 좌표(EPSG:5174)를 심평원 자료와 대조하려고 받는다.
- 약국·의원은 도로명주소가 '경상남도'로 시작하는 곳만 받는다. 병원 API에는 주소 조건이 없어서 전국을 받은 뒤 경남만 남긴다.
- 서비스키는 fetch_hours.py처럼 클립보드에서 읽는다. 세 API 모두 활용신청을 해 둬야 한다.
- 받은 파일은 저장소 밖에 둔다.
표준 라이브러리만 쓴다.
"""
import json, sys, urllib.error, urllib.parse, urllib.request
from fetch_hours import clipboard_key

API = 'https://apis.data.go.kr/1741000/'
ROWS = 100  # API 최대값
KINDS = {'pharmacies': True, 'clinics': True, 'hospitals': False}  # 이름: 도로명주소 조건을 쓸 수 있는지


def get(op, key, no, by_addr):
    params = {'serviceKey': key, 'pageNo': no, 'numOfRows': ROWS, 'returnType': 'json'}
    if by_addr:
        params['cond[ROAD_NM_ADDR::LIKE]'] = '경상남도'
    try:
        raw = urllib.request.urlopen(f'{API}{op}/info?{urllib.parse.urlencode(params)}', timeout=60).read()
    except urllib.error.HTTPError as e:
        # 키가 틀렸거나, 활용신청 직후 키가 아직 등록되지 않았으면 403이 온다
        sys.exit(f'{op} HTTP {e.code}: ' + e.read()[:300].decode('utf-8', 'replace'))
    try:
        r = json.loads(raw)
    except ValueError:
        sys.exit(f'{op} 응답을 읽지 못했습니다: ' + raw[:300].decode('utf-8', 'replace'))
    return r


def find(o, test):
    """응답 형식이 문서에 없어서, 조건에 맞는 첫 값을 깊이 우선으로 찾는다"""
    if test(o):
        return o
    for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
        hit = find(v, test)
        if hit is not None:
            return hit
    return None


def items_of(r):
    return find(r, lambda o: isinstance(o, list) and o and all(isinstance(x, dict) for x in o)) or []


def total_of(r):
    t = find(r, lambda o: isinstance(o, dict) and 'totalCount' in o)
    return int(t['totalCount']) if t else None


def main(out):
    key = urllib.parse.unquote(clipboard_key())
    res = {}
    for op, by_addr in KINDS.items():
        r = get(op, key, 1, by_addr)
        items, total = items_of(r), total_of(r)
        if total is None:
            sys.exit(f'{op} 응답에 totalCount가 없습니다: ' + json.dumps(r, ensure_ascii=False)[:500])
        no = 1
        while len(items) < total:
            no += 1
            more = items_of(get(op, key, no, by_addr))
            if not more:
                break
            items += more
            if no % 50 == 0:
                print(f'{op} {len(items)}/{total}', flush=True)
        if not by_addr:
            items = [x for x in items if any(str(v).startswith('경상남도') for v in x.values())]
        res[op] = items
        print(f'{op}: {len(items)}곳 (응답 총 {total})', flush=True)
        if items:
            print('  필드:', ', '.join(items[0].keys()), flush=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False)
    print(f'저장: {out}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
