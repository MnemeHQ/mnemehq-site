// Unit tests for site/tools/governance-roi-calculator/roi-calc-v2.js.
// Run: node --test tests/tools/   (Node 18+; no dependencies)
// CI runs them through scripts/test_governance_roi_calc.py (pytest -q scripts).
'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.resolve(__dirname, '..', '..');
const PAGE_DIR = path.join(ROOT, 'site', 'tools', 'governance-roi-calculator');
const calc = require(path.join(PAGE_DIR, 'roi-calc-v2.js'));

const near = (actual, expected, msg) =>
  assert.ok(Math.abs(actual - expected) < 1e-6, `${msg || ''} expected ${expected}, got ${actual}`);

function inputs(overrides) {
  return Object.assign({}, calc.DEFAULTS, overrides || {});
}

// Reviewer's worked example: 4 h upkeep, two 30-minute false blocks, c = 50%,
// t_late 1.5 h, hook agents (t_hook = 0). Break-even is 5 h / 0.75 h = 6.67, so 7.
const REVIEWER = inputs({ upkeepHours: 4, falseBlocks: 2, falseBlockMinutes: 30, coverage: 50,
  lateHours: 1.5, agents: 'hook', caughtToday: 'review', setupHours: 0, toolingCost: 0, agentSpend: 0 });

test('reviewer example: break-even is about 7 violations a month', () => {
  const r = calc.compute(REVIEWER);
  assert.equal(r.ok, true);
  near(r.costHoursMonth, 5, 'cost hours');
  near(r.perCatchHours, 1.5, 'per catch');
  near(r.breakEven.ongoingExact, 5 / 0.75, 'ongoing exact');
  assert.equal(r.breakEven.ongoing, 7);
  assert.equal(r.breakEven.firstYear, 7, 'no setup: first-year threshold equals ongoing');
  assert.equal(r.breakEven.status, 'ok');
});

test('example defaults: formulas match the documented model', () => {
  const r = calc.compute(calc.DEFAULTS);
  // V 10, c 50%, t_late 1.5, hook: saved 7.5 h; cost 4 + 2 x 0.5 = 5 h; net 2.5 h.
  near(r.savedHoursMonth, 7.5);
  near(r.costHoursMonth, 5);
  near(r.netHoursMonth, 2.5);
  near(r.netMonth, 200);           // 2.5 h x $80
  near(r.annualNet, 2400);
  near(r.firstYear, 2400 - 40 * 80); // -800: negative stays visible
  assert.ok(r.firstYear < 0);
  // First-year threshold: (12 x 5 x 80 + 40 x 80) / (12 x 0.5 x 1.5 x 80) = 8000 / 720 = 11.1 -> 12.
  near(r.breakEven.firstYearExact, 8000 / 720);
  assert.equal(r.breakEven.firstYear, 12);
  assert.equal(r.breakEven.ongoing, 7);
  assert.equal(r.position, 'short');
  near(r.paybackMonths, 3200 / 200);
  assert.ok(r.flags.includes('below_break_even'));
});

test('ongoing threshold reduces to cost_h / (c x (t_late - t_hook)) without tooling or agent spend', () => {
  const r = calc.compute(inputs({ setupHours: 100 }));
  near(r.breakEven.ongoingExact, r.costHoursMonth / (0.5 * 1.5));
});

test('coverage 0 gives "no case at these inputs", not a division by zero', () => {
  const r = calc.compute(inputs({ coverage: 0 }));
  assert.equal(r.ok, true);
  assert.equal(r.breakEven.status, 'no_case');
  assert.equal(r.breakEven.reason, 'no_coverage');
  assert.equal(r.breakEven.firstYear, undefined);
  assert.equal(calc.headline(r), 'No case at these inputs.');
  near(r.savedHoursMonth, 0);
  assert.ok(Number.isFinite(r.netMonth) && r.netMonth < 0, 'upkeep cost stays visible');
  assert.ok(r.flags.includes('no_coverage'));
});

test('t_late equal to t_hook gives no case (CI-only agents, caught today by an existing CI check)', () => {
  const r = calc.compute(inputs({ agents: 'ci', caughtToday: 'ci' }));
  assert.equal(r.breakEven.status, 'no_case');
  assert.equal(r.breakEven.reason, 'no_saving_per_catch');
  assert.equal(r.ciMayBeEnough, true);
  assert.ok(r.flags.includes('ci_check_exists'));
  assert.ok(r.flags.includes('ci_only_agents'));
  near(r.perCatchHours, 0);
});

test('t_late below t_hook gives no case and a visible negative net', () => {
  const r = calc.compute(inputs({ agents: 'ci', lateHours: 0.1, ciHours: 0.5 }));
  assert.equal(r.breakEven.status, 'no_case');
  assert.ok(r.savedHoursMonth < 0);
  assert.ok(r.netMonth < 0);
  assert.ok(r.firstYear < 0);
});

test('existing CI check with hook agents: saving per catch drops to the CI round trip', () => {
  const r = calc.compute(inputs({ caughtToday: 'ci', ciHours: 0.25 }));
  near(r.tNow, 0.25);
  near(r.tHook, 0);
  near(r.perCatchHours, 0.25);
  assert.equal(r.ciMayBeEnough, true);
  assert.equal(r.breakEven.status, 'ok');
  // ongoing: 5 / (0.5 x 0.25) = 40
  assert.equal(r.breakEven.ongoing, 40);
});

test('CI-only agents caught today in review: saving is review time minus the CI round trip', () => {
  const r = calc.compute(inputs({ agents: 'ci', lateHours: 1.5, ciHours: 0.25 }));
  near(r.perCatchHours, 1.25);
  assert.ok(r.flags.includes('ci_only_agents'));
});

test('upkeep larger than savings keeps a negative net visible', () => {
  const r = calc.compute(inputs({ violations: 2, upkeepHours: 10 }));
  assert.ok(r.netHoursMonth < 0);
  assert.ok(r.netMonth < 0);
  assert.ok(r.annualNet < 0);
  assert.equal(r.paybackMonths, null, 'no payback when the monthly net is negative');
  assert.ok(r.flags.includes('upkeep_exceeds_savings'));
});

test('setup cost is charged in the first year only', () => {
  const a = calc.compute(inputs({ setupHours: 0 }));
  const b = calc.compute(inputs({ setupHours: 50 }));
  near(a.annualNet, b.annualNet);
  near(a.firstYear - b.firstYear, 50 * 80);
  assert.ok(b.breakEven.firstYear > a.breakEven.firstYear);
  assert.equal(a.paybackMonths, null, 'no setup, nothing to pay back');
});

test('zero improvement (no violations) keeps costs visible and never shows infinite ROI', () => {
  const r = calc.compute(inputs({ violations: 0 }));
  near(r.savedHoursMonth, 0);
  assert.ok(r.netMonth < 0);
  assert.equal(r.position, 'short');
  for (const v of [r.netMonth, r.annualNet, r.firstYear, r.breakEven.firstYearExact]) {
    assert.ok(Number.isFinite(v));
  }
});

test('no cost at all: threshold is 0 and stated as such', () => {
  const r = calc.compute(inputs({ upkeepHours: 0, falseBlocks: 0, setupHours: 0, toolingCost: 0 }));
  assert.equal(r.breakEven.status, 'zero_cost');
  assert.equal(r.breakEven.firstYear, 0);
  assert.match(calc.headline(r), /every violation Mneme stops counts as a gain/);
});

test('infeasible break-even: no number of violations covers the cost', () => {
  const r = calc.compute(inputs({ caughtToday: 'ci', agents: 'ci', toolingCost: 5000 }));
  assert.equal(r.breakEven.status, 'no_case');
  assert.ok(r.flags.includes('below_break_even'));
  assert.equal(r.position, null);
});

test('agent spend counts only for hook agents and lowers the threshold', () => {
  const base = calc.compute(inputs());
  const hook = calc.compute(inputs({ agentSpend: 20 }));
  near(hook.agentSavingMonth, 10 * 0.5 * 20);
  near(hook.netMonth - base.netMonth, 100);
  assert.ok(hook.breakEven.firstYearExact < base.breakEven.firstYearExact);
  const ci = calc.compute(inputs({ agentSpend: 20, agents: 'ci' }));
  near(ci.agentSavingMonth, 0);
});

test('tooling cost is annual and raises both thresholds', () => {
  const base = calc.compute(inputs());
  const t = calc.compute(inputs({ toolingCost: 1200 }));
  near(base.annualNet - t.annualNet, 1200);
  near(base.firstYear - t.firstYear, 1200);
  assert.ok(t.breakEven.ongoingExact > base.breakEven.ongoingExact);
});

test('sensitivity: V at half and double, coverage at 25/50/75%', () => {
  const r = calc.compute(calc.DEFAULTS);
  assert.deepEqual(r.sensitivity.volume.map((x) => x.violations), [5, 10, 20]);
  near(r.sensitivity.volume[1].netMonth, r.netMonth);
  assert.deepEqual(r.sensitivity.coverage.map((x) => x.coverage), [25, 50, 75]);
  assert.equal(r.sensitivity.coverage[1].breakEven.firstYear, r.breakEven.firstYear);
  assert.ok(r.sensitivity.coverage[0].breakEven.firstYear > r.sensitivity.coverage[2].breakEven.firstYear);
});

test('validation: blanks, negatives, non-numbers, coverage over 100, zero hourly cost', () => {
  const v = calc.validate(inputs({ violations: '', lateHours: -1, coverage: 120, hourlyCost: 0,
    setupHours: 'abc', caughtToday: 'nowhere' }));
  assert.equal(v.ok, false);
  const fields = v.errors.map((e) => e.field).sort();
  assert.deepEqual(fields, ['caughtToday', 'coverage', 'hourlyCost', 'lateHours', 'setupHours', 'violations']);
  const r = calc.compute({ violations: 'x' });
  assert.equal(r.ok, false);
});

test('validation: optional money fields may be blank and default to 0; strings parse', () => {
  const v = calc.validate(inputs({ agentSpend: '', toolingCost: '  ', hourlyCost: '$1,200', violations: '12.5' }));
  assert.equal(v.ok, true);
  assert.equal(v.inputs.agentSpend, 0);
  assert.equal(v.inputs.toolingCost, 0);
  assert.equal(v.inputs.hourlyCost, 1200);
  assert.equal(v.inputs.violations, 12.5);
});

test('isDefault detects changed inputs', () => {
  assert.equal(calc.isDefault(calc.DEFAULTS), true);
  assert.equal(calc.isDefault(inputs({ violations: 11 })), false);
  assert.equal(calc.isDefault(inputs({ violations: '10' })), true);
});

test('formatting: thousands separators, minus sign, no -0', () => {
  assert.equal(calc.formatMoney(-800), '−$800');
  assert.equal(calc.formatMoney(12345.6), '$12,346');
  assert.equal(calc.formatMoney(-0.2), '$0');
  assert.equal(calc.formatNumber(2.5), '2.5');
  assert.equal(calc.formatNumber(7.0), '7');
  assert.equal(calc.formatNumber(-0.04), '0');
  assert.equal(calc.formatNumber(16000), '16,000');
  assert.equal(calc.formatNumber(0.25, 2), '0.25');
});

test('peek summary covers ok, no-case and zero-cost results', () => {
  assert.equal(calc.peekText(calc.compute(calc.DEFAULTS)),
    'At least 12 violations a month in the first year (about 6 stopped at 50% coverage), 7 once setup is paid. Your estimate: 10. First-year net: −$800.');
  assert.match(calc.peekText(calc.compute(inputs({ coverage: 0 }))), /^No case at these inputs\./);
  assert.match(calc.peekText(calc.compute(inputs({ upkeepHours: 0, falseBlocks: 0, setupHours: 0 }))), /^No cost to cover/);
});

test('headline wording follows where violations are caught today', () => {
  assert.equal(calc.headline(calc.compute(REVIEWER)),
    'Mneme covers its setup and upkeep in the first year if your team has at least 7 of these violations a month. At your 50% coverage, it would stop about 4 of them before they reach review.');
  // The threshold is in the unit of the input (violations that happen); the stopped share is stated separately.
  assert.match(calc.headline(calc.compute(inputs({ coverage: 25 }))), /at least 23 of these violations a month\. At your 25% coverage, it would stop about 6 of them/);
  assert.match(calc.headline(calc.compute(inputs({ caughtToday: 'ci' }))), /earlier than your existing CI check does\.$/);
  assert.match(calc.headline(calc.compute(inputs({ caughtToday: 'later' }))), /before they reach the main branch\.$/);
});

test('business case: full assumptions table and the next step, no input-free gaps', () => {
  const text = calc.businessCase(calc.compute(calc.DEFAULTS), 'https://mnemehq.com/tools/governance-roi-calculator/');
  assert.match(text, /\| Violations a month of the decisions we would encode \(V\) \| 10 \|/);
  assert.match(text, /\| Fully loaded hourly cost \| \$80 \|/);
  assert.match(text, /An Architecture Audit can show/);
  assert.doesNotMatch(text, /measured/i);
  assert.match(text, /capacity, not cash/);
  assert.match(text, /First-year net, including setup: −\$800/);
  assert.doesNotMatch(text, /NaN|Infinity|undefined/);
  const noCase = calc.businessCase(calc.compute(inputs({ coverage: 0 })));
  assert.match(noCase, /No case at these inputs/);
  assert.doesNotMatch(noCase, /NaN|Infinity|undefined/);
  assert.equal(calc.businessCase({ ok: false }), '');
});

test('page: pre-rendered example results match the module (no layout shift, no-JS view)', () => {
  const html = fs.readFileSync(path.join(PAGE_DIR, 'index.html'), 'utf8');
  const r = calc.compute(calc.DEFAULTS);
  const grab = (id) => {
    const m = html.match(new RegExp('id="' + id + '"[^>]*>([^<]*)<'));
    assert.ok(m, 'missing #' + id);
    return m[1].replace(/&minus;/g, '−').replace(/&amp;/g, '&');
  };
  assert.equal(grab('out-headline'), calc.headline(r));
  assert.equal(grab('out-ongoing'), r.breakEven.ongoing + ' violations');
  assert.equal(grab('out-position'), calc.positionText(r));
  assert.equal(grab('peek-text'), calc.peekText(r));
  assert.equal(grab('out-saved'), calc.formatNumber(r.savedHoursMonth));
  assert.equal(grab('out-cost'), calc.formatNumber(r.costHoursMonth));
  assert.equal(grab('out-net-month'), calc.formatMoney(r.netMonth));
  assert.equal(grab('out-annual'), calc.formatMoney(r.annualNet));
  assert.equal(grab('out-payback'), String(Math.ceil(r.paybackMonths)));
  assert.equal(grab('out-net-hours'), calc.formatNumber(r.netHoursMonth));
  assert.equal(grab('out-first-year'), calc.formatMoney(r.firstYear));
  for (const [key, value] of Object.entries(calc.DEFAULTS)) {
    if (typeof value === 'number') {
      assert.match(html, new RegExp('id="in-' + key + '"[^>]*value="' + value + '"'), 'default for ' + key);
    }
  }
  assert.doesNotMatch(html, /2[05]\s?(?:-|–|to)\s?30\s?%/, 'proposed 20-30% / 25-30% targets must not appear');
});
