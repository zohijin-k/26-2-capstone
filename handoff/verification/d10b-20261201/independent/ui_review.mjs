// Independent review of the final display qualification. No product edits.
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { spawnSync } from 'node:child_process'

const base = path.dirname(fileURLToPath(import.meta.url))
const root = path.resolve(base, '../../../..')
const label = process.argv[2] ?? 'final-ui'
const previous = JSON.parse(fs.readFileSync(path.join(base, 'reviewed-product-post-history-sha256.json'), 'utf8'))
const sha = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')
const changed = Object.keys(previous).filter((file) => sha(path.join(root, file)) !== previous[file])
const expected = [
  'apps/savings-officer/demo/frontend/src/api.ts',
  'apps/savings-officer/demo/frontend/src/pages/officer/ReviewDetail.tsx',
  'apps/savings-officer/demo/frontend/src/pages/officer/ScoreSheet6.tsx',
  'apps/savings-officer/demo/frontend/src/pages/officer/ocr-field-caution.ts',
  'apps/youth/demo/frontend/src/pages/officer/ReviewDetail.tsx',
  'apps/youth/demo/frontend/src/pages/officer/ocr-field-caution.ts',
]
assert.deepEqual([...changed].sort(), [...expected].sort())
assert.ok(changed.every((file) => /\.(?:ts|tsx)$/.test(file)))
const reviewed = Object.fromEntries(Object.keys(previous).map((file) => [file, sha(path.join(root, file))]))
const manifest = path.join(base, 'reviewed-product-' + label + '-sha256.json')
fs.writeFileSync(manifest, JSON.stringify(reviewed, null, 2) + '\n', { flag: 'wx' })

const cases = [
  ['PDF_TEXT_UNVERIFIED', 0.99, true],
  ['PDF_TEXT_UNVERIFIED:PROVENANCE_MISSING', 0.99, true],
  ['OTHER / PDF_TEXT_UNVERIFIED:UNCHECKED', 1, true],
  ['TEXT_NOT_SHOWN:1', 1, true],
  ['TEXT_SHOWN_UNCHECKED:PAGE_LIMIT', 1, true],
  ['', 0.84, true],
  ['', Number.NaN, true],
  ['', Number.POSITIVE_INFINITY, true],
  ['', 0.85, false],
  ['', 0.99, false],
  ['PDF_RASTER_ONLY', 0.99, false],
  ['NOT_PDF_TEXT_UNVERIFIED', 0.99, false],
  [undefined, 0.99, false],
]
const boundaries = []
for (const app of ['savings-officer', 'youth']) {
  const frontend = path.join(root, 'apps', app, 'demo/frontend')
  const helper = await import(pathToFileURL(path.join(frontend, 'src/pages/officer/ocr-field-caution.ts')))
  let count = 0
  for (const [reason, confidence, unverified] of cases) {
    for (const status of ['PASS', 'FAIL', 'NEEDS_REVIEW', null]) {
      const stored = Object.freeze({ status, reason, confidence })
      const result = helper.sourceReviewStatus(stored.status, stored.reason, stored.confidence)
      assert.equal(result, status === 'PASS' && unverified ? 'NEEDS_REVIEW' : status)
      assert.equal(stored.status, status)
      count++
    }
  }
  const log = path.join(base, label + '-node-' + app + '.log')
  const result = spawnSync(process.execPath, ['--test', 'tests/ocr-field-caution.test.ts'], { cwd: frontend, encoding: 'utf8' })
  fs.writeFileSync(log, result.stdout + result.stderr, { flag: 'wx' })
  assert.equal(result.status, 0)
  const review = fs.readFileSync(path.join(frontend, 'src/pages/officer/ReviewDetail.tsx'), 'utf8')
  assert.match(review, /sourceReviewStatus\((?:doc|d)\.status, (?:doc|d)\.ocr_fallback_reason, (?:doc|d)\.ocr_confidence\)/)
  if (app === 'savings-officer') assert.match(review, /StatusBadge status=\{sourceReviewStatus\(activeDoc\.status/)
  boundaries.push({ app, independent_status_cases: count, repository_node_tests_exit: result.status })
}
assert.equal(sha(path.join(root, 'apps/savings-officer/demo/frontend/src/pages/officer/ocr-field-caution.ts')),
  sha(path.join(root, 'apps/youth/demo/frontend/src/pages/officer/ocr-field-caution.ts')))

// Render the actual ScoreSheet6 component; no mock component or copied markup.
const frontend = path.join(root, 'apps/savings-officer/demo/frontend')
const scratch = path.join(frontend, '.run/independent-' + label + '-ssr')
fs.mkdirSync(scratch, { recursive: true })
const entry = path.join(scratch, 'entry.tsx')
fs.writeFileSync(entry, `
import assert from 'node:assert/strict'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import ScoreSheet6 from '../../src/pages/officer/ScoreSheet6.tsx'
export function run() {
  const ordinary = { total: 88, max_total: 100, income_percent: 200,
    income_over_limit: true, notes: [], incomplete: false, tiebreak: [],
    items: [{ key: 'income', label: '소득', score: 28, max_score: 40, band: '130% 이상',
      basis: '정상 대조', incomplete: false, source_document_id: 1 },
      { key: 'age', label: '연령', score: 10, max_score: 10, band: '24세 이하',
      basis: '신청서 나이', incomplete: false, source_document_id: null }] }
  const uncertain = { ...ordinary, income_percent: null, income_over_limit: null,
    items: [{ ...ordinary.items[0], unverified_ocr_source: true }, ordinary.items[1]] }
  const render = (sheet) => renderToStaticMarkup(createElement(ScoreSheet6,
    { sheet, activeKey: null, onSelect() {} }))
  const metadataOnly = { ...ordinary, income_percent: null, income_over_limit: null,
    income_unverified: true, items: [ordinary.items[1]] }
  const normal = render(ordinary), history = render(uncertain), partial = render(metadataOnly)
  assert.match(normal, /신청 상한 140%/)
  assert.doesNotMatch(normal, /data-historical-score-caution/)
  assert.equal((normal.match(/sheet6__band--on/g) || []).length, 2)
  assert.match(history, /data-historical-score-caution/)
  assert.ok(history.includes('합 계 (저장 이력)'))
  assert.match(history, /원본 대조 전 현재 확정 판정으로 사용하지 않습니다/)
  assert.doesNotMatch(history, /신청 상한 140%/)
  assert.equal((history.match(/sheet6__band--on/g) || []).length, 1)
  assert.match(partial, /data-historical-score-caution/)
  assert.ok(partial.includes('합 계 (저장 이력)'))
  assert.doesNotMatch(partial, /신청 상한 140%/)
  assert.equal((partial.match(/sheet6__band--on/g) || []).length, 1)
  return { normal, history, partial }
}
`, { flag: 'wx' })
const { build } = await import(pathToFileURL(path.join(frontend, 'node_modules/vite/dist/node/index.js')))
const { default: react } = await import(pathToFileURL(path.join(frontend, 'node_modules/@vitejs/plugin-react/dist/index.js')))
const built = await build({ root: frontend, configFile: false, plugins: [react()], logLevel: 'error',
  build: { ssr: entry, write: false, minify: false, emptyOutDir: false } })
const output = (Array.isArray(built) ? built[0] : built).output.find((item) => item.type === 'chunk' && item.isEntry)
assert.ok(output)
const compiled = path.join(scratch, 'compiled.mjs')
fs.writeFileSync(compiled, output.code, { flag: 'wx' })
const component = await import(pathToFileURL(compiled))
const rendered = component.run()
fs.writeFileSync(path.join(base, label + '-score-normal.html'), rendered.normal, { flag: 'wx' })
fs.writeFileSync(path.join(base, label + '-score-history.html'), rendered.history, { flag: 'wx' })
fs.writeFileSync(path.join(base, label + '-score-partial.html'), rendered.partial, { flag: 'wx' })
for (const [file, digest] of Object.entries(reviewed)) assert.equal(sha(path.join(root, file)), digest)
const report = { reviewed_product_files: Object.keys(reviewed).length, changed_production_files: changed,
  changed_python_files: [], new_production_files: [], boundaries,
  score_sheet_actual_component_ssr: { normal_confirmed_banner_preserved: true,
    unknown_current_income_no_confirmed_banner: true, uncertain_band_not_highlighted: true,
    independent_age_band_highlight_preserved: true, saved_total_label: true,
    metadata_only_partial_score_has_history_caution_and_saved_label: true },
  product_unchanged_during_review: true, backend_verification_reused_because_python_identical: true,
  browser_visual_validation: 'Parent final browser run remains the visual evidence' }
fs.writeFileSync(path.join(base, label + '-independent-review.json'), JSON.stringify(report, null, 2) + '\n', { flag: 'wx' })
console.log('FINAL_UI_INDEPENDENT_REVIEW_OK', boundaries.map((r) => r.independent_status_cases).join('+'), 'boundaries; actual ScoreSheet6 SSR; 6 TS/TSX changes only')
