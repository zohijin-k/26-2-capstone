import test from 'node:test'
import assert from 'node:assert/strict'
import { ocrFieldCaution } from '../src/pages/officer/ocr-field-caution.ts'

test('visibility reasons stay explicit even for historical high-confidence rows', () => {
  assert.match(ocrFieldCaution('FIXTURE_DISABLED / TEXT_NOT_SHOWN:2', 0.99)!, /원본 화면에서 보이지 않는 글자/)
  assert.match(ocrFieldCaution('TEXT_SHOWN_UNCHECKED:PAGE_LIMIT', 1)!, /확인하지 못/)
  assert.match(ocrFieldCaution('TEXT_NOT_SHOWN:1', 0.4)!, /미확인 보조값/)
})

test('ordinary read results and unrelated diagnostic substrings are not visibility warnings', () => {
  assert.equal(ocrFieldCaution('', 0.99), null)
  assert.equal(ocrFieldCaution(null, 0.85), null)
  assert.equal(ocrFieldCaution('NOT_TEXT_NOT_SHOWN:1', 0.9), null)
  assert.match(ocrFieldCaution('', 0.4)!, /판독이 불확실/)
  assert.match(ocrFieldCaution('', Number.NaN)!, /미확인 보조값/)
})
