// Derived from the existing workflow; added failure capture only. Original assertions retained.
// Run from the monorepo root against isolated, submitted synthetic actors only.
// UI_E2E_ACTORS points to [{app,port,application_id,original_document_id}]. No human time is measured.
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const actors = JSON.parse(fs.readFileSync(process.env.UI_E2E_ACTORS, 'utf8'));
const output = process.env.E2E_OUTPUT_DIR || path.join(root, '.run/browser/workflow');
fs.mkdirSync(output, { recursive: true });
const browser = await chromium.launch({ headless: true, ...(process.env.CHROMIUM_EXECUTABLE ? { executablePath: process.env.CHROMIUM_EXECUTABLE } : {}) });
const rows = [];
try {
  for (const actor of actors) {
    assert.ok(['savings-officer', 'youth'].includes(actor.app));
    const base = `http://localhost:${actor.port}`;
    const context = await browser.newContext();
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    const env = fs.readFileSync(path.join(root, 'apps', actor.app, '.env'), 'utf8');
    const password = env.match(/^OFFICER_PASSWORD=(.*)$/m)[1].trim();
    await page.goto(base + '/officer?mock=0');
    await page.locator('input[type=password]').fill(password);
    await Promise.all([page.waitForResponse(r => r.url().includes('/api/officer/login') && r.request().method() === 'POST'),
      page.getByRole('button', { name: /로그인/ }).click()]);
    // Regression for the observed GET 404: no write or memo claim.
    await page.goto(base + '/officer/review/999999999?mock=0');
    await page.getByText(/접수된 신청서를 찾을 수 없습니다/).waitFor();
    assert.doesNotMatch(await page.locator('body').innerText(), /처리 결과를 저장하지 못/);
    for (const width of [360, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.goto(base + `/officer/review/${actor.application_id}?mock=0`);
      const memo = page.getByLabel(/검토 메모|담당자 메모/);
      await memo.waitFor();
      let clicks = 0;
      const click = async locator => { await locator.click(); clicks++; };
      const resident = page.getByRole('button', { name: /주민등록초본/ }).first();
      await click(resident);
      await page.locator('.viewer canvas').first().waitFor();
      const response = await context.request.get(base + `/api/files/${actor.original_document_id}`);
      assert.equal(response.status(), 200);
      assert.match(response.headers()['content-type'], /pdf|image/);
      const originalBytes = (await response.body()).length;
      assert.ok(originalBytes > 0);
      let priorMemo;
      try { priorMemo = await memo.inputValue(); } catch (error) {
        fs.writeFileSync(path.join(output, 'failure-body.txt'), page.url() + '\n' + await page.locator('body').innerText());
        await page.screenshot({path:path.join(output,'failure.png'),fullPage:true});
        throw error;
      }
      await memo.fill('SYNTHETIC workflow memo, unsaved');
      await click(page.getByRole('button', { name: /건강보험료 납부확인서|면접확인서/ }).first());
      await Promise.all([page.waitForResponse(r => new URL(r.url()).pathname === `/api/files/${actor.original_document_id}`), click(resident)]);
      await page.waitForFunction(() => [...document.querySelectorAll('.viewer canvas')].some(c => {
        if (!c.width || !c.height) return false;
        const data = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
        for (let i = 0; i < data.length; i += 4) if (data[i + 3] && data[i] < 220 && data[i + 1] < 220 && data[i + 2] < 220) return true;
        return false;
      }));
      if (await page.locator('.viewer__error').count()) {
        fs.writeFileSync(path.join(output, `${actor.app}-${width}-failure-body.txt`), await page.locator('body').innerText());
        fs.writeFileSync(path.join(output, `${actor.app}-${width}-failure-errors.json`), JSON.stringify(errors));
        await page.screenshot({path: path.join(output, `${actor.app}-${width}-failure.png`), fullPage:true});
      }
      assert.equal(await page.locator('.viewer__error').count(), 0);
      let retained;
      try { retained = await memo.inputValue({timeout:5000}); } catch (error) {
        fs.writeFileSync(path.join(output, 'failure-body.txt'), page.url() + '\n' + JSON.stringify(errors) + '\n' + await page.locator('body').innerText());
        await page.screenshot({path:path.join(output,'failure.png'),fullPage:true});
        throw error;
      }
      assert.equal(retained, 'SYNTHETIC workflow memo, unsaved');
      const overflow = await page.evaluate(() => ({ viewport: innerWidth, scrollWidth: document.documentElement.scrollWidth }));
      assert.ok(overflow.scrollWidth <= width + 1, JSON.stringify(overflow));
      assert.match(await page.locator('body').innerText(), /판독|확인필요|최종 판정/);
      await page.screenshot({ path: path.join(output, `${actor.app}-${width}.png`), fullPage: true });
      await memo.fill(priorMemo);
      rows.push({ app: actor.app, width, application_id: actor.application_id, scripted_clicks: clicks,
        scripted_document_switches: 3, original_access_probes: 1, original_bytes: originalBytes,
        memo_preserved: true, no_horizontal_page_overflow: true, initial_404_copy_correct: true });
    }
    assert.deepEqual(errors, []);
    await context.close();
  }
  fs.writeFileSync(path.join(output, 'results.json'), JSON.stringify({
    protocol: 'scripted synthetic UI checks; includes deliberate document switches; no human review, time-saving or minimum-click claim',
    chromium: browser.version(), rows,
  }, null, 2));
  console.log('REVIEW_WORKFLOW_E2E_OK', rows.length);
} finally {
  await browser.close();
}
