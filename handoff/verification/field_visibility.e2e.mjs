// Real uploaded synthetic PDFs, real API/session and PDF.js canvas. No mock route.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = process.cwd();
const actors = JSON.parse(fs.readFileSync(process.env.UI_E2E_ACTORS, 'utf8'));
const output = process.env.E2E_OUTPUT_DIR || '.run/field-quality/browser';
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_EXECUTABLE ? { executablePath: process.env.CHROMIUM_EXECUTABLE } : {}) });
const rows = [];
try {
  for (const actor of actors) {
    const context = await browser.newContext();
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.setDefaultNavigationTimeout(15000);
    const errors = [];
    console.log('OPEN', actor.app, actor.hidden);
    page.on('pageerror', error => errors.push(error.message));
    const base = `http://localhost:${actor.port}`;
    const env = fs.readFileSync(path.join(root, 'apps', actor.app, '.env'), 'utf8');
    const password = env.match(/^OFFICER_PASSWORD=(.*)$/m)[1].trim();
    await page.goto(base + '/officer?mock=0');
    await page.locator('input[type=password]').fill(password);
    await Promise.all([page.waitForResponse(r => r.url().includes('/api/officer/login') && r.request().method() === 'POST'), page.getByRole('button', { name: /로그인/ }).click()]);
    console.log('SIGNED_IN');
    for (const width of [360, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(base + `/officer/review/${actor.application_id}?mock=0`);
      console.log('DETAIL', width);
      await page.getByLabel(/검토 메모|담당자 메모/).waitFor().catch(async error => { fs.writeFileSync(path.join(output, 'failure-body.txt'), JSON.stringify(errors) + '\n' + await page.locator('body').innerText()); await page.screenshot({path:path.join(output,'failure.png'),fullPage:true}); throw error; });
      fs.writeFileSync(path.join(output, 'latest-body.txt'), await page.locator('body').innerText());
      await page.getByRole('button', { name: /주민등록.*초본/ }).first().click();
      await page.waitForFunction(() => [...document.querySelectorAll('.viewer canvas')].some(c => {
        if (!c.width || !c.height) return false;
        const data = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
        return data.some((v, i) => i % 4 !== 3 && v < 180);
      }), null, { timeout: 15000 });
      const original = await context.request.get(base + `/api/files/${actor.original_document_id}`);
      assert.equal(original.status(), 200);
      const digest = value => crypto.createHash('sha256').update(value).digest('hex');
      assert.equal(digest(await original.body()), digest(fs.readFileSync(actor.source)));
      const caution = page.locator('[data-ocr-field-caution]');
      const markers = page.getByText('미확인 보조값', { exact: true });
      const body = await page.locator('body').innerText();
      const row = { app: actor.app, width, hidden: actor.hidden,
        caution_count: await caution.count(), marker_count: await markers.count(),
        no_horizontal_overflow: await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
        original_bytes_equal: true, status_review_visible: /확인필요|확인 필요/.test(body), errors };
      rows.push(row);
      if (await caution.count()) await caution.scrollIntoViewIfNeeded();
      else await page.locator('.fields').first().scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(output, `${actor.app}-${actor.hidden ? 'hidden' : 'visible'}-${width}.png`), fullPage: true });
      fs.writeFileSync(path.join(output, 'observations.json'), JSON.stringify(rows, null, 2));
      if (!process.env.RECORD_BASELINE) {
        if (actor.hidden) {
          assert.equal(row.caution_count, 1);
          assert.match(await caution.innerText(), /원본 화면에서 보이지 않는 글자/);
          assert.ok(row.marker_count > 0);
          assert.ok(row.status_review_visible);
        } else {
          assert.equal(row.caution_count, 0);
          assert.equal(row.marker_count, 0);
        }
        assert.ok(row.no_horizontal_overflow);
        assert.deepEqual(errors, []);
      }
    }
    await context.close();
  }
  console.log(process.env.RECORD_BASELINE ? 'FIELD_VISIBILITY_BASELINE_RECORDED' : 'FIELD_VISIBILITY_E2E_OK', rows.length);
} finally {
  await browser.close();
}
