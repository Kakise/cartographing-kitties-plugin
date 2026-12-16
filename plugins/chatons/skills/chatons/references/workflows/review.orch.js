export const meta = {
  name: 'chatons-review',
  description: 'chatons:review fan-out: per-dimension reviewer agents read one bundle section and return findings; P0/P1 findings are adversarially re-verified at the hard tier before being kept. Always-on correctness/testing; conditional impact/structure/context.',
  phases: [{ title: 'Review' }, { title: 'Verify' }],
}
const A = typeof args === 'string' ? JSON.parse(args) : (args ?? {})

// ── shared schemas (mirror references/agent-output-contract.md) ──
const FINDING = {
  type: 'object',
  required: ['severity', 'category', 'location', 'issue', 'guidance', 'confidence', 'autofix_class'],
  additionalProperties: true,
  properties: {
    severity: { type: 'string', enum: ['P0', 'P1', 'P2', 'P3'] },
    category: { type: 'string' },
    location: { type: 'string' },
    issue: { type: 'string' },
    guidance: { type: 'string' },
    confidence: { type: 'number' },
    autofix_class: { type: 'string', enum: ['safe_auto', 'gated_auto', 'manual', 'advisory'] },
  },
}
const REVIEW_SCHEMA = {
  type: 'object',
  required: ['status', 'findings_or_observations'],
  additionalProperties: true,
  properties: {
    status: { type: 'string', enum: ['ok', 'bundle_unreadable', 'needs_more_context'] },
    agent: { type: 'string' },
    role: { type: 'string' },
    summary: { type: 'string' },
    confidence: { type: 'number' },
    findings_or_observations: { type: 'array', items: FINDING },
  },
}
const VERIFY_SCHEMA = {
  type: 'object',
  required: ['status'],
  additionalProperties: true,
  properties: {
    status: { type: 'string', enum: ['ok', 'bundle_unreadable', 'needs_more_context'] },
    real: { type: 'boolean' },
    rationale: { type: 'string' },
    confidence: { type: 'number' },
  },
}

// ── per-item ledger + retry helper (spec §6) ──
const MAX_ATTEMPTS = 2
const makeLedger = (its) => its.map((it) => ({ id: it.id, status: 'pending', attempts: 0 }))
const entryFor = (ledger, id) => ledger.find((e) => e.id === id)
// Only the conductor can enrich the bundle. Keep requests for it and stop retrying.
function failure(r) {
  if (r?.status !== 'needs_more_context') return { status: 'failed' }
  const requests = Array.isArray(r.needs_more_context) ? r.needs_more_context : []
  return { status: 'needs_context', summary: r.summary, needs_more_context: requests }
}
function isOkReturn(r) {
  return r?.status === 'ok' && Array.isArray(r.findings_or_observations)
}

// ── dimension → agentType mapping ──
const AGENT_TYPE = {
  correctness: 'chatons:chaton-expert-correctness',
  testing: 'chatons:chaton-expert-testing',
  impact: 'chatons:chaton-expert-impact',
  structure: 'chatons:chaton-expert-structure',
  context: 'chatons:chaton-expert-context',
}

const tiers = A.tiers ?? {}
const STANDARD = { model: 'sonnet', effort: 'medium' }
const HARD_VERIFY = tiers.verify ?? { model: 'opus', effort: 'xhigh' }
const lensRefs = A.lensRefs ?? {}
const bundlePath = A.bundlePath
const PROLOGUE = `First Read the bundle file at the absolute path ${bundlePath}. `
  + 'Assert it is readable and non-empty; if not, return {"status":"bundle_unreadable"} '
  + 'and stop. Read ONLY your one bundle section. Do not call MCP. '

// Always-on dimensions plus any conditional dimension the orchestrator marked active.
const items = (A.items ?? []).filter((it) => it && it.id)
const ledger = makeLedger(items)

// ── Stage 1: reviewer agent for one dimension ──
async function review(item) {
  const dim = item.id
  const tier = tiers[dim] ?? STANDARD
  const lens = lensRefs[dim] ?? ''
  const r = await agent(
    `${PROLOGUE}You are the ${dim} reviewer. ${lens}\n`
      + 'Return a findings envelope per references/agent-output-contract.md '
      + '(status + findings_or_observations[]). Each finding needs severity, category, '
      + 'location, issue, guidance, confidence, autofix_class.',
    { label: `review:${dim}`, phase: 'Review', schema: REVIEW_SCHEMA, agentType: AGENT_TYPE[dim], ...tier },
  )
  return { dim, result: r }
}

// ── Stage 2: adversarial verification of each P0/P1 finding (hard tier) ──
async function verifyFindings(dim, findings) {
  const high = findings.filter((f) => f && (f.severity === 'P0' || f.severity === 'P1'))
  const low = findings.filter((f) => f && f.severity !== 'P0' && f.severity !== 'P1')
  const verdicts = await parallel(
    high.map((f) => () =>
      agent(
        `${PROLOGUE}Adversarially verify this ${dim} finding. Is it a REAL defect, or a `
          + 'false positive? Return {"status":"ok","real":<bool>,"rationale":...}. '
          + `Finding: ${JSON.stringify({ severity: f.severity, location: f.location, issue: f.issue })}`,
        { label: `verify:${dim}:${f.severity}`, phase: 'Verify', schema: VERIFY_SCHEMA, agentType: AGENT_TYPE[dim], ...HARD_VERIFY },
      ).then((v) => ({ f, v })).catch(() => ({ f, v: null })),
    ),
  )
  const gaps = verdicts.map((o) => o?.v).filter((v) => v?.status === 'needs_more_context')
  if (gaps.length) return {
    status: 'needs_more_context',
    summary: gaps.map((v) => v.summary).filter(Boolean).join(' '),
    needs_more_context: gaps.flatMap((v) => failure(v).needs_more_context),
  }
  const survived = []
  for (const outcome of verdicts) {
    const verdict = outcome?.v
    if (verdict?.status !== 'ok' || typeof verdict.real !== 'boolean') {
      throw new Error('incomplete verification')
    }
    if (verdict.real) survived.push(outcome.f)
  }
  return { status: 'ok', findings_or_observations: low.concat(survived) }
}

// ── dispatch one dimension end-to-end (review → verify), recording the ledger ──
async function runDimension(item) {
  const entry = entryFor(ledger, item.id)
  entry.attempts += 1
  let result
  try {
    result = (await review(item)).result
    if (isOkReturn(result)) result = await verifyFindings(item.id, result.findings_or_observations)
  } catch (_e) {
    result = null
  }
  if (!isOkReturn(result)) {
    Object.assign(entry, failure(result))
    return { dim: item.id, findings: [] }
  }
  entry.status = 'done'
  return { dim: item.id, findings: result.findings_or_observations }
}

phase('Review')
let collected = await parallel(items.map((it) => () => runDimension(it).catch(() => null)))
// A thrown/null dimension thunk resolves to null → treat as failed, never dropped.
for (let i = 0; i < items.length; i += 1) {
  if (!collected[i]) {
    const e = entryFor(ledger, items[i].id)
    if (e && e.status !== 'done') e.status = 'failed'
  }
}

// ── re-dispatch failed items, bounded by MAX_ATTEMPTS (spec §6) ──
function pending() {
  return items.filter((it) => {
    const e = entryFor(ledger, it.id)
    return e.status === 'failed' && e.attempts < MAX_ATTEMPTS
  })
}
let toRetry = pending()
while (toRetry.length > 0) {
  log(`re-dispatching ${toRetry.length} failed dimension(s)`)
  const redone = await parallel(toRetry.map((it) => () => runDimension(it).catch(() => null)))
  redone.forEach((r, i) => {
    if (r && Array.isArray(r.findings)) {
      const slot = collected.findIndex((c) => c && c.dim === toRetry[i].id)
      if (slot >= 0) collected[slot] = r
      else collected.push(r)
    } else {
      const e = entryFor(ledger, toRetry[i].id)
      if (e && e.status !== 'done') e.status = 'failed'
    }
  })
  toRetry = pending()
}

const findings = []
for (const c of collected) {
  if (c && Array.isArray(c.findings)) {
    for (const f of c.findings) findings.push({ dimension: c.dim, ...f })
  }
}
const failed = ledger.filter((e) => e.status !== 'done').map((e) => e.id)
return { findings, ledger, failed }
