/* Deterministic regression tests for the planner's dish allocation.
 *
 * The case that mattered: a dish tagged both فطار and عشاء was taken by an early breakfast slot and
 * left a later dinner slot with nothing, even though a complete assignment existed. Filling slot by
 * slot fails there; the allocator must not.
 *
 *   node tools/test_plan_allocate.js
 */
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const allocate = require(path.join(ROOT, 'assets/plan-allocate.js'));

let failures = 0;
function check(name, got, want) {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? 'PASS ' : 'FAIL ') + name + (ok ? '' : '  got ' + JSON.stringify(got) + ' want ' + JSON.stringify(want)));
  if (!ok) failures++;
}

check('shared dish goes to the slot that needs it',
  allocate([{ meal: 'فطار' }, { meal: 'عشاء' }], { 'فطار': ['A', 'B'], 'عشاء': ['A'] }, {}),
  ['B', 'A']);

check('shared dish, dinner slot first',
  allocate([{ meal: 'عشاء' }, { meal: 'فطار' }], { 'فطار': ['A', 'B'], 'عشاء': ['A'] }, {}),
  ['A', 'B']);

check('exhausted pool leaves a blank',
  allocate([{ meal: 'فطار' }, { meal: 'فطار' }], { 'فطار': ['A'] }, {}),
  ['A', null]);

check('saved dish is never picked',
  allocate([{ meal: 'فطار' }], { 'فطار': ['A'] }, { A: 1 }),
  [null]);

const noRepeat = allocate(
  [{ meal: 'فطار' }, { meal: 'فطار' }, { meal: 'فطار' }],
  { 'فطار': ['A', 'B', 'C'] }, {});
check('no repeats', new Set(noRepeat).size, 3);
check('every slot got a dish', noRepeat.filter(Boolean).length, 3);

const data = fs.readFileSync(path.join(ROOT, 'assets/data.js'), 'utf8');
const start = data.indexOf('[', data.indexOf('window.RECIPES'));
const recipes = JSON.parse(data.slice(start, data.indexOf('];', start) + 1));
const pool = tag => recipes.filter(r => (r.tags || []).indexOf(tag) > -1).map(r => r.t);
const pools = { 'فطار': pool('فطار'), 'غدا': pool('غدا'), 'عشا': pool('عشاء').concat(pool('عشا')) };
const slots = [];
['فطار', 'غدا', 'عشا'].forEach(meal => { for (let i = 0; i < 7; i++) slots.push({ meal }); });
const picks = allocate(slots, pools, {});
check('real catalogue fills all 21 slots', picks.filter(Boolean).length, 21);
check('real catalogue uses 21 distinct dishes', new Set(picks.filter(Boolean)).size, 21);
check('every pick belongs to its slot meal pool',
  slots.every((s, i) => !picks[i] || pools[s.meal].indexOf(picks[i]) > -1), true);
const saved = picks.slice(0, 5);
const used = {}; saved.forEach(t => { used[t] = 1; });
const picks2 = allocate(slots.slice(5), pools, used);
check('five saved dishes are excluded and the rest still fill', picks2.filter(Boolean).length, 16);
check('no saved dish reappears', picks2.filter(t => t && used[t]).length, 0);


// 7. the allocator stays deterministic for the same input; variety comes from the shuffled
//    candidate order the page passes in, which must still fill completely
check('allocator is deterministic for the same input', allocate(slots, pools, {}), allocate(slots, pools, {}));
const shuffledPools = {};
Object.keys(pools).forEach(k => { shuffledPools[k] = pools[k].slice().reverse(); });
const reversed = allocate(slots, shuffledPools, {});
check('reversed candidate order still fills all 21 slots', reversed.filter(Boolean).length, 21);
check('reversed candidate order still respects the meal pools',
  slots.every((s, i) => !reversed[i] || pools[s.meal].indexOf(reversed[i]) > -1), true);

console.log(failures ? 'plan-allocate: FAIL (' + failures + ')' : 'plan-allocate: PASS');
process.exit(failures ? 1 : 0);
