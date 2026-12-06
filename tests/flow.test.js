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
