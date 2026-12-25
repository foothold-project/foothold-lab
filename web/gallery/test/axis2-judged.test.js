/* 축 2 의 합격 표시. 브라우저 없이 돈다: node test/axis2-judged.test.js */
'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const GAL = path.resolve(__dirname, '..');
global.document = { currentScript: null };
eval(fs.readFileSync(path.join(GAL, 'gallery.js'), 'utf8').replace("'use strict';", '') + '; global.G = G;');

/* 합격선이 없는 판 (v2) 은 아무것도 안 그린다. */
assert.strictEqual(G.judgedCell({ judged: false, envs: 64 }), null);

const ok = G.judgedCell({ judged: true, pass: true, fail_reasons: [], alive_at_end: 64, envs: 64,
                          filmed: { fell_at_s: null, speed_ratio: 0.98 } });
assert.deepStrictEqual(ok, { pass: true, verdict: '합격', lines: ['끝까지 선 수 64 / 64', '찍은 한 대: 속도 비 0.98'] });

const bad = G.judgedCell({ judged: true, pass: false, fail_reasons: ['넘어짐', '앞뒤 속도'], alive_at_end: 50, envs: 64,
                           filmed: { fell_at_s: 0, speed_ratio: null } });
assert.strictEqual(bad.verdict, '불합격 · 넘어짐 · 앞뒤 속도');
assert.deepStrictEqual(bad.lines, ['끝까지 선 수 50 / 64', '찍은 한 대: 0.00 초에 넘어져 다시 시작']);

const page = fs.readFileSync(path.join(GAL, 'axis2', 'index.html'), 'utf8');
assert(page.indexOf('G.judgedCell(') >= 0, '화면이 judgedCell 을 부른다');
console.log('axis2-judged 통과');
