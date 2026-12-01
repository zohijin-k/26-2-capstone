// Real synthetic uploads, API sessions and PDF.js. No network mocks.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const actors = JSON.parse(fs.readFileSync(process.env.UI_E2E_ACTORS, 'utf8'));
const output = process.env.E2E_OUTPUT_DIR;
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ headless: true });
const rows = [];
try {
  for (const actor of actors) {
    const context = await browser.newContext();
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const base = `http://localhost:${actor.port}`;
    const env = fs.readFileSync(path.join(process.cwd(), 'apps', actor.app, '.env'), 'utf8');
    await page.goto(base + '/officer?mock=0');
    await page.locator('input[type=password]').fill(env.match(/^OFFICER_PASSWORD=(.*)$/m)[1].trim());
    await Promise.all([page.waitForResponse(r => r.url().includes('/api/officer/login') && r.request().method() === 'POST'),
      page.getByRole('button', { name: /로그인/ }).click()]);
    for (const width of [360, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(base + `/officer/review/${actor.application_id}?mock=0`);
      await page.getByLabel(/검토 메모|담당자 메모/).waitFor();
      await page.getByRole('button').filter({ hasText: actor.document_label }).first().click();
      await page.locator('.viewer canvas').first().waitFor();
      if (actor.expect_blank_original) {
        const ink = await page.locator('.viewer canvas').first().evaluate(c => {
          const data=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
          let dark=0; for(let i=0;i<data.length;i+=4) if(data[i+3] && data[i]<200 && data[i+1]<200 && data[i+2]<200) dark++;
          return dark;
        });
        assert.equal(ink, 0, 'Corrected hidden daily PDF must have no visible required fields in PDF.js');
      }
      if (actor.historical) {
        await page.locator('[data-historical-score-caution]').waitFor();
        assert.doesNotMatch(await page.getByRole('button').filter({hasText:actor.document_label}).first().getAttribute('class'), /review__tab--pass/);
        assert.match(await page.locator('#panel-ocr').locator('..').innerText(), /확인필요/);
        assert.equal(await page.locator('.sheet6__over').count(), 0);
      }
      const caution = page.locator('[data-ocr-field-caution]');
      await caution.waitFor();
      assert.match(await caution.innerText(), /PDF 표시 내용과 글자층의 일치/);
      assert.ok(await page.getByText('미확인 보조값', { exact: true }).count() > 0);
      const original = await context.request.get(base + `/api/files/${actor.document_id}`);
      assert.equal(original.status(), 200);
      const digest = b => crypto.createHash('sha256').update(b).digest('hex');
      assert.equal(digest(await original.body()), digest(fs.readFileSync(actor.source)));
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      await caution.scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(output, `${actor.app}-${actor.historical ? 'history-' : ''}${width}.png`), fullPage: true });
      rows.push({ app: actor.app, historical: !!actor.historical, blank_pdfjs_verified: !!actor.expect_blank_original, width, caution: true, unverified_tags: true, original_equal: true, overflow: false });
    }
    assert.deepEqual(errors, []);
    await context.close();
  }
  fs.writeFileSync(path.join(output, 'results.json'), JSON.stringify({ chromium: browser.version(), rows }, null, 2));
  console.log('D10B_PDF_BROWSER_OK', rows.length);
} finally { await browser.close(); }
