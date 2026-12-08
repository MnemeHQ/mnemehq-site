/* Governance ROI calculator: pure calculation, no DOM, no network.
 *
 * Used by /tools/governance-roi-calculator/ in the browser (window.MnemeRoiCalc)
 * and by tests/tools/governance_roi_calc.test.js under Node (module.exports).
 * The model and every term are explained on the page, "How the estimate works".
 *
 *   t_now         = t_ci  if an existing CI check catches the violations today,
 *                   t_late otherwise (code review, or later after merge)
 *   t_hook        = 0     for agents with a Mneme pre-write hook,
 *                   t_ci  for agents that only Mneme's CI check reaches
 *   saved_h_month = V x c x (t_now - t_hook)
 *   cost_h_month  = upkeep_h + false_blocks x t_fb
 *   net_month_$   = (saved_h_month - cost_h_month) x rate + V x c x agent_$
 *                   (agent_$ counts only for hook agents: a CI catch still
 *                   sends the agent round another rework cycle)
 *   annual_$      = 12 x net_month_$ - tooling_$
 *   year_1_$      = annual_$ - setup_h x rate
 *   ongoing_V     = (12 x cost_h_month x rate + tooling_$)
 *                   / (12 x c x ((t_now - t_hook) x rate + agent_$))
 *   year_1_V      = (12 x cost_h_month x rate + tooling_$ + setup_h x rate)
 *                   / (12 x c x ((t_now - t_hook) x rate + agent_$))
 *
 * With no tooling cost and no agent spend, ongoing_V reduces to
 * cost_h_month / (c x (t_now - t_hook)).
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.MnemeRoiCalc = factory();
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var EPS = 1e-9;

  /* Example values. None is a Mneme result or a measured figure. */
  var DEFAULTS = {
    violations: 10,          // V, a month
    caughtToday: 'review',   // review | ci | later
    lateHours: 1.5,          // t_late, human hours per catch in review or later
    ciHours: 0.25,           // t_ci, human hours per catch by a CI check
    agents: 'hook',          // hook | ci
    coverage: 50,            // c, percent
    falseBlocks: 2,          // a month
    falseBlockMinutes: 30,   // t_fb, minutes each
    setupHours: 40,
    upkeepHours: 4,          // a month
    hourlyCost: 80,          // fully loaded, per hour
    agentSpend: 0,           // per rework cycle, optional
    toolingCost: 0           // a year, optional
  };

  var NUMERIC = ['violations', 'lateHours', 'ciHours', 'coverage', 'falseBlocks',
    'falseBlockMinutes', 'setupHours', 'upkeepHours', 'hourlyCost', 'agentSpend', 'toolingCost'];
  var OPTIONAL = { agentSpend: true, toolingCost: true };
  var CAUGHT = { review: true, ci: true, later: true };
  var AGENTS = { hook: true, ci: true };

  function toNumber(value) {
    if (typeof value === 'number') return value;
    if (value === null || value === undefined) return NaN;
    var s = String(value).replace(/[\s,$]/g, '');
    if (s === '') return NaN;
    if (!/^[-+]?(\d+\.?\d*|\.\d+)$/.test(s)) return NaN;
    return Number(s);
  }

  /* Returns { ok: true, inputs } with numbers, or { ok: false, errors: [{field, message}] }. */
  function validate(raw) {
    raw = raw || {};
    var inputs = {};
    var errors = [];
    NUMERIC.forEach(function (key) {
      var blank = raw[key] === undefined || raw[key] === null || String(raw[key]).trim() === '';
      if (blank && OPTIONAL[key]) { inputs[key] = 0; return; }
      var n = toNumber(raw[key]);
      if (blank || !isFinite(n)) {
        errors.push({ field: key, message: 'Enter a number.' });
      } else if (n < 0) {
        errors.push({ field: key, message: 'Enter 0 or more.' });
      } else if (key === 'coverage' && n > 100) {
        errors.push({ field: key, message: 'Enter a percentage from 0 to 100.' });
      } else if (key === 'hourlyCost' && n === 0) {
        errors.push({ field: key, message: 'Enter an hourly cost above 0.' });
      } else {
        inputs[key] = n;
      }
    });
    inputs.caughtToday = CAUGHT[raw.caughtToday] ? raw.caughtToday : null;
    if (!inputs.caughtToday) errors.push({ field: 'caughtToday', message: 'Choose where these violations are caught today.' });
    inputs.agents = AGENTS[raw.agents] ? raw.agents : null;
    if (!inputs.agents) errors.push({ field: 'agents', message: 'Choose the agents your team uses.' });
    return errors.length ? { ok: false, errors: errors } : { ok: true, inputs: inputs };
  }

  function ceilCount(x) {
    return Math.max(0, Math.ceil(x - EPS));
  }

  /* Core model for already-validated inputs. */
  function model(p) {
    var c = p.coverage / 100;
    var rate = p.hourlyCost;
    var tNow = p.caughtToday === 'ci' ? p.ciHours : p.lateHours;
    var tHook = p.agents === 'hook' ? 0 : p.ciHours;
    var perCatchHours = tNow - tHook;
    var agentPerCatch = p.agents === 'hook' ? p.agentSpend : 0;
    var caught = p.violations * c;

    var savedHoursMonth = caught * perCatchHours;
    var costHoursMonth = p.upkeepHours + p.falseBlocks * p.falseBlockMinutes / 60;
    var netHoursMonth = savedHoursMonth - costHoursMonth;
    var agentSavingMonth = caught * agentPerCatch;
    var netMonth = netHoursMonth * rate + agentSavingMonth;
    var annualNet = 12 * netMonth - p.toolingCost;
    var firstYear = annualNet - p.setupHours * rate;

    var breakEven;
    var perCatchValue = perCatchHours * rate + agentPerCatch;
    if (c <= 0) {
      breakEven = { status: 'no_case', reason: 'no_coverage' };
    } else if (perCatchHours <= EPS) {
      breakEven = { status: 'no_case', reason: 'no_saving_per_catch' };
    } else {
      var denom = 12 * c * perCatchValue;
      var ongoingExact = (12 * costHoursMonth * rate + p.toolingCost) / denom;
      var firstYearExact = (12 * costHoursMonth * rate + p.toolingCost + p.setupHours * rate) / denom;
      breakEven = {
        status: firstYearExact <= EPS ? 'zero_cost' : 'ok',
        ongoingExact: ongoingExact,
        ongoing: ceilCount(ongoingExact),
        firstYearExact: firstYearExact,
        firstYear: ceilCount(firstYearExact)
      };
    }

    var position = null;
    if (breakEven.status === 'ok' || breakEven.status === 'zero_cost') {
      position = p.violations + EPS >= breakEven.firstYearExact ? 'covers' : 'short';
    }

    var monthlyAfterTooling = netMonth - p.toolingCost / 12;
    var paybackMonths = null;
    if (p.setupHours > 0 && monthlyAfterTooling > EPS) {
      paybackMonths = p.setupHours * rate / monthlyAfterTooling;
    }

    var flags = [];
    if (p.caughtToday === 'ci') flags.push('ci_check_exists');
    if (p.agents === 'ci') flags.push('ci_only_agents');
    if (c <= 0) flags.push('no_coverage');
    if (position === 'short' || breakEven.status === 'no_case') flags.push('below_break_even');
    if (netHoursMonth < 0) flags.push('upkeep_exceeds_savings');

    return {
      coverageShare: c,
      tNow: tNow,
      tHook: tHook,
      perCatchHours: perCatchHours,
      agentPerCatch: agentPerCatch,
      caughtPerMonth: caught,
      savedHoursMonth: savedHoursMonth,
      costHoursMonth: costHoursMonth,
      netHoursMonth: netHoursMonth,
      agentSavingMonth: agentSavingMonth,
      netMonth: netMonth,
      annualNet: annualNet,
      firstYear: firstYear,
      breakEven: breakEven,
      position: position,
      paybackMonths: paybackMonths,
      ciMayBeEnough: p.caughtToday === 'ci',
      flags: flags
    };
  }

  function withOverride(p, key, value) {
    var copy = {};
    for (var k in p) copy[k] = p[k];
    copy[key] = value;
    return copy;
  }

  /* Validate raw inputs and run the model, with sensitivity rows. */
  function compute(raw) {
    var v = validate(raw);
    if (!v.ok) return { ok: false, errors: v.errors };
    var p = v.inputs;
    var result = model(p);
    result.ok = true;
    result.inputs = p;
    result.sensitivity = {
      volume: [
        { label: 'Half your estimate', factor: 0.5 },
        { label: 'Your estimate', factor: 1 },
        { label: 'Double your estimate', factor: 2 }
      ].map(function (row) {
        var violations = p.violations * row.factor;
        var r = model(withOverride(p, 'violations', violations));
        return { label: row.label, violations: violations, netHoursMonth: r.netHoursMonth,
          netMonth: r.netMonth, firstYear: r.firstYear, position: r.position };
      }),
      coverage: [25, 50, 75].map(function (pct) {
        var r = model(withOverride(p, 'coverage', pct));
        return { coverage: pct, breakEven: r.breakEven, netHoursMonth: r.netHoursMonth,
          netMonth: r.netMonth, firstYear: r.firstYear, position: r.position };
      })
    };
    return result;
  }

  function isDefault(raw) {
    var v = validate(raw);
    if (!v.ok) return false;
    for (var k in DEFAULTS) {
      if (v.inputs[k] !== DEFAULTS[k]) return false;
    }
    return true;
  }

  /* Formatting shared by the page and the business-case text. */
  function round(n, digits) {
    var f = Math.pow(10, digits);
    var r = (n < 0 ? -1 : 1) * Math.round(Math.abs(n) * f + EPS) / f; // half away from zero
    return r === 0 ? 0 : r; // no "-0"
  }

  function formatNumber(n, digits) {
    var d = digits === undefined ? 1 : digits;
    var r = round(n, d);
    var s = Math.abs(r).toFixed(d);
    if (s.indexOf('.') >= 0) s = s.replace(/0+$/, '').replace(/\.$/, '');
    var parts = s.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (r < 0 ? '−' : '') + parts.join('.');
  }

  function formatMoney(n) {
    var r = Math.round(n);
    if (r === 0) return '$0';
    var s = String(Math.abs(r)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return (r < 0 ? '−$' : '$') + s;
  }

  var CAUGHT_LABEL = {
    review: 'Code review',
    ci: 'An existing CI check',
    later: 'Later, after merge'
  };
  var AGENTS_LABEL = {
    hook: 'Agents with a Mneme pre-write hook (Claude Code, Codex CLI, Kiro CLI 3.0, Google Antigravity)',
    ci: 'Agents without a Mneme hook (for example GitHub Copilot or Cursor); Mneme checks their changes in CI'
  };

  function thresholdPhrase(caughtToday) {
    if (caughtToday === 'ci') return 'earlier than your existing CI check does';
    if (caughtToday === 'later') return 'before they reach the main branch';
    return 'before they reach review';
  }

  /* The threshold counts violations that happen (the V input, before
   * coverage); Mneme stops the coverage share of them. */
  function stoppedText(n, coverageShare) {
    var stopped = n * coverageShare;
    return stopped >= 1 ? formatNumber(stopped, 0) : formatNumber(stopped, 1);
  }

  function headline(result) {
    var be = result.breakEven;
    if (be.status === 'no_case') return 'No case at these inputs.';
    if (be.status === 'zero_cost') return 'With no setup, upkeep, false-block or tooling cost entered, every violation Mneme stops counts as a gain.';
    return 'Mneme covers its setup and upkeep in the first year if your team has at least ' + be.firstYear +
      ' of these violations a month. At your ' + formatNumber(result.inputs.coverage) + '% coverage, it would stop about ' +
      stoppedText(be.firstYear, result.coverageShare) + ' of them ' + thresholdPhrase(result.inputs.caughtToday) + '.';
  }

  function plural(n, one, many) {
    return formatNumber(n) + ' ' + (n === 1 ? one : many);
  }

  /* One-line summary shown beside the inputs while the visitor edits them. */
  function peekText(result) {
    var be = result.breakEven;
    var tail = ' Your estimate: ' + formatNumber(result.inputs.violations) + '. First-year net: ' + formatMoney(result.firstYear) + '.';
    if (be.status === 'no_case') return 'No case at these inputs.' + tail;
    if (be.status === 'zero_cost') return 'No cost to cover at these inputs.' + tail;
    return 'At least ' + be.firstYear + ' violation' + (be.firstYear === 1 ? '' : 's') + ' a month in the first year (about ' +
      stoppedText(be.firstYear, result.coverageShare) + ' stopped at ' + formatNumber(result.inputs.coverage) + '% coverage), ' +
      be.ongoing + ' once setup is paid.' + tail;
  }

  /* Why there is no case, in one sentence. */
  function reasonText(result) {
    var be = result.breakEven;
    if (be.status !== 'no_case') return '';
    if (be.reason === 'no_coverage') return 'Coverage is 0%, so no active rule would match these violations.';
    if (result.inputs.caughtToday === 'ci' && result.inputs.agents === 'ci') {
      return 'Your CI check already catches these violations, and your agents reach Mneme only through CI, so Mneme saves no time per catch. A CI check may be enough.';
    }
    return 'A catch with Mneme takes as many hours as a catch today, so Mneme saves no time per catch.';
  }

  /* The estimate against the thresholds, in one or two sentences. */
  function positionText(result) {
    var be = result.breakEven;
    var v = result.inputs.violations;
    var yours = 'Your estimate, ' + plural(v, 'violation', 'violations') + ' a month,';
    if (be.status === 'no_case') return 'No number of violations covers the cost at these inputs. ' + reasonText(result);
    if (be.status === 'zero_cost') return 'There is no cost to cover at these inputs.';
    if (result.position === 'covers') {
      return yours + ' meets the threshold of ' + be.firstYear + ' that covers setup and upkeep in the first year.';
    }
    if (v + EPS >= be.ongoingExact) {
      var s = yours + ' is below the first-year threshold of ' + be.firstYear + ' but meets the ' + be.ongoing +
        ' a month that cover upkeep and false blocks';
      if (result.paybackMonths !== null) {
        return s + ', so setup is paid back in about ' + plural(Math.ceil(result.paybackMonths - EPS), 'month', 'months') + '.';
      }
      return s + '.';
    }
    return yours + ' is below both thresholds. At these inputs Mneme costs more hours than it saves.';
  }

  /* Plain-text business case for pasting into a document or a message. */
  function businessCase(result, pageUrl) {
    if (!result || !result.ok) return '';
    var p = result.inputs;
    var be = result.breakEven;
    var lines = [];
    lines.push('Decision governance with Mneme: break-even estimate');
    lines.push('');
    lines.push(headline(result));
    if (be.status === 'ok') {
      lines.push('Once setup is paid, covering upkeep and false blocks alone takes ' + be.ongoing + ' of these violations a month.');
    }
    lines.push(positionText(result));
    if (result.ciMayBeEnough && be.status !== 'no_case') {
      lines.push('An existing CI check already catches these violations, so a CI check may be enough.');
    }
    lines.push('');
    lines.push('Results (capacity, not cash: recovered hours are time the team can spend elsewhere, not money saved)');
    lines.push('- Hours recovered a month: ' + formatNumber(result.savedHoursMonth));
    lines.push('- Hours spent a month on upkeep and false blocks: ' + formatNumber(result.costHoursMonth));
    lines.push('- Net hours a month: ' + formatNumber(result.netHoursMonth));
    lines.push('- Net value a month: ' + formatMoney(result.netMonth));
    lines.push('- Net value a year, after setup is paid: ' + formatMoney(result.annualNet));
    lines.push('- First-year net, including setup: ' + formatMoney(result.firstYear));
    if (result.paybackMonths !== null) {
      lines.push('- Months to recover setup: ' + formatNumber(result.paybackMonths));
    }
    lines.push('');
    lines.push('Sensitivity');
    result.sensitivity.volume.forEach(function (row) {
      lines.push('- ' + row.label + ' (' + formatNumber(row.violations) + ' a month): net ' +
        formatNumber(row.netHoursMonth) + ' h a month, first year ' + formatMoney(row.firstYear));
    });
    result.sensitivity.coverage.forEach(function (row) {
      var n = row.breakEven.status === 'ok' || row.breakEven.status === 'zero_cost'
        ? 'break-even ' + row.breakEven.firstYear + ' violations a month' : 'no case';
      lines.push('- Coverage ' + row.coverage + '%: ' + n + ', first year ' + formatMoney(row.firstYear));
    });
    lines.push('');
    lines.push('Assumptions (all ours, none measured by Mneme)');
    lines.push('| Assumption | Value |');
    lines.push('|---|---|');
    lines.push('| Violations a month of the decisions we would encode (V) | ' + formatNumber(p.violations) + ' |');
    lines.push('| Where they are caught today | ' + CAUGHT_LABEL[p.caughtToday] + ' |');
    lines.push('| Human hours per catch in review or after merge (t_late) | ' + formatNumber(p.lateHours, 2) + ' |');
    lines.push('| Human hours per catch by a CI check (t_ci) | ' + formatNumber(p.ciHours, 2) + ' |');
    lines.push('| Agents | ' + AGENTS_LABEL[p.agents] + ' |');
    lines.push('| Coverage: share of violations an active rule would match (c) | ' + formatNumber(p.coverage) + '% |');
    lines.push('| False blocks a month | ' + formatNumber(p.falseBlocks) + ' |');
    lines.push('| Minutes per false block | ' + formatNumber(p.falseBlockMinutes) + ' |');
    lines.push('| Setup hours, one time | ' + formatNumber(p.setupHours) + ' |');
    lines.push('| Rule upkeep hours a month | ' + formatNumber(p.upkeepHours) + ' |');
    lines.push('| Fully loaded hourly cost | ' + formatMoney(p.hourlyCost) + ' |');
    lines.push('| Agent spend per rework cycle | ' + formatMoney(p.agentSpend) + ' |');
    lines.push('| Other tooling cost a year | ' + formatMoney(p.toolingCost) + ' |');
    lines.push('');
    lines.push('Not measured by Mneme: every figure above is our own assumption or arithmetic on it. ' +
      'Mneme has published no measured savings, and its own token overhead is unmeasured. ' +
      'An Architecture Audit can show which of our decisions can become rules, and warn mode in a pilot reports violations on real changes.');
    if (pageUrl) lines.push('Method: ' + pageUrl);
    return lines.join('\n');
  }

  return {
    DEFAULTS: DEFAULTS,
    validate: validate,
    compute: compute,
    isDefault: isDefault,
    headline: headline,
    reasonText: reasonText,
    peekText: peekText,
    positionText: positionText,
    businessCase: businessCase,
    formatNumber: formatNumber,
    formatMoney: formatMoney,
    thresholdPhrase: thresholdPhrase
  };
}));
