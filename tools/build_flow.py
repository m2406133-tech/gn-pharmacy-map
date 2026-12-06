"""유동인구 칸(flow.json)을 만든다. 관리자만 지도에 켜는 '유동인구' 레이어(flow.js)가 읽는다.

원본은 flow/자료/ 다(예전 '용원 유동인구\만들기'에서 옮겨 옴). 소상공인365 상세분석을 50m 칸마다 따로 돌려 받은 유동인구(2026년 9월, SKT 추정)로,
드림빌딩(안골로 338) 반경 200m 칸(cells50.json)과 용원로 칸(ywplan.json의 칸 목록, cells50.json·yw_new.json에서 값)을 합친다.
두 곳에 함께 있는 칸은 같은 값이라 한 번만 넣는다. 100m 칸은 50m 칸 4개를 더해 만든다(계산).
용원 시가지 나머지 100m 칸(yw100.json)은 상세분석을 100m 칸으로 직접 돌려 받은 값이고, 50m 칸 4개가 다 있는 자리는 받지 않았다.
'정보가 부족하여 분석이 어렵다'고 답한 5칸은 빠져 있다. 꼭짓점은 기존 칸 격자에 맞춰 계산한 값이다(오차 수 cm).
같은 시가지를 50m로 나눈 나머지 칸(yw50.json, 419칸)도 직접 받았다. 분석을 거부한 33칸(부산 경계·드림빌딩 북쪽 일부)은 빠져 있다.
100m 칸은 직접 받은 값(yw100.json)이 있으면 그것을 쓰고, 없을 때만 50m 칸 4개를 더한다.

usage: python tools/build_flow.py [원본 자료 폴더]
"""
import json, sys
from pathlib import Path
import dataio

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else dataio.ROOT / 'flow' / '자료'


def load(name):
    return json.loads((SRC / name).read_text(encoding='utf-8'))


def build():
    cells50 = load('cells50.json')
    plan = load('ywplan.json')
    have = {(c['dx'], c['dy']): c for c in cells50 + load('yw_new.json')}
    yw_cells = [have[tuple(p)] for p in plan['plan']]
    yw = {(c['dx'], c['dy']) for c in yw_cells}
    road = plan['roadTM']   # 용원로 중심선(드림빌딩 기준 동쪽·북쪽 m)

    def road_y(x):
        for (x0, y0), (x1, y1) in zip(road, road[1:]):
            if x0 <= x <= x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return road[0][1] if x < road[0][0] else road[-1][1]

    def label(dx, dy):
        s = f"드림빌딩 {'북' if dy > 0 else '남'}{abs(dy)}m·{'동' if dx > 0 else '서'}{abs(dx)}m"
        if (dx, dy) in yw:
            east = round((dx - road[0][0]) / 10) * 10
            side = dy - road_y(dx)
            s += f" / 안골로 교차로에서 동쪽 {east}m · 용원로 {'북' if side > 0 else '남'}쪽 {abs(round(side / 5) * 5)}m"
        return s

    by = {(c['dx'], c['dy']): c for c in cells50 + yw_cells + load('yw50.json')}
    yw100 = load('yw100.json')
    direct = {(c['dx'], c['dy']) for c in yw100}   # 100m로 직접 받은 칸은 50m 4개의 합 대신 그 값을 쓴다
    c100 = []
    for (dx, dy) in by:
        if (dx - 25) % 100 or (dy - 25) % 100 or (dx + 25, dy + 25) in direct:
            continue   # (dx, dy)가 100m 칸의 남서쪽 50m 칸일 때만
        kids = [by.get(k) for k in [(dx, dy), (dx + 50, dy), (dx + 50, dy + 50), (dx, dy + 50)]]
        if not all(kids):
            continue
        sw, se, ne, nw = kids
        c100.append({'l': label(dx + 25, dy + 25),
                     't': [sum(k['time'][i] for k in kids) for i in range(6)],
                     'd': [sum(k['day'][i] for k in kids) for i in range(7)],
                     'p': [sw['poly'][0], se['poly'][1], ne['poly'][2], nw['poly'][3]]})
    c100 += [{'l': label(c['dx'], c['dy']), 't': c['time'], 'd': c['day'], 'p': c['poly']} for c in yw100]
    c50 = [{'l': label(dx, dy), 't': c['time'], 'd': c['day'], 'p': c['poly']} for (dx, dy), c in by.items()]
    for c in c50 + c100:
        c['p'] = [[round(a, 6), round(b, 6)] for a, b in c['p']]
    return {'src': '소상공인365 상세분석, 2026년 9월, 유동인구 SKT 추정', 'c50': c50, 'c100': c100}


if __name__ == '__main__':
    out = build()
    (dataio.ROOT / 'flow.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    dataio.write_version()
    print('flow.json', len(out['c50']), '50m 칸,', len(out['c100']), '100m 칸')
