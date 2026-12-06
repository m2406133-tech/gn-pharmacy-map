/* 유동인구 칸: 소상공인365 상세분석을 50m·100m 칸마다 따로 돌려 받은 유동인구(2026년 9월, SKT 추정)를
   요일·시간대별 시간당 인원으로 바꾸고 색 구간을 정한다. 관리자(편집 비밀번호로 연 탭)만 지도에 켤 수 있다.
   화면을 건드리지 않아 node로 시험한다(tests/flow.test.js). index.html은 <script src="flow.js">로 읽어 전역 Flow로 쓴다.
   칸 데이터는 flow.json(tools/build_flow.py): 칸마다 t(시간대 6칸 인원), d(월~일 하루 인원), p(꼭짓점 [위도, 경도])가 있다 */
(function (root) {
  const BANDS = [{ k: '하루 전체', h: 24 }, { k: '05~09시', h: 4 }, { k: '09~12시', h: 3 }, { k: '12~14시', h: 2 },
    { k: '14~18시', h: 4 }, { k: '18~23시', h: 5 }, { k: '23~05시', h: 6 }];
  const DAYS = ['모든 요일 평균', '월요일', '화요일', '수요일', '목요일', '금요일', '토요일', '일요일'];
  const STEPS = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'];

  // d: 0 = 모든 요일 평균, 1..7 = 월..일 / b: 0 = 하루 전체, 1..6 = 시간대.
  // 소상공인365는 요일별·시간대별 인원을 따로만 주므로, 둘을 함께 고르면 그 요일 하루 인원 × 그 칸의 시간대 비율로 추정한다
  function val(c, d, b) {
    const tot = c.t.reduce((a, x) => a + x, 0);
    const dayTot = d === 0 ? tot : c.d[d - 1];
    const share = b === 0 ? 1 : (tot ? c.t[b - 1] / tot : 0);
    return dayTot * share / BANDS[b].h;
  }
  const isEst = (d, b) => d > 0 && b > 0;

  // 모든 요일·시간대 값을 한 줄로 모아 분위수로 6개 경계를 정한다. 그래서 선택을 바꿔도 같은 색은 같은 인원이다
  function thresholds(cells) {
    const all = [];
    cells.forEach(c => { for (let d = 0; d < 8; d++) for (let b = 0; b < 7; b++) all.push(val(c, d, b)); });
    all.sort((a, b) => a - b);
    const q = p => all[Math.min(all.length - 1, Math.floor(p * all.length))];
    return [.3, .5, .65, .78, .88, .95].map(p => Math.max(1, Math.round(q(p))));
  }
  function color(v, th) { let i = 0; while (i < th.length && v >= th[i]) i++; return STEPS[i]; }

  // 점(위도, 경도)이 든 칸을 찾는다(반직선 교차 판정). 없으면 null
  function hit(cells, lat, lng) {
    for (const c of cells) {
      let inside = false;
      for (let i = 0, j = c.p.length - 1; i < c.p.length; j = i++) {
        const [yi, xi] = c.p[i], [yj, xj] = c.p[j];
        if ((yi > lat) !== (yj > lat) && lng < (xj - xi) * (lat - yi) / (yj - yi) + xi) inside = !inside;
      }
      if (inside) return c;
    }
    return null;
  }

  const Flow = { BANDS, DAYS, STEPS, val, isEst, thresholds, color, hit };
  if (typeof module === 'object' && module.exports) module.exports = Flow;
  else root.Flow = Flow;
})(this);
