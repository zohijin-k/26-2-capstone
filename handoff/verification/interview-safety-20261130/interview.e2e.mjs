import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE);
const actors=JSON.parse(fs.readFileSync(process.env.UI_E2E_ACTORS,'utf8'));
const out=process.env.E2E_OUTPUT_DIR;fs.mkdirSync(out,{recursive:true});
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_EXECUTABLE});
const rows=[];
try {
 for(const actor of actors){
  const context=await browser.newContext();const page=await context.newPage();const errors=[];
  page.on('pageerror',e=>errors.push(e.message));const base=`http://localhost:${actor.port}`;
  const password=fs.readFileSync(`apps/${actor.app}/.env`,'utf8').match(/^OFFICER_PASSWORD=(.*)$/m)[1].trim();
  await page.goto(base+'/officer?mock=0');await page.locator('input[type=password]').fill(password);
  await Promise.all([page.waitForResponse(r=>r.url().includes('/api/officer/login')&&r.request().method()==='POST'),page.getByRole('button',{name:/로그인/}).click()]);
  for(const width of [360,768,1440]){
   await page.setViewportSize({width,height:1000});await page.goto(base+`/officer/review/${actor.application_id}?mock=0`);
   await Promise.all([
    page.waitForResponse(r=>new URL(r.url()).pathname===`/api/files/${actor.interview_document_id}`&&r.status()===200),
    page.getByRole('button',{name:/면접확인서/}).first().click()]);
   await page.locator('.viewer [role=status]').waitFor({state:'hidden'});
   await page.waitForFunction(()=>[...document.querySelectorAll('.viewer canvas')].some(c=>{
    if(!c.width||!c.height)return false;
    const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
    for(let i=0;i<d.length;i+=4)if(d[i+3]&&d[i]<180&&d[i+1]<180&&d[i+2]<180)return true;
    return false;
   }));
   // Allow the PDF.js render task's final paint before the visual QA capture.
   await page.waitForTimeout(350);
   await page.locator('.viewer canvas').first().waitFor();
   const body=await page.locator('body').innerText();
   assert.match(body,/확인필요|확인 필요/);assert.match(body,/면접일/);
   const detail=await context.request.get(base+`/api/officer/applications/${actor.application_id}`);assert.equal(detail.status(),200);
   const docs=(await detail.json()).documents;const doc=docs.find(d=>d.document_id===actor.interview_document_id||d.id===actor.interview_document_id);
   fs.writeFileSync(path.join(out,`body-${width}.txt`),body);
   assert.ok(doc,JSON.stringify(docs));assert.equal(doc.stage1_status??doc.status,'NEEDS_REVIEW');
   assert.equal(await page.locator('.viewer__error').count(),0);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   await page.screenshot({path:path.join(out,`interview-${width}.png`),fullPage:true});
   rows.push({width,status:'NEEDS_REVIEW',date_reason_visible:true,pdf_canvas:true,errors});
  }
  assert.deepEqual(errors,[]);await context.close();
 }
 fs.writeFileSync(path.join(out,'results.json'),JSON.stringify({head:process.env.VERIFIED_HEAD,browser:browser.version(),rows},null,2));
 console.log('INTERVIEW_BROWSER_E2E_OK',rows.length);
}finally{await browser.close();}
