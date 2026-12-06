const test = require('node:test');
const assert = require('node:assert/strict');
const F = require('../flow.js');

// 시간대 6칸(05~09, 09~12, 12~14, 14~18, 18~23, 23~05시) 인원 합 2400명, 요일별 하루 인원 7칸
const C = { t: [400, 300, 200, 800, 500, 200], d: [2000, 2100, 2200, 2300, 2400, 3500, 2300],
  p: [[35.10, 128.80], [35.10, 128.81], [35.11, 128.81], [35.11, 128.80]] };

test('모든 요일 평균 · 하루 전체: 하루 인원 ÷ 24', () => {
  assert.equal(F.val(C, 0, 0), 100);
});

test('모든 요일 평균 · 시간대: 그 시간대 인원 ÷ 시간대 길이', () => {
  assert.equal(F.val(C, 0, 4), 200);   // 14~18시 800명 ÷ 4시간
});

test('요일 · 하루 전체: 그 요일 하루 인원 ÷ 24', () => {
  assert.equal(F.val(C, 6, 0), 3500 / 24);   // 토요일
});

test('요일 · 시간대: 그 요일 하루 인원 × 시간대 비율 ÷ 시간대 길이 (추정)', () => {
  assert.equal(F.val(C, 6, 4), 3500 * (800 / 2400) / 4);
  assert.equal(F.isEst(6, 4), true);
  assert.equal(F.isEst(0, 4), false);
  assert.equal(F.isEst(6, 0), false);
});

test('인원이 0인 칸은 0명', () => {
  const z = { t: [0, 0, 0, 0, 0, 0], d: [0, 0, 0, 0, 0, 0, 0] };
  assert.equal(F.val(z, 3, 2), 0);
});

test('색 구간: 6개 경계가 커지는 순서이고 1 이상이며, 값에 맞는 색을 고른다', () => {
  const th = F.thresholds([C, { t: [40, 30, 20, 80, 50, 20], d: [200, 210, 220, 230, 240, 350, 230] }]);
  assert.equal(th.length, 6);
  th.forEach((v, i) => { assert.ok(v >= 1); if (i) assert.ok(v >= th[i - 1]); });
  assert.equal(F.color(0, th), F.STEPS[0]);
  assert.equal(F.color(1e9, th), F.STEPS[6]);
});

test('지도 위 한 점이 어느 칸 안인지 찾는다', () => {
  assert.equal(F.hit([C], 35.105, 128.805), C);
  assert.equal(F.hit([C], 35.12, 128.805), null);
});

// 나이스 칸 하나: 드림빌딩 위
const PT = [0, 'x', 35.101287, 128.809933, [[5, 5], [5, 5], [10, 10], [10, 10], [15, 25]],
  [10, 20, 10, 20, 10, 10, 20], [10, 10, 10, 10, 20, 20, 20], [1, 1000]];

test('나이스 보기: 시간당·요일·연령 인원과 비율 계산', () => {
  const c = { v: 1200, t: [10, 20, 10, 20, 10, 10, 20], d: [10, 10, 10, 10, 20, 20, 20], a: [[5, 5], [5, 5], [10, 10], [10, 10], [15, 25]] };
  const V = k => F.NICE_VIEWS.findIndex(v => v.k === k);
  assert.equal(F.NICE_VIEWS[V('하루 평균 인원')].f(c), 1200);
  assert.equal(F.NICE_VIEWS[V('09~12시')].f(c), 1200 * .2 / 3);
  assert.equal(F.NICE_VIEWS[V('24~06시')].f(c), 1200 * .2 / 6);   // 6시간짜리 구간
  assert.equal(F.NICE_VIEWS[V('토요일')].f(c), 1200 * 7 * .2);
  assert.equal(F.NICE_VIEWS[V('60대 이상')].f(c), 480);
  assert.equal(F.NICE_VIEWS[V('60대 이상 비율')].f(c), 40);
  assert.equal(F.NICE_VIEWS[V('여성 비율')].f(c), 55);
  assert.equal(F.niceText(V('여성 비율'), 55), '55.0%');
  assert.equal(F.niceText(V('하루 평균 인원'), 1234.4), '1,234명');
});

test('나이스 색: 경계 6개, 낮은 값은 가장 옅은 주황, 높은 값은 가장 진한 주황', () => {
  const cs = Array.from({ length: 20 }, (_, i) => ({ v: (i + 1) * 100 }));
  const th = F.niceThresholds(cs, 0);
  assert.equal(th.length, 6);
  th.forEach((v, i) => { if (i) assert.ok(v >= th[i - 1]); });
  assert.equal(F.niceColor(0, th), F.NICE_STEPS[0]);
  assert.equal(F.niceColor(1e9, th), F.NICE_STEPS[6]);
});

test('나이스 길 선: 구간 하나가 선 하나, 값은 나이스 값 그대로, 점 하나뿐인 구간은 뺀다', () => {
  const ls = F.niceLinks([[1000, [0, 0, 150, 0]], [700, [0, 0, 0, 100, 50, 100]], [300, [10, 10]]], [PT]);
  assert.equal(ls.length, 2);
  assert.equal(ls[0].v, 1000);
  assert.ok(ls[0].l.includes('150m 구간'), ls[0].l);
  assert.deepEqual(ls[0].g[0], [35.101287, 128.809933]);
  assert.deepEqual(ls[0].t, PT[5]);
});

test('나이스 길 선 비율: 받은 칸 안이면 그 칸 비율 그대로(추정 아님), 칸 밖이면 섞은 추정', () => {
  // 드림빌딩 칸(PT)과 동쪽 100m 칸. 비율이 서로 다르다
  const P2 = [1, 'y', 35.101287, 128.809933 + 100 * (128.810481 - 128.809933) / 50, PT[4], [30, 10, 10, 10, 10, 10, 20], PT[6], [1, 1]];
  const ls = F.niceLinks([[500, [-10, 5, 10, 5]], [500, [90, 5, 110, 5]], [500, [40, 5, 60, 5]]], [PT, P2]);
  assert.deepEqual([ls[0].t, ls[0].e], [PT[5], false]);
  assert.deepEqual([ls[1].t, ls[1].e], [P2[5], false]);
  assert.equal(ls[2].e, true);   // 두 칸 사이(50m)는 어느 칸에도 들지 않는다
  assert.ok(ls[2].t[0] > PT[5][0] && ls[2].t[0] < P2[5][0]);
});

test('나이스 길 선: 지역 기준점과 이름을 주면 그 기준으로 좌표와 이름을 만든다', () => {
  const o = [35.1553, 128.6973], P3 = [2, 'z', 35.1553, 128.6973, PT[4], [30, 10, 10, 10, 10, 10, 20], PT[6], [1, 1]];
  const ls = F.niceLinks([[800, [0, 0, 0, 100]]], [P3], o, '해원로');
  assert.deepEqual(ls[0].g[0], o);
  assert.ok(ls[0].l.startsWith('해원로 북50m'), ls[0].l);
  assert.deepEqual([ls[0].t, ls[0].e], [P3[5], true]);   // 가운데(북50m)는 기준점 칸(±25m) 밖이라 추정
  assert.deepEqual(F.niceLinks([[800, [0, 0, 0, 10]]], [P3], o, '해원로')[0].t, P3[5]);
});

test('가까운 길 찾기: 15m 안이면 그 길, 멀면 null', () => {
  const ls = F.niceLinks([[1000, [0, 0, 150, 0]], [700, [0, 100, 150, 100]]], [PT]);
  const at = (x, y) => [35.101287 + y * (35.10173 - 35.101287) / 50, 128.809933 + x * (128.810481 - 128.809933) / 50];
  assert.equal(F.nearLink(ls, ...at(70, 8)).v, 1000);
  assert.equal(F.nearLink(ls, ...at(70, 95)).v, 700);
  assert.equal(F.nearLink(ls, ...at(70, 50)), null);
});
