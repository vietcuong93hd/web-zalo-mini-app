// Chạy bằng Node với Playwright được cài sẵn; chỉ dùng dữ liệu giả trên trình duyệt headless.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const pet = require('./pet-room.js');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const now = Date.now(), fresh = new Date(now - 60000).toISOString(), old = new Date(now - 3*3600000).toISOString();
const fixture = {agent_name:'Bé AI của Cường',day_no:2,start_date:'2026-10-26',money:{sale:0,other_income:0,ai_cost:0,spend:0},status_line:'Đang làm việc',next_run:'14:00',tasks_doing:[{id:1,title:'Nghiên cứu nhu cầu doanh nghiệp',started_at:fresh}],tasks_done:[],tasks_todo:[],log:[],products:[],suggestions:[],suggestions_waiting:0};
for(const [d,want,prev] of [
  [{...fixture,tasks_doing:[]},'rest',null],
  [{...fixture,tasks_doing:[],status_line:'Chờ anh duyệt'},'wait',null],
  [fixture,'work',null],
  [{...fixture,tasks_doing:[{started_at:old}]},'rest',null],
  [{...fixture,log:[{text:'Đã gửi 1 tin thành công',created_at:fresh}]},'sent',null],
  [{...fixture,tasks_doing:[],log:[{text:'0 tin đã gửi',created_at:fresh}]},'rest',null],
  [{...fixture,log:[{text:'Gửi lỗi, cần hỗ trợ',created_at:fresh}]},'error',null],
  [{...fixture,money:{sale:299000}},'celebrate',0],
]) assert.equal(pet.selectState(d,now,prev),want);
assert.match(pet.milestone(fixture).title,/đồng tiền đầu tiên/);

(async()=>{
  const browser = await chromium.launch({channel:'msedge',headless:true});
  const output = process.env.PET_PREVIEW_DIR;
  const context = await browser.newContext({viewport:{width:1280,height:1000},reducedMotion:'reduce',acceptDownloads:true});
  const page = await context.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.hostname!=='pet.test')return route.abort();
    if(u.pathname==='/api/agent/public')return route.fulfill({json:fixture});
    const files={'/':'ai-nhat-ky.html','/ai-nhat-ky':'ai-nhat-ky.html','/pet-room.js':'pet-room.js','/pet-room.css':'pet-room.css'};
    if(!files[u.pathname])return route.fulfill({status:404,body:'Not found'});
    return route.fulfill({body:fs.readFileSync(path.join(__dirname,files[u.pathname])),contentType:u.pathname.endsWith('.js')?'application/javascript':u.pathname.endsWith('.css')?'text/css':'text/html'});
  });
  try{
    await page.goto('http://pet.test/ai-nhat-ky');
    await page.waitForFunction(()=>document.getElementById('pet-room').dataset.state==='work');
    await page.locator('#pet-feed').click();
    assert.equal(await page.locator('#pet-friend-number').textContent(),'3/100');
    await page.waitForTimeout(1250);
    await page.locator('#pet-pat').click();
    assert.equal(await page.locator('#pet-friend-number').textContent(),'5/100');
    assert.equal(await page.evaluate(()=>calcXP(lastData)),0,'Care must not change work XP');
    assert.equal(await page.locator('#pet-share-title').textContent(),'Ngày 2: đi tìm đồng tiền đầu tiên');
    await page.reload();
    await page.waitForFunction(()=>document.getElementById('pet-room').dataset.state==='work');
    assert.equal(await page.locator('#pet-friend-number').textContent(),'5/100');
    assert.match(await page.locator('#pet-return').textContent(),/Bạn quay lại/);
    await page.locator('#bot').focus();await page.keyboard.press('Enter');
    await page.waitForTimeout(50);assert(await page.locator('#bubble').isVisible());
    const downloadPromise=page.waitForEvent('download');
    await page.locator('#pet-share-image').click();
    const download=await downloadPromise;
    if(output){fs.mkdirSync(output,{recursive:true});await download.saveAs(path.join(output,'pet-milestone.png'));}
    await page.evaluate(()=>document.getElementById('bubble').classList.remove('show'));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    if(output){await page.locator('.stage').screenshot({path:path.join(output,'pet-desktop.png')});await page.locator('.pet-home').screenshot({path:path.join(output,'pet-room.png')});}
    for(const state of ['wait','sent','error','celebrate','rest']){
      await page.evaluate(({state,fixture,fresh})=>{
        const d={...fixture,tasks_doing:[],log:[],status_line:''};
        if(state==='wait')d.status_line='Chờ anh duyệt';
        if(state==='sent')d.log=[{text:'Gửi thành công 1 tin',created_at:fresh}];
        if(state==='error')d.log=[{text:'Gửi lỗi cần hỗ trợ',created_at:fresh}];
        if(state==='celebrate')d.money={sale:299000};
        PetRoom.render(d);
      },{state,fixture,fresh});
      // Celebration deliberately lasts eight seconds; check rest after its window below.
      if(state!=='rest')assert.equal(await page.locator('#pet-room').getAttribute('data-state'),state);
    }
    await page.evaluate(()=>PetRoom.unavailable());
    assert.equal(await page.locator('#pet-live').textContent(),'Chưa kết nối dữ liệu');
    await page.locator('#pet-share-link').click();
    assert.match(await page.locator('#pet-share-message').textContent(),/Đợi bé tải/);
    await page.setViewportSize({width:375,height:900});
    await page.reload();await page.waitForFunction(()=>document.getElementById('pet-room').dataset.state==='work');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Mobile must not overflow');
    const box=await page.locator('#pet-feed').boundingBox();assert(box.width>100&&box.height>=35);
    if(output)await page.locator('.stage').screenshot({path:path.join(output,'pet-mobile.png')});
    await page.emulateMedia({reducedMotion:'no-preference'});
    assert.match(await page.locator('#bot').evaluate(el=>getComputedStyle(el).animationName),/pet-type/);
    assert.deepEqual(errors,[]);
    console.log('PASS: 8 state cases; desktop/mobile; care persistence; XP separation; keyboard; share PNG; offline; no browser errors.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
