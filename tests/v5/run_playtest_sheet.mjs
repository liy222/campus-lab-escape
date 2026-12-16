// Offline checkout of the blank collection form, synthetic data in memory only.
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {strict as assert} from 'node:assert';
const {chromium} = createRequire(resolve('frontend/package.json'))('@playwright/test');
const browser = await chromium.launch({headless: true, channel: 'chrome'});
try {
  const page = await browser.newPage({viewport:{width:1280,height:720}});
  const external = [];
  await page.route(/^https?:/, route => {external.push(route.request().url()); return route.abort();});
  await page.goto(pathToFileURL(resolve('docs/review/playtest.html')).href);
  const fill = (name, value) => page.locator('[name="'+name+'"]').fill(value);
  const select = (name, value) => page.locator('[name="'+name+'"]').selectOption(value);
  const submit = () => page.getByRole('button', {name:'加入本批记录'}).click();
  assert.equal(await page.locator('#count').textContent(),'0');
  assert.equal(await page.locator('#save').isDisabled(), true);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
  for (const attempt of [1,2]) {
    await fill('player_id','qa_anon');
    await fill('level_id','qa_level');
    await select('outcome','won');
    await submit();
    assert.match(await page.locator('#message').textContent(),/用时/);
    await fill('elapsed_seconds','186.231');
    await submit();
    await select('room_count','2');
    await select('requested_difficulty','normal');
    await submit();
    assert.equal(await page.locator('#count').textContent(),String(attempt));
  }
  const [download] = await Promise.all([page.waitForEvent('download'),page.locator('#save').click()]);
  const run = spawnSync(process.env.CAMPUS_PYTHON || 'python',
    ['-B','scripts/import_human_playtest.py','--input',await download.path()],{encoding:'utf8',windowsHide:true});
  assert.equal(run.status, 0);
  const stream = await download.createReadStream();
  let content = '';
  for await (const chunk of stream) content += chunk;
  const {records} = JSON.parse(content);
  assert.deepEqual(records.map(r=>r.repeat_attempt),[false,true]);
  assert.deepEqual(records.map(r=>r.elapsed_seconds),[186.231,186.231]);
  await page.locator('#undo').click();
  assert.equal(await page.locator('#count').textContent(),'1');
  await page.reload();
  assert.equal(await page.locator('#count').textContent(),'0');
  assert.equal(external.length,0);
  console.log(JSON.stringify({source:'synthetic UI to offline importer', initialAndAfterReload:0,
    saved:records.length,automaticallyRepeated:1,networkRequests:external.length,
    undo:true, importExit:run.status, humanParticipants:0, databaseWrites:0}));
} finally { await browser.close(); }
