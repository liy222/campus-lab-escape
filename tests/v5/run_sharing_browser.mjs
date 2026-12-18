// Independent TEMP/Synthetic UI route for local sharing and per-level ranking.
import fs from 'node:fs/promises';
import {checkDesktopArt,checkGeneratedArt} from './desktop_art.mjs';
import fsSync from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import net from 'node:net';
import {spawn} from 'node:child_process';
import {createRequire} from 'node:module';
import {createHash,randomUUID} from 'node:crypto';
const root=process.cwd(),base='http://127.0.0.1:8001';
const {chromium}=createRequire(path.join(root,'frontend/package.json'))('@playwright/test');
const coverOnly=process.argv.includes('--cover-only');const started=new Date().toISOString(),runId=randomUUID();
const out=path.join(process.env.V5_BROWSER_OUTPUT || path.join(root,'evidence/project/stages/v5-sharing-leaderboard/automated'),`${coverOnly?'browser-cover':'browser'}-${started.replace(/[:.]/g,'-')}-${runId.slice(0,8)}`);
await fs.mkdir(path.dirname(out), {recursive: true});
await fs.mkdir(out,{recursive:false});
const privateAuth=new WeakMap();const records=[],screenshots=[],issues=[],contexts=[];let server,browser,temp,plan,activePage,phase='setup',external=0,stopped=false;
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const check=(name,actual,expected,pass)=>{const row={name,actual,expected,pass:!!pass,phase,utc:new Date().toISOString()};records.push(row);fsSync.appendFileSync(path.join(out,'records.jsonl'),JSON.stringify(row)+'\n');if(!pass)throw Error(name);};
async function snap(page,name){await page.screenshot({path:path.join(out,name+'.png'),fullPage:true});screenshots.push(name+'.png');}
async function stable(page){await page.waitForFunction(()=>!document.querySelector('.v5-game[aria-busy="true"]'));}
async function close(page){const button=page.getByRole('button',{name:'关闭面板',exact:true});if(await button.isVisible().catch(()=>false))await button.click();await page.locator('.v5-overlay').waitFor({state:'hidden'});}
async function postUI(page,perform,suffix){const waiting=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname.endsWith(suffix));try{await perform();}catch(error){void waiting.catch(()=>{});throw error;}const response=await waiting;check('actual UI POST '+suffix,{status:response.status()},'2xx',response.ok());const body=await response.json();await stable(page);return body;}
async function readState(page,sid){return page.evaluate(async sid=>{const r=await fetch('/api/v2/sessions/'+sid+'/state');if(!r.ok)throw Error('Owned public state unavailable');return(await r.json()).data.visible_state;},sid);}
async function layout(page,label){const actual=await page.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));check('desktop no horizontal overflow '+label,actual,'scroll <= width',actual.scroll<=actual.width);}
async function createPage(width,height){const context=await browser.newContext({viewport:{width,height}});contexts.push(context);await context.route('**/*',async route=>{const request=route.request(),url=new URL(request.url());if(['data:','blob:'].includes(url.protocol))return route.continue();if(url.origin!==base){external++;return route.abort();}try{const response=await route.fetch({url:request.url().replace(base,'http://127.0.0.1:8002'),headers:{...request.headers(),host:'127.0.0.1:8001'}});await route.fulfill({response});}catch{await route.abort().catch(()=>{});}});const page=await context.newPage();page.setDefaultTimeout(15000);await page.goto(base);return page;}
async function register(page,name){await page.getByRole('button',{name:'第一次来？注册本地账户',exact:true}).click();await page.getByLabel('用户名（3–24位字母、数字或下划线）',{exact:true}).fill(name);await page.getByLabel('密码（12–128位）',{exact:true}).fill('Synthetic-Sharing-only!');const body=await postUI(page,()=>page.getByRole('button',{name:'注册并进入',exact:true}).click(),'/auth/register');privateAuth.set(page,{csrf:body.data.csrf_token,context:body.data.auth_context});await page.getByRole('heading',{name:'我的关卡',exact:true}).waitFor();}
async function workspace(page,view){await page.locator('.v5-workspace-tabs').getByRole('button',{name:view,exact:true}).click();await page.getByRole('heading',{name:view,exact:true}).waitFor();const busy=page.locator('.v5-shared-library');if(view!=='我的关卡')await page.locator('.v5-shared-library[aria-busy="false"]').waitFor();}
async function enter(page,button,share){const body=await postUI(page,()=>button.click(),`/shared-levels/${share}/sessions`);const state=body.data.visible_state;await page.locator('.v5-hotspots button:enabled').first().waitFor();await page.locator('[aria-label="计时挑战状态"][data-challenge-status="active"]').waitFor();check('shared challenge same definition',state.definition_hash,plan.definition_hash,state.definition_hash===plan.definition_hash);return state;}
async function play(page,state,actions){const sid=state.session_id;
 for(const entry of actions){const args=entry.arguments;await close(page);state=await readState(page,sid);
  const inspect=async obj=>{await postUI(page,()=>page.locator('.v5-hotspots button[data-object="'+obj.object_id+'"]').click(),`/sessions/${sid}/actions`);await page.getByRole('dialog',{name:obj.name,exact:true}).waitFor();state=await readState(page,sid);};
  if(entry.tool==='inspect'){await inspect(state.objects.find(o=>o.object_id===args.object_id));}
  else if(entry.tool==='move'){const exit=state.exits.find(e=>e.destination_id===args.destination_id);check('unlocked public exit',exit?.unlocked,true,exit?.unlocked===true);await postUI(page,()=>page.locator('.v5-exits button[data-destination="'+args.destination_id+'"]').click(),`/sessions/${sid}/actions`);}
  else if(entry.tool==='take'){const obj=state.objects.find(o=>o.actions.some(a=>a.tool==='take'&&a.arguments.item_id===args.item_id));await inspect(obj);await postUI(page,()=>page.getByRole('button',{name:'拿取',exact:true}).click(),`/sessions/${sid}/actions`);}
  else {const obj=state.objects.find(o=>o.target_id===args.target_id);await inspect(obj);
   if(entry.tool==='submit_code'){await page.getByLabel('输入你的推理',{exact:true}).fill(args.code);await postUI(page,()=>page.getByRole('button',{name:'提交密码',exact:true}).click(),`/sessions/${sid}/actions`);}
   else if(entry.tool==='use_item'){const item=state.inventory.find(i=>i.item_id===args.item_id);await postUI(page,()=>page.getByRole('button',{name:'使用 '+item.name,exact:true}).click(),`/sessions/${sid}/actions`);}
   else throw Error('Unexpected synthetic witness action');
  }
  state=await readState(page,sid);
 }
 return state;
}
async function completeWithAPISetup(page,state,share){
 const sid=state.session_id,auth=privateAuth.get(page);
 for(const entry of plan.witness.slice(0,-1)){
  const response=await page.evaluate(async({sid,entry,state,auth})=>{const r=await fetch('/api/v2/sessions/'+sid+'/actions',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':auth.csrf,'X-Auth-Context':auth.context},body:JSON.stringify({request_id:crypto.randomUUID(),revision:state.revision,generation:state.generation,tool:entry.tool,arguments:entry.arguments})});return{status:r.status,body:await r.json()};},{sid,entry,state,auth});
  check('Synthetic API prerequisite setup',{status:response.status,tool:entry.tool},'200; not a UI puzzle claim',response.status===200);state=response.body.data.visible_state;
 }
 await returnToWorkspace(page);await workspace(page,'我的参与');const card=page.locator('.v5-shared-card[data-share-id="'+share+'"]');await card.waitFor();const body=await postUI(page,()=>card.getByRole('button',{name:'继续计时挑战',exact:true}).click(),`/shared-levels/${share}/sessions`);state=body.data.visible_state;await page.locator('.v5-hotspots button:enabled').first().waitFor();
 return play(page,state,plan.witness.slice(-1));
}
async function returnToWorkspace(page){await close(page);await page.locator('.v5-play-nav').getByRole('button',{name:/我的参与|我的关卡/}).click();await page.locator('.v5-workspace-tabs').waitFor();}
async function demoPlaythrough(page,width){
 const witness=JSON.parse(await fs.readFile(path.join(temp,'demo-witness.json'),'utf8'));
 const button=name=>page.getByRole('button',{name,exact:true});
 const attempt=button('试玩示例关卡');
 await attempt.waitFor();
 const bounds=await attempt.boundingBox();
 check('demo visible without scrolling',bounds,'within viewport',bounds.y+bounds.height<=page.viewportSize().height);
 await layout(page,'dashboard '+width);
 await page.screenshot({path:path.join(out,'demo-start-'+width+'.png')});
 screenshots.push('demo-start-'+width+'.png');
 const requests=[];
 const observe=req=>{
   if(req.method()==='POST')requests.push({path:new URL(req.url()).pathname,key:'x-ai-api-key' in req.headers()});
 };
 page.on('request',observe);
 const session=await postUI(page,()=>attempt.click(),'/sessions');
 const sid=session.data.session_id;
 const act=locator=>postUI(page,()=>locator.click(),'/sessions/'+sid+'/actions');
 const inspect=id=>act(page.locator('.v5-hotspots [data-object="'+id+'"]'));
 await page.locator('.v5-hotspots button:enabled').first().waitFor();
 for(const {tool,arguments:args} of witness){
   if(tool==='inspect'||tool==='take'||tool==='move')await close(page);
   if(tool==='take'){
     await inspect('obj_key');
     await act(button('拿取'));
   }else if(tool==='inspect'){
     await inspect(args.object_id);
     await page.locator('.v5-overlay').waitFor();
     if(args.object_id==='obj_device_source'){
       const unrelated=await page.locator('.v5-object-actions button').count();
       check('no key operation on note',unrelated,0,unrelated===0);
     }
   }else if(tool==='use_item'){
     const use=page.locator('.v5-object-actions').getByRole('button',{name:/^使用 /});
     check('one key action on door',await use.count(),1,await use.count()===1);
     await act(use);
   }else if(tool==='move')await act(page.locator('.v5-exits [data-destination="'+args.destination_id+'"]'));
   else if(tool==='submit_code'){
     check('empty code disabled',await button('提交密码').isDisabled(),true,await button('提交密码').isDisabled());
     await page.getByLabel('输入你的推理',{exact:true}).fill(args.code);
     await act(button('提交密码'));
   }else if(tool==='rotate_circuit'){
     const [,row,col]=args.module_id;
     await act(page.locator('.v5-circuit-module').nth(Number(row)*3+Number(col)));
   }else if(tool==='submit_circuit'){
     await page.screenshot({path:path.join(out,'demo-circuit-'+width+'.png')});
     screenshots.push('demo-circuit-'+width+'.png');
     await act(button('检查线路'));
   }
   else if(tool==='submit_sequence'){
     const description=await page.locator('.v5-object-text').innerText();
     check('sequence uses discovered note names',!description.includes('fact_'),true,
       description.includes('望远镜机组清单 → 观测顺位卡')&&!description.includes('fact_'));
     const labels=await page.locator('[data-device-id]').allTextContents();
     check('four distinct device labels',labels,'设备 A–D',labels.sort().join('|')==='设备 A|设备 B|设备 C|设备 D');
     await layout(page,'sequence '+width);
     const submit=await button('提交顺序').boundingBox();
     check('sequence controls fit on screen',submit,'within viewport',submit.y+submit.height<=page.viewportSize().height);
     await page.screenshot({path:path.join(out,'demo-sequence-'+width+'.png')});
     screenshots.push('demo-sequence-'+width+'.png');
     for(const id of args.device_ids)await button('设备 '+id.slice(-1).toUpperCase()).click();
     await act(button('提交顺序'));
   }else throw Error('Unexpected demo action');
 }
 await page.locator('.v5-victory').waitFor();
 await returnToWorkspace(page);
 const resumed=await postUI(page,()=>button('查看示例结算').click(),'/sessions');
 await page.locator('.v5-victory').waitFor();
 page.off('request',observe);
 check('reopen completed demo retains session',resumed.data.session_id===sid,true,resumed.data.session_id===sid);
 check('no generation or model key on demo',requests.length,'offline only',
   requests.every(req=>!req.key&&!req.path.includes('level-generations')&&!req.path.includes('companion')));
 await returnToWorkspace(page);
}
try{
 const port=net.createServer();await new Promise((resolve,reject)=>{port.once('error',reject);port.listen(8002,'127.0.0.1',()=>port.close(resolve));});
 if(coverOnly){const index=process.argv.indexOf('--resume-from');if(index<0)throw Error('Explicit prior result required');const previous=JSON.parse(await fs.readFile(process.argv[index+1],'utf8'));if(previous.exit_code!==0||!previous.owned_server_stopped)throw Error('Only completed owned browser result may be reused');temp=path.resolve(previous.owned_temp);if(!temp.startsWith(path.resolve(os.tmpdir())+path.sep)||!path.basename(temp).startsWith('campus-sharing-browser-'))throw Error('Invalid owned TEMP');await fs.access(path.join(temp,'game-v5.sqlite'));}else temp=await fs.mkdtemp(path.join(os.tmpdir(),'campus-sharing-browser-'));
 server=spawn(process.env.CAMPUS_PYTHON || process.env.PYTHON || 'python',['-B','-X','utf8','-m','uvicorn','tests.v5.sharing_fixture_server:app','--host','127.0.0.1','--port','8002','--no-access-log'],{cwd:root,env:{...process.env,SHARING_FIXTURE_TEMP:temp,SQLITE_PATH:path.join(temp,'game-v5.sqlite'),GAMEPLAY_VERSION:'v5',AI_PROVIDER:'mock',PYTHONDONTWRITEBYTECODE:'1',...(coverOnly?{SHARING_REUSE_TEMP:'1'}:{})},stdio:'ignore',windowsHide:true});
 let ready=false;for(let i=0;i<100&&!ready;i++){ready=await new Promise(resolve=>{const r=http.get({hostname:'127.0.0.1',port:8002,path:'/health',headers:{host:'127.0.0.1:8001'}},res=>{res.resume();resolve(res.statusCode===200);});r.on('error',()=>resolve(false));r.setTimeout(700,()=>r.destroy());});if(!ready)await pause(100);}check('owned fixture ready',ready,true,ready);
 plan=JSON.parse(await fs.readFile(path.join(temp,'synthetic-witness.json'),'utf8'));browser=await chromium.launch({headless:true,channel:process.env.CAMPUS_BROWSER_CHANNEL||'chrome'});
 if(coverOnly){
  phase='cover-only';const page=await createPage(1280,720);activePage=page;await page.getByLabel('用户名（3–24位字母、数字或下划线）',{exact:true}).fill('share_beta_1280');await page.getByLabel('密码（12–128位）',{exact:true}).fill('Synthetic-Sharing-only!');await postUI(page,()=>page.getByRole('button',{name:'登录',exact:true}).click(),'/auth/login');await workspace(page,'我的参与');const cover=page.locator('.v5-shared-card .v5-level-cover').first();await cover.waitFor();
  const result=await cover.evaluate(async element=>{const css=getComputedStyle(element).backgroundImage,match=css.match(/^url\(["']?(.*?)["']?\)$/);if(!match)throw Error('Missing cover URL');const url=new URL(match[1],location.href);if(url.origin!==location.origin)throw Error('External cover denied');const response=await fetch(url.href);const bytes=(await response.arrayBuffer()).byteLength;const image=new Image();image.src=url.href;await image.decode();return{url:url.pathname,http_status:response.status,content_type:response.headers.get('content-type'),bytes,natural_width:image.naturalWidth,natural_height:image.naturalHeight,background_size:getComputedStyle(element).backgroundSize};});check('actual selected cover HTTP and decoded image',result,'200 image with positive dimensions',result.http_status===200&&result.bytes>0&&result.natural_width>0&&result.natural_height>0);await pause(250);await snap(page,'shared-cover-loaded-1280');
 }else{
 for(const [width,height]of [[1280,720],[1920,1080]]){
  phase='author-'+width;const a=await createPage(width,height),b=await createPage(width,height);const author='share_author_'+width,beta='share_beta_'+width;await register(a,author);await register(b,beta);activePage=a;
  phase='demo-'+width;activePage=b;await demoPlaythrough(b,width);
  phase='author-'+width;activePage=a;await checkDesktopArt(a,width,check,snap);
  const key=a.getByLabel(/本次生成的模型 API Key/);if(!process.argv.includes('--after-key-check')){await key.fill('SYNTHETIC-SHARING-ONLY');await workspace(a,'共享大厅');await workspace(a,'我的关卡');check('switching to shared view clears generation Key',await key.inputValue()==='',true,await key.inputValue()==='');}
  const form=a.locator('.v5-generator');check('three actual generation selectors',await form.locator('select').count(),3,await form.locator('select').count()===3);await form.locator('select').nth(0).selectOption('图书馆档案');await form.locator('select').nth(1).selectOption('1');await form.locator('select').nth(2).selectOption('easy');check('selected Synthetic one easy room',{rooms:await form.locator('select').nth(1).inputValue(),difficulty:await form.locator('select').nth(2).inputValue()},{rooms:'1',difficulty:'easy'},await form.locator('select').nth(1).inputValue()==='1'&&await form.locator('select').nth(2).inputValue()==='easy');await key.fill('SYNTHETIC-SHARING-ONLY');await postUI(a,()=>a.getByRole('button',{name:/^生成关卡/}).click(),'/level-generations');
  const privateCard=a.locator('.v5-level-card').filter({has:a.getByRole('heading',{name:'Synthetic · 图书馆共享挑战',exact:true})});await privateCard.waitFor();const lid=await privateCard.getAttribute('data-level-id');const publication=await postUI(a,()=>privateCard.getByRole('button',{name:'发布关卡',exact:true}).click(),`/levels/${lid}/sharing`),share=publication.data.sharing.share_id;
  await layout(a,'published '+width);await snap(a,'published-'+width);
  let authorState=await enter(a,privateCard.getByRole('button',{name:'参加计时挑战',exact:true}),share);await checkGeneratedArt(a,width,check,snap);const authorBackground=await a.locator('.v5-scene').getAttribute('data-background');authorState=await completeWithAPISetup(a,authorState,share);check('author actual UI finished',authorState.challenge.status,'finished',authorState.status==='won'&&authorState.challenge.is_author&&authorState.challenge.status==='finished');await snap(a,'author-finished-'+width);await returnToWorkspace(a);
  phase='participant-'+width;activePage=b;await workspace(b,'共享大厅');const card=b.locator('.v5-shared-card[data-share-id="'+share+'"]');await card.waitFor();await layout(b,'hall '+width);await snap(b,'hall-'+width);
  await card.getByRole('button',{name:'查看排行榜',exact:true}).click();const boardDialog=b.locator('.v5-leaderboard-dialog[open]');await boardDialog.getByRole('table').waitFor();check('other account author row not marked own',await boardDialog.locator('tr[data-is-own="true"]').count(),0,await boardDialog.locator('tr[data-is-own="true"]').count()===0);await boardDialog.getByRole('button',{name:'关闭排行榜',exact:true}).click();
  let state=await enter(b,card.getByRole('button',{name:'开始计时挑战',exact:true}),share);const startedAt=state.challenge.started_at;check('same theme image across accounts',await b.locator('.v5-scene').getAttribute('data-background'),authorBackground,await b.locator('.v5-scene').getAttribute('data-background')===authorBackground);check('participant starts clean own progress',state.clues.length,0,state.clues.length===0&&!state.challenge.is_author);
  await b.getByRole('button',{name:'进度与存档',exact:true}).click();await b.getByLabel('存档名称',{exact:true}).fill('Synthetic early');await postUI(b,()=>b.getByRole('button',{name:'保存新时刻',exact:true}).click(),`/sessions/${state.session_id}/saves`);await close(b);
  state=await play(b,state,plan.witness.slice(0,1));await b.getByRole('button',{name:'进度与存档',exact:true}).click();const slot=b.locator('.v5-save').filter({has:b.getByRole('heading',{name:'Synthetic early',exact:true})});await slot.getByRole('button',{name:'读取',exact:true}).click();await postUI(b,()=>b.getByRole('button',{name:'确认读取',exact:true}).click(),'/restore');await close(b);state=await readState(b,state.session_id);check('same round restore remains active and clock origin unchanged',{status:state.challenge.status,started_at_same:state.challenge.started_at===startedAt,clues:state.clues.length},{status:'active',started_at_same:true,clues:0},state.challenge.status==='active'&&state.challenge.started_at===startedAt&&state.clues.length===0);
  await layout(b,'challenge '+width);await snap(b,'challenge-restored-'+width);state=await completeWithAPISetup(b,state,share);check('participant actual UI finished and elapsed is server integer',{status:state.challenge.status,elapsed_integer:Number.isInteger(state.challenge.elapsed_ms)},'finished integer',state.status==='won'&&state.challenge.status==='finished'&&Number.isInteger(state.challenge.elapsed_ms));
  await b.getByRole('button',{name:'排行榜',exact:true}).click();await b.getByRole('region',{name:'通关排行榜',exact:true}).getByRole('table').waitFor();const own=b.getByRole('region',{name:'通关排行榜',exact:true}).locator('tr[data-is-own="true"]');check('own row is current account',await own.innerText(),beta,(await own.innerText()).includes(beta)&&!(await own.innerText()).includes(author));await layout(b,'leaderboard '+width);await snap(b,'leaderboard-'+width);await close(b);
  const details=b.locator('.v5-overlay .v5-calibration-details');
  await b.getByRole('button',{name:'排行榜',exact:true}).click();
  await details.waitFor();
  check('technical details start collapsed',await details.evaluate(node=>node.open),false,!await details.evaluate(node=>node.open));
  await details.locator('summary').click();
  await details.locator('[data-evidence-status]').waitFor();
  await close(b);
  await returnToWorkspace(b);
  const joined=b.locator('.v5-shared-card[data-share-id="'+share+'"]');
  await postUI(b,()=>joined.getByRole('button',{name:'查看结算',exact:true}).click(),'/sessions');
  await b.locator('.v5-victory').waitFor();
  await b.getByRole('button',{name:'重开挑战',exact:true}).click();await postUI(b,()=>b.getByRole('button',{name:'确认重新开始',exact:true}).click(),'/reset');state=await readState(b,state.session_id);check('restart begins clean active attempt',state.challenge.status,'active',state.challenge.status==='active'&&state.status==='playing');
  await b.getByRole('button',{name:'进度与存档',exact:true}).click();
  await slot.getByRole('button',{name:'读取',exact:true}).click();
  await postUI(b,()=>b.getByRole('button',{name:'确认读取',exact:true}).click(),'/restore');
  await close(b);
  await b.locator('[data-challenge-status="practice"]').waitFor();
  await returnToWorkspace(b);
  await joined.getByRole('button',{name:'继续练习',exact:true}).waitFor();
  phase='cancel-'+width;activePage=a;await workspace(a,'我的关卡');const authorCard=a.locator('.v5-level-card[data-level-id="'+lid+'"]');await postUI(a,()=>authorCard.getByRole('button',{name:'取消共享',exact:true}).click(),`/levels/${lid}/sharing`);
  await workspace(b,'共享大厅');await b.getByRole('button',{name:'刷新共享关卡',exact:true}).click();await b.locator('.v5-shared-card[data-share-id="'+share+'"]').waitFor({state:'hidden'});await workspace(b,'我的参与');const retained=b.locator('.v5-shared-card[data-share-id="'+share+'"]');await retained.waitFor();check('cancel keeps existing participant usable',await retained.innerText(),'cancelled + practice',(await retained.innerText()).includes('已取消共享')&&await retained.getByRole('button',{name:'继续练习',exact:true}).isEnabled());await layout(b,'cancelled '+width);await snap(b,'cancelled-joined-'+width);
  await postUI(b,()=>retained.getByRole('button',{name:'继续练习',exact:true}).click(),'/sessions');
  await b.locator('[data-challenge-status="practice"]').waitFor();
 }
 }
 check('no external requests',external,0,external===0);
}catch(error){issues.push({phase,type:error.constructor.name,locator_diagnostic:/^locator\./.test(error.message)&&!/(cookie|authorization|header|token)/i.test(error.message.split('\n')[0])?error.message.split('\n')[0].slice(0,220):null,reason:records.at(-1)?.pass===false?records.at(-1).name:'Controller did not complete; no raw request log recorded'});try{if(activePage)await snap(activePage,'execution-stop');}catch{}}
finally{
 for(const context of contexts){await context.unrouteAll({behavior:'ignoreErrors'}).catch(()=>{});await context.close().catch(()=>{});}await browser?.close();
 if(server){stopped=await new Promise(resolve=>{if(server.exitCode!==null||server.signalCode!==null)return resolve(true);server.once('close',()=>resolve(true));server.kill();setTimeout(()=>resolve(false),4000);});}
 const exit=issues.length||!stopped?1:0;
 const source={};for(const file of ['tests/v5/run_sharing_browser.mjs','tests/v5/desktop_art.mjs','backend/app/domain/demo_level.py','backend/app/domain/generated.py','frontend/src/v5/GeneratedObjectPanel.tsx','frontend/src/v5/generatedPresentation.ts','frontend/src/v5/v5.css','frontend/src/v5/client.ts','frontend/src/v5/GenerationForm.tsx','tests/v5/sharing_fixture_server.py','backend/app/storage/sharing.py','backend/app/storage/v5.py','backend/app/storage/sqlite.py','backend/app/storage/saves.py','backend/app/api/v5.py','frontend/src/v5/Workspace.tsx','frontend/src/v5/GeneratedPlay.tsx','frontend/src/v5/SharedLibrary.tsx','frontend/src/v5/Leaderboard.tsx','frontend/src/v5/ChallengeBanner.tsx','frontend/dist-v5/index.html'])try{source[file]=createHash('sha256').update(await fs.readFile(path.join(root,file))).digest('hex');}catch{source[file]=null;}
 await fs.writeFile(path.join(out,'result.json'),JSON.stringify({command:'node tests/v5/run_sharing_browser.mjs'+(coverOnly?' --cover-only --resume-from '+process.argv[process.argv.indexOf('--resume-from')+1]:process.argv.includes('--after-key-check')?' --after-key-check':''),reused_key_check:process.argv.includes('--after-key-check')?'../browser-2026-11-04T13-45-35-064Z-5d4a62aa/result.json':null,run_id:runId,browser_channel:process.env.CAMPUS_BROWSER_CHANNEL||'chrome',started,ended:new Date().toISOString(),exit_code:exit,records,issues,screenshots,source,owned_temp:temp?path.basename(temp):null,owned_server_stopped:stopped,paid_calls:0,player8001_contacted:false,limits:[...(coverOnly?['Only cancelled joined card cover; same SharedLibrary component and unchanged URL; no new publication/join/game/score']:[]),'Synthetic fixed definition and injected companion; no real model quality claim','Private demo uses UI controls with the fixed witness. Shared one-room fixture uses API setup before UI exit plus UI save/restore and practice checks.','Desktop 1280x720 and 1920x1080 only','AI QA; human acceptance pending']},null,2)+'\n',{flag:'wx'});console.log(JSON.stringify({output:path.relative(root,out),exit_code:exit,records:records.length,issues}));process.exitCode=exit;
}
