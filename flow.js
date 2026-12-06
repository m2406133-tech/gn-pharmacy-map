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

  /* 나이스비즈맵(주황). 비공개 저장소 gn-pharmacy-memo의 두 파일로 만든다(2026년 10월).
     - nice_road.json links: 길 구간마다 [하루 평균 인원, [dx, dy, ...]] (지역 기준점 o, 없으면 드림빌딩 기준 동·북 m, 꺾이는 점만)
     길 선(niceLinks)은 길 점을 값이 바뀌는 곳마다 끊은 구간이다. 길 점 값은 그 점이 든 나이스 칸(약 50m)의 하루 인원과 같다(440구간 중 427 일치).
     - nice.json p: 상세 조회한 나이스 칸(약 50m) [cellId, 이름, 위도, 경도, 연령 20·30·40·50·60+ [남%, 여%], 시간대 7칸 %, 월~일 %, 5~10월 일평균]
     구간이 받은 칸 안에 있으면 그 칸 비율을 그대로 쓰고, 밖이면 칸 비율을 거리 제곱 역수로 섞은 추정이다(mix) */
  const NICE_O = [35.101287, 128.809933], NICE_LAT = (35.10173 - 35.101287) / 50, NICE_LNG = (128.810481 - 128.809933) / 50;
  const NICE_STEPS = ['#ffe8cc', '#ffd09b', '#ffb366', '#ff922b', '#f76707', '#d9480f', '#a33a07'];
  const NT = ['06~09시', '09~12시', '12~15시', '15~18시', '18~21시', '21~24시', '24~06시'], NTH = [3, 3, 3, 3, 3, 3, 6];
  const NA = ['20대', '30대', '40대', '50대', '60대 이상'], ND = ['월', '화', '수', '목', '금', '토', '일'];
  // 보기: g = 묶음(고르기 상자의 optgroup), k = 이름, u = 단위, f = 칸 값
  const NICE_VIEWS = [{ g: '하루', k: '하루 평균 인원', u: '명', f: c => c.v }]
    .concat(NT.map((k, i) => ({ g: '시간대 (시간당 인원)', k, u: '명', f: c => c.v * c.t[i] / 100 / NTH[i] })))
    .concat(ND.map((k, i) => ({ g: '요일 (그 요일 하루 인원)', k: k + '요일', u: '명', f: c => c.v * 7 * c.d[i] / 100 })))
    .concat(NA.map((k, i) => ({ g: '연령별 인원 (하루, 20세 이상)', k, u: '명', f: c => c.v * (c.a[i][0] + c.a[i][1]) / 100 })))
    .concat(NA.map((k, i) => ({ g: '연령 비율 (20세 이상 중)', k: k + ' 비율', u: '%', f: c => c.a[i][0] + c.a[i][1] })))
    .concat([{ g: '성별 비율', k: '여성 비율', u: '%', f: c => c.a.reduce((s, x) => s + x[1], 0) },
      { g: '성별 비율', k: '남성 비율', u: '%', f: c => c.a.reduce((s, x) => s + x[0], 0) }]);

  // 길 구간 꺾이는 점들을 10m 간격 점으로 다시 채운다(곧은 구간은 양 끝 점만 저장돼 있다)
  function dense(s, gap = 10) {
    const out = [[s[0], s[1]]];
    for (let i = 2; i < s.length; i += 2) {
      const ax = s[i - 2], ay = s[i - 1], bx = s[i], by = s[i + 1], n = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / gap));
      for (let k = 1; k <= n; k++) out.push([ax + (bx - ax) * k / n, ay + (by - ay) * k / n]);
    }
    return out;
  }
  // 받은 나이스 칸(약 50m)의 비율. 자리가 어느 칸 안에 들면 그 칸 값을 그대로 쓰고(e: false),
  // 받은 칸 밖이면 칸 비율을 거리 제곱 역수로 섞는다(e: true, 추정)
  const sites = (pts, o) => pts.map(p => ({ x: (p[3] - o[1]) / NICE_LNG, y: (p[2] - o[0]) / NICE_LAT, a: p[4], t: p[5], d: p[6] }));
  function mix(S, x, y) {
    const own = S.find(q => Math.abs(q.x - x) <= 25 && Math.abs(q.y - y) <= 25.5);
    if (own) return { t: own.t, d: own.d, a: own.a, e: false };
    let W = 0; const t = Array(7).fill(0), d = Array(7).fill(0), a = NA.map(() => [0, 0]);
    for (const q of S) { const w = 1 / Math.max(25 * 25, (q.x - x) ** 2 + (q.y - y) ** 2); W += w;
      q.t.forEach((v, i) => t[i] += w * v); q.d.forEach((v, i) => d[i] += w * v); q.a.forEach(([m, f], i) => { a[i][0] += w * m; a[i][1] += w * f; }); }
    const r = v => +(v / W).toFixed(2);
    return { t: t.map(r), d: d.map(r), a: a.map(([m, f]) => [r(m), r(f)]), e: true };
  }
  const ll = (o, x, y) => [+(o[0] + y * NICE_LAT).toFixed(6), +(o[1] + x * NICE_LNG).toFixed(6)];
  const where = (name, x, y) => `${name} ${y >= 0 ? '북' : '남'}${Math.abs(Math.round(y))}m·${x >= 0 ? '동' : '서'}${Math.abs(Math.round(x))}m`;

  /* 나이스 원래 해상도: 길 구간 하나가 선 하나다. v = 그 구간 하루 인원(나이스 값 그대로), 비율은 구간 가운데 자리의 섞은 값.
     o·name은 그 지역 기준점(dx·dy의 0)과 이름이다. 지역 파일에 없으면 드림빌딩이다 */
  function niceLinks(links, pts, o = NICE_O, name = '드림빌딩') {
    const S = sites(pts, o);
    return links.filter(([, s]) => s.length >= 4).map(([n, s]) => {
      const q = dense(s), [x, y] = q[Math.floor(q.length / 2)];
      let len = 0; for (let i = 1; i < q.length; i++) len += Math.hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]);
      return { l: `${where(name, x, y)} 길 (${Math.round(len)}m 구간)`, v: n, ...mix(S, x, y), g: q.filter((_, i) => i === 0 || i === q.length - 1 || i % 2 === 0).map(([a, b]) => ll(o, a, b)) };
    });
  }
  // 점(위도, 경도)에서 maxM 미터 안의 가장 가까운 길. 없으면 null
  function nearLink(lines, lat, lng, maxM = 15) {
    const x = (lng - NICE_O[1]) / NICE_LNG, y = (lat - NICE_O[0]) / NICE_LAT;
    let best = null, bd = maxM;
    for (const L of lines) for (let i = 1; i < L.g.length; i++) {
      const ax = (L.g[i - 1][1] - NICE_O[1]) / NICE_LNG, ay = (L.g[i - 1][0] - NICE_O[0]) / NICE_LAT;
      const bx = (L.g[i][1] - NICE_O[1]) / NICE_LNG, by = (L.g[i][0] - NICE_O[0]) / NICE_LAT, dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy;
      const t = l2 ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / l2)) : 0, d = Math.hypot(x - ax - t * dx, y - ay - t * dy);
      if (d < bd) { bd = d; best = L; }
    }
    return best;
  }

  // 고른 보기 값으로 6개 경계(분위수). 같은 값이 겹치면 경계도 겹친다
  function niceThresholds(cells, view) {
    const f = NICE_VIEWS[view].f, all = cells.map(f).sort((a, b) => a - b);
    return [.3, .5, .65, .78, .88, .95].map(q => all[Math.min(all.length - 1, Math.floor(q * all.length))]);
  }
  const niceColor = (v, th) => { let i = 0; while (i < th.length && v >= th[i]) i++; return NICE_STEPS[i]; };
  const niceText = (view, v) => NICE_VIEWS[view].u === '%' ? v.toFixed(1) + '%' : Math.round(v).toLocaleString() + '명';

  const Flow = { BANDS, DAYS, STEPS, val, isEst, thresholds, color, hit, NICE_STEPS, NICE_VIEWS, niceLinks, nearLink, niceThresholds, niceColor, niceText };
  if (typeof module === 'object' && module.exports) module.exports = Flow;
  else root.Flow = Flow;
})(this);
