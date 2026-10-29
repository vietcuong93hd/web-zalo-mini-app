/* CNV·GOTCHI — thú ảo pixel. Trạng thái bé lấy từ nhật ký công khai thật; cho ăn / chơi / đèn chỉ lưu trên máy người xem. */
(function(root){
  'use strict';
  const labels={work:['Đang làm nhiệm vụ','Bé đang gõ phím: tìm khách, soạn tin chờ anh Cường duyệt.'],wait:['Đang chờ anh Cường','Bé làm xong phần mình, đợi anh duyệt bước tiếp theo.'],sent:['Vừa gửi tin xong!','Nhật ký vừa ghi nhận tin gửi thành công cho khách.'],error:['Cần anh Cường giúp','Bé gặp một điểm nghẽn, đã báo anh xử lý.'],celebrate:['Có tiền thật về rồi!','Số tiền đã xác nhận vừa tăng. Bé nhảy múa ăn mừng!'],rest:['Đang đi dạo','Chưa có việc mới. Bé tranh thủ đi dạo quanh màn hình.'],sleep:['Đang ngủ','Ngoài giờ làm việc. Khò khò… sáng mai bé chạy tiếp.']};
  function income(d){return Number(d?.money?.sale||0)+Number(d?.money?.other_income||0);}
  function selectState(d,now,previousIncome){
    const time=now||Date.now();
    if(previousIncome!==null&&previousIncome!==undefined&&income(d)>previousIncome)return 'celebrate';
    const recent=(d.log||[]).filter(e=>{const age=time-Date.parse(e.created_at);return age>=-60000&&age<20*60000;});
    const newest=recent[0];
    if(newest){const text=newest.text||'';
      if(/(?:bị chặn|gửi lỗi|không kết nối|cần.*hỗ trợ|gặp lỗi)/i.test(text))return 'error';
      if(!/(?:chưa gửi|không gửi|0 tin|gửi 0)/i.test(text)&&/(?:đã gửi|gửi thành công|gửi [1-9]\d* tin)/i.test(text))return 'sent';
    }
    if((d.tasks_doing||[]).some(t=>{const age=time-Date.parse(t.started_at);return age>=-60000&&age<2*3600000;}))return 'work';
    if(/chờ|đợi/i.test(d.status_line||''))return 'wait';
    return 'rest';
  }
  function milestone(d){
    const cash=income(d),done=(d.tasks_done||[]).length,day=Math.max(1,Number(d.day_no)||1);
    if(cash>0)return {title:'Bé đã nhận '+cash.toLocaleString('vi-VN')+'đ',detail:'Tiền đã xác nhận · ngày thứ '+day};
    if(done)return {title:'Đã hoàn thành '+done+' nhiệm vụ gần đây',detail:'Ngày thứ '+day+' · vẫn đang tìm đồng tiền đầu tiên'};
    return {title:'Ngày '+day+': đi tìm đồng tiền đầu tiên',detail:'Tiền đã xác nhận: 0đ · cùng theo dõi bé tiến bộ nhé'};
  }
  const TZ='Asia/Ho_Chi_Minh';
  const vnDay=t=>new Intl.DateTimeFormat('en-CA',{timeZone:TZ}).format(t);
  /** Số tin đã gửi hôm nay (cộng các dòng nhật ký "gửi N tin") và số lượt làm việc hôm nay. */
  function today(d,now){
    const day=vnDay(now||Date.now());let sent=0,runs=0;
    for(const e of d.log||[]){
      if(vnDay(Date.parse(e.created_at))!==day)continue;
      if(e.kind==='work')runs++;
      const m=/gửi\s+(\d+)\s+tin/i.exec(e.text||'');if(m&&!/chưa gửi|không gửi/i.test(e.text))sent+=Number(m[1]);
    }
    return {sent,runs};
  }
  const api={selectState,milestone,income,today};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  if(!root.document)return;
  root.PetRoom=api;

  const $=id=>document.getElementById(id),room=$('pet-room'),cv=$('lcd');
  if(!room||!cv)return;
  const g=cv.getContext('2d'),W=48,H=40;
  const C={bg:'#a7bb74',ghost:'#97aa66',ink:'#1d2611'},CN={bg:'#3c4626',ghost:'#465230',ink:'#b9cc84'};
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const read=(k,f)=>{try{return JSON.parse(localStorage.getItem(k))??f;}catch{return f;}};
  const save=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v));}catch{}};
  const sfx=n=>{try{if(typeof beep==='function'&&typeof SFX!=='undefined'&&SFX[n])beep(SFX[n]);}catch{}};
  const talk=t=>{if(typeof root.say==='function')root.say(t,3000);};

  let data=null,previous=null,partyUntil=0,greeted=false,visit=read('pet-last-visit',null);
  let friend=Math.max(0,Math.min(100,Number(read('pet-friend',0))||0));
  let mood=Math.max(0,Math.min(5,Number(read('pet-mood',3))));
  let light=read('pet-light','on');
  let state='rest',action=null,actionT=0,frame=0,px=16,dir=1,bug=null,game=null;

  /* ── vẽ pixel ── */
  let pal=C;
  const P=(x,y,w=1,h=1)=>{g.fillStyle=pal.ink;g.fillRect(x|0,y|0,w,h);};
  const Gh=(x,y,w=1,h=1)=>{g.fillStyle=pal.ghost;g.fillRect(x|0,y|0,w,h);};
  const CL=(x,y,w=1,h=1)=>{g.fillStyle=pal.bg;g.fillRect(x|0,y|0,w,h);};
  function sprite(rows,x,y,on=true){rows.forEach((r,j)=>{for(let i=0;i<r.length;i++)if(r[i]==='#')(on?P:Gh)(x+i,y+j);});}
  const ICON={
    food:['..###..','.#####.','##.#.##','#######','#.###.#','#.....#','.#####.'],
    game:['..###..','.#...#.','#.#.#.#','#..#..#','#.#.#.#','.#...#.','..###..'],
    light:['..###..','.#...#.','.#...#.','.#...#.','..###..','..#.#..','..###..'],
    alert:['...#...','..###..','..#.#..','.##.##.','.##.##.','#######','...#...'],
  };
  const FOOD=['.###.','#####','##.##','#####','.###.'],HEART=['.#.#.','#####','#####','.###.','..#..'],
    MAIL=['#######','##...##','#.#.#.#','#..#..#','#######'],COIN=['.##.','#..#','#..#','.##.'],
    BUG=['#...#','.###.','#####','.###.','#.#.#'],ZZ=['###','..#','.#.','###'],Q=['.##.','#..#','..#.','.#..','....','.#..'],
    EX=['#','#','#','.','#'],LAPTOP=['.#######.','.#.....#.','.#.....#.','.#######.','#########'];

  function stage(){
    try{if(data&&typeof calcXP==='function'&&typeof levelOf==='function')return levelOf(calcXP(data)).lv;}catch{}
    return 1;
  }
  /** Bé AI: đầu màn hình + ăng-ten; từ Lv3 có thân và cà vạt. */
  function pet(x,y,o){
    const lv=stage(),adult=lv>=3,w=16,h=12;
    const by=y+(o.bob||0);
    // ăng-ten
    P(x+7,by-3,2,3);(o.ant?P:CL)(x+6,by-5,4,2);if(!o.ant)Gh(x+6,by-5,4,2);
    // đầu
    P(x+1,by,w-2,1);P(x+1,by+h-1,w-2,1);P(x,by+1,1,h-2);P(x+w-1,by+1,1,h-2);
    // mắt
    const ex=x+4,ex2=x+w-6,ey=by+4;
    if(o.eyes==='closed'){P(ex,ey+2,3,1);P(ex2-1,ey+2,3,1);}
    else if(o.eyes==='happy'){P(ex,ey+1);P(ex+1,ey);P(ex+2,ey+1);P(ex2-1,ey+1);P(ex2,ey);P(ex2+1,ey+1);}
    else if(o.eyes==='x'){P(ex,ey);P(ex+2,ey);P(ex+1,ey+1);P(ex,ey+2);P(ex+2,ey+2);P(ex2-1,ey);P(ex2+1,ey);P(ex2,ey+1);P(ex2-1,ey+2);P(ex2+1,ey+2);}
    else if(o.eyes==='side'){const s=o.look||1;P(ex+(s>0?1:0),ey,2,3);P(ex2+(s>0?1:-1),ey,2,3);}
    else{P(ex,ey,2,3);P(ex2,ey,2,3);}
    // má
    Gh(x+2,by+8,2,1);Gh(x+w-4,by+8,2,1);
    // miệng
    const mx=x+6,my=by+8;
    if(o.mouth==='open')P(mx+1,my,2,2);
    else if(o.mouth==='chew')P(mx,my+1,4,1);
    else if(o.mouth==='sad'){P(mx,my+1);P(mx+1,my,2,1);P(mx+3,my+1);}
    else if(o.mouth==='flat')P(mx,my,4,1);
    else{P(mx,my);P(mx+1,my+1,2,1);P(mx+3,my);}
    const arm=o.arms||'down';
    if(adult){
      const tx=x+3,ty=by+h;
      P(tx,ty,10,1);P(tx,ty+6,10,1);P(tx,ty,1,7);P(tx+9,ty,1,7);
      P(tx+4,ty+1,2,1);P(tx+4,ty+2,2,3);Gh(tx+4,ty+5,2,1); // cà vạt
      if(arm==='up'){P(tx-2,ty-3,1,3);P(tx-1,ty,1,1);P(tx+11,ty-3,1,3);P(tx+10,ty,1,1);}
      else if(arm==='type'){const k=o.k?1:0;P(tx-1,ty+2,1,2);P(tx-1,ty+4-k,3,1);P(tx+10,ty+2,1,2);P(tx+8,ty+3+k,3,1);}
      else{P(tx-1,ty+1,1,4);P(tx+10,ty+1,1,4);}
      const st=o.step?1:0;P(tx+2,ty+7,2,2-st);P(tx+6,ty+7,2,1+st);
    }else{
      if(arm==='up'){P(x-2,by+2,1,3);P(x-1,by+5);P(x+w+1,by+2,1,3);P(x+w,by+5);}
      else if(arm==='type'){const k=o.k?1:0;P(x-1,by+8+k,2,1);P(x+w-1,by+9-k,2,1);}
      else{P(x-1,by+6,1,3);P(x+w,by+6,1,3);}
      const st=o.step?1:0;P(x+4,by+h,2,2-st);P(x+w-6,by+h,2,1+st);
    }
    return {w,h:adult?h+9:h+2};
  }
  function icons(){
    const lit={food:action?.kind==='feed'||!!bug,game:!!game,light:light==='off',alert:state==='error'||!!bug};
    let i=0;for(const k of ['food','game','light','alert'])sprite(ICON[k],3+i++*12,0,lit[k]);
    Gh(0,8,W,1);
  }
  const floorY=()=>stage()>=3?37:38;

  function draw(){
    frame++;pal=light==='off'?CN:C;
    g.fillStyle=pal.bg;g.fillRect(0,0,W,H);
    icons();
    const t=frame,fy=floorY(),petTop=fy-(stage()>=3?21:14);
    Gh(0,H-1,W,1);
    if(bug&&!game){sprite(BUG,bug.x,H-6+(t%4<2?0:-1));}
    const asleep=light==='off'||state==='sleep';
    // trò chơi đoán hướng
    if(game){
      const g2=game;
      if(g2.phase==='ask'){pet(16,petTop,{bob:t%8<4?0:1,ant:t%6<3,eyes:'open'});sprite(Q,3,petTop+2);sprite(Q,41,petTop+2);}
      else{const win=g2.last===g2.turn;pet(16,petTop,{eyes:win?'happy':'x',mouth:win?'smile':'sad',arms:win?'up':'down',look:g2.turn,bob:win&&t%4<2?-2:0});
        sprite(g2.turn<0?['..#','.##','###','.##','..#']:['#..','##.','###','##.','#..'],g2.turn<0?3:42,petTop+4);}
      for(let i=0;i<5;i++)(i<g2.score?P:Gh)(12+i*5,H-1,3,1);
      return;
    }
    if(asleep){
      pet(16,petTop,{eyes:'closed',mouth:'flat',bob:t%16<8?0:1});
      const z=(t>>2)%12;if(petTop-2-z>9)sprite(ZZ,36+(z>>2),petTop-2-z);if(z>5&&petTop-8-(z-6)>9)sprite(ZZ,42,petTop-8-(z-6));
      return;
    }
    const a=action;
    if(a&&a.kind==='feed'){
      const k=t-a.t0;
      if(k<10)sprite(FOOD,Math.min(W-6,px+18),9+k*1.5);
      const chew=k>=10&&k<26;
      pet(px,petTop,{mouth:chew?(k%4<2?'open':'chew'):'smile',eyes:chew?'happy':'open',ant:true});
      if(k>=26&&k<40)sprite(HEART,px+5,Math.max(9,petTop-8-((k-26)>>1)));
      if(k>44)action=null;return;
    }
    if(a&&a.kind==='pat'){
      const k=t-a.t0;pet(px,petTop,{eyes:'happy',arms:'up',bob:k%6<3?-3:0,ant:true});
      sprite(HEART,Math.max(0,px-6),Math.max(9,petTop-4-(k>>2)));sprite(HEART,Math.min(W-5,px+18),Math.max(9,petTop-2-(k>>2)));
      if(k>18)action=null;return;
    }
    if(a&&a.kind==='clean'){
      const k=t-a.t0;pet(px,petTop,{eyes:'happy',arms:'up',bob:k%4<2?-1:0});
      for(let i=0;i<4;i++)Gh((k*3+i*11)%W,H-10+((i*7+k)%8));
      if(k>16)action=null;return;
    }
    switch(state){
      case 'work':{
        pet(3,petTop,{arms:'type',k:t%2,eyes:t%20<18?'open':'closed',ant:t%4<2,mouth:'flat'});
        sprite(LAPTOP,W-11,fy-5);for(let i=0;i<3;i++)if((t>>1)%4>i)P(W-8+i*2,fy-4);
        for(let i=0;i<3;i++){const yy=fy-8-((t+i*5)%14);if(yy>9)P(W-12+i*4+(t+i)%2,yy);}
        break;}
      case 'sent':{
        pet(3,petTop,{eyes:'happy',arms:'up',bob:t%6<3?-2:0,ant:true});
        const k=t%20;sprite(MAIL,22+k*1.3,petTop+6-Math.sin(k/3)*4);break;}
      case 'celebrate':{
        pet(16,petTop,{eyes:'happy',arms:'up',bob:t%4<2?-3:0,ant:t%2,step:t%2});
        for(let i=0;i<5;i++)sprite(COIN,(i*10+3)%44,9+((t*2+i*9)%26));break;}
      case 'error':{
        const sh=t%4<2?-1:1;pet(16+sh,petTop,{eyes:'x',mouth:'sad'});
        if(t%8<5)sprite(EX,40,Math.max(10,petTop-3));break;}
      case 'wait':{
        pet(16,petTop,{eyes:t%24<22?'side':'closed',look:t%32<16?-1:1,mouth:'flat',bob:t%12<6?0:1});
        for(let i=0;i<3;i++)if((t>>2)%4>i)P(37+i*3,Math.max(10,petTop-2));break;}
      default:{ // đi dạo
        if(t%3===0){px+=dir;if(px<2||px>W-19||Math.random()<.04)dir=-dir;px=Math.max(2,Math.min(W-19,px));}
        pet(px,petTop,{eyes:t%30<28?'open':'closed',look:dir,step:t%4<2,bob:t%4<2?0:-1,ant:t%10<5});
      }
    }
  }
  let last=0;
  (function loop(ts){requestAnimationFrame(loop);if(document.hidden)return;if(ts-last<(reduced?500:160))return;last=ts;draw();})(0);

  /* ── chỉ số ── */
  const hearts=(el,n)=>{el.innerHTML=Array.from({length:5},(_,i)=>`<i class="${i<n?'on':''}"></i>`).join('');};
  function meters(){
    const now=Date.now(),td=data?today(data,now):{sent:0,runs:0};
    hearts($('m-food'),Math.min(5,Math.ceil(td.sent/4)));$('m-food-n').textContent=td.sent+'/20 tin';
    hearts($('m-energy'),Math.min(5,td.runs));$('m-energy-n').textContent=td.runs+' lượt';
    hearts($('m-mood'),mood);$('m-mood-n').textContent=['Buồn','Hơi buồn','Ổn','Vui','Rất vui','Hạnh phúc'][mood];
    $('pet-friend-number').textContent=friend+'/100';$('pet-friend-fill').style.width=friend+'%';
    const lv=stage();$('tama-stage').textContent=lv>=6?'Trưởng thành · Lv'+lv:lv>=3?'Thiếu niên · Lv'+lv:'Bé con · Lv'+lv;
  }
  function setMood(d){mood=Math.max(0,Math.min(5,mood+d));save('pet-mood',mood);}
  function addFriend(n){friend=Math.min(100,friend+n);save('pet-friend',friend);}
  function showState(){
    const key=light==='off'?'sleep':state;
    $('pet-state-name').textContent=labels[key][0];$('pet-state-note').textContent=labels[key][1];
  }
  function labelsBtn(){
    $('btn-a').querySelector('small').textContent=game?'◀ Trái':bug?'Dọn bug':'Cho ăn';
    $('btn-b').querySelector('small').textContent=game?'Thoát':'Chơi';
    $('btn-c').querySelector('small').textContent=game?'Phải ▶':light==='off'?'Bật đèn':'Tắt đèn';
  }
  room.dataset.light=light;

  /* ── nút bấm ── */
  function press(id){const b=$(id);b.classList.add('press');setTimeout(()=>b.classList.remove('press'),120);}
  function guess(side){
    if(!game||game.phase!=='ask')return;
    game.turn=Math.random()<.5?-1:1;game.last=side;game.phase='show';
    if(side===game.turn){game.score++;sfx('coin');}else sfx('jump');
    game.round++;
    setTimeout(()=>{
      if(!game)return;
      if(game.round>=5){
        const s=game.score;game=null;labelsBtn();
        if(s>=3){setMood(2);addFriend(4);talk('Thắng '+s+'/5! Vui quá, chơi nữa nhé 🎉');sfx('unlock');}
        else{setMood(1);addFriend(2);talk('Được '+s+'/5, lần sau bé đoán giỏi hơn 😅');}
        meters();
      }else game.phase='ask';
    },reduced?400:1100);
  }
  $('btn-a').addEventListener('click',()=>{press('btn-a');
    if(game)return guess(-1);
    if(light==='off')return talk('Tối quá, bật đèn lên đã nhé 💡');
    if(bug){bug=null;action={kind:'clean',t0:frame};setMood(1);addFriend(2);talk('Hết bug rồi! Cảm ơn bạn đã dọn 🧹');sfx('send');labelsBtn();meters();return;}
    if(action)return;
    action={kind:'feed',t0:frame};setMood(1);addFriend(3);sfx('coin');
    talk('Bánh ngon quá! Nhưng bé chỉ thật sự no khi gửi đủ 20 tin cho khách 🍙');meters();
  });
  $('btn-b').addEventListener('click',()=>{press('btn-b');
    if(game){game=null;labelsBtn();talk('Thôi để lúc khác chơi tiếp nha!');return;}
    if(light==='off')return talk('Bé đang ngủ, bật đèn rồi chơi nhé 😴');
    game={phase:'ask',round:0,score:0,turn:1,last:0};labelsBtn();sfx('jump');
    talk('Đoán xem bé quay bên nào? Bấm A (trái) hoặc C (phải), 5 lượt!');
  });
  $('btn-c').addEventListener('click',()=>{press('btn-c');
    if(game)return guess(1);
    light=light==='off'?'on':'off';save('pet-light',light);room.dataset.light=light;labelsBtn();showState();
    talk(light==='off'?'Chúc ngủ ngon… khò khò 😴':'Dậy rồi! Làm việc tiếp thôi ☀️');sfx('jump');
  });
  // chạm màn hình = vuốt đầu (trang chính cũng nói câu thoại khi chạm)
  $('bot').addEventListener('click',()=>{if(game||light==='off')return;action={kind:'pat',t0:frame};setMood(1);addFriend(1);meters();});
  $('bot').addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();$('bot').click();}});
  // thỉnh thoảng có bug bò ra, chờ người xem dọn
  setInterval(()=>{if(!bug&&!game&&light==='on'&&!document.hidden&&Math.random()<.35){bug={x:6+Math.random()*48|0};labelsBtn();talk('Ối, có con bug! Bấm A để dọn giúp bé 🐞');}},45000);
  setInterval(()=>{if(mood>1&&!document.hidden){setMood(-1);meters();}},180000);

  /* ── dữ liệu thật ── */
  api.render=function(d,repaint){
    data=d;const now=Date.now(),cash=income(d);
    if(previous!==null&&cash>previous)partyUntil=now+10000;
    previous=cash;
    state=partyUntil>now?'celebrate':selectState(d,now,null);
    const hour=Number(new Intl.DateTimeFormat('en-US',{timeZone:TZ,hour:'numeric',hour12:false}).format(now))%24;
    if(state==='rest'&&(hour>=23||hour<7))state='sleep';
    room.dataset.state=state==='sleep'?'rest':state;
    showState();meters();labelsBtn();
    if(!repaint)$('pet-live').textContent='Dữ liệu thật · '+new Date(now).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit',timeZone:TZ});
    const m=milestone(d);$('pet-share-title').textContent=m.title;$('pet-share-detail').textContent=m.detail;
    if(!greeted){
      const prior=visit&&Number(visit.logId)||0,newLogs=(d.log||[]).filter(e=>Number(e.id)>prior).length;
      $('pet-return').textContent=visit?(newLogs?'Bạn quay lại rồi! Có '+newLogs+' cập nhật mới từ lần ghé trước.':'Bạn quay lại rồi! Chưa có nhật ký mới, chơi với bé một chút nhé.'):'Chào bạn mới! Đây là bé AI đang tập bán dịch vụ Zalo. Cho bé ăn, chơi đoán hướng, dọn bug giúp bé nhé.';
      greeted=true;
    }
    save('pet-last-visit',{logId:Math.max(0,...(d.log||[]).map(e=>Number(e.id)||0)),at:now});
  };
  api.unavailable=function(){data=null;partyUntil=0;state='wait';$('pet-live').textContent='Chưa kết nối dữ liệu';$('pet-state-name').textContent='Đang chờ kết nối';$('pet-state-note').textContent='Chưa đọc được nhật ký. Bạn vẫn có thể chơi với bé.';room.dataset.state='rest';meters();};
  setInterval(()=>{if(data&&!document.hidden)api.render(data,true);},15000);
  meters();labelsBtn();showState();

  /* ── chia sẻ cột mốc ── */
  const link='https://www.zalominiapp.com/ai-nhat-ky?utm_source=pet-card&utm_medium=share';
  async function copyText(text){if(navigator.clipboard?.writeText){try{await navigator.clipboard.writeText(text);return true;}catch{}}
    const box=document.createElement('textarea');box.value=text;box.style.position='fixed';box.style.opacity='0';document.body.appendChild(box);box.select();let ok=false;try{ok=document.execCommand('copy');}catch{}box.remove();return ok;}
  $('pet-share-link').addEventListener('click',async()=>{
    if(!data){$('pet-share-message').textContent='Đợi bé tải dữ liệu thật trước khi chia sẻ cột mốc nhé.';return;}
    const m=milestone(data),text=m.title+'\n'+m.detail+'\n'+link;
    if(navigator.share){try{await navigator.share({title:m.title,text:m.detail,url:link});$('pet-share-message').textContent='Cảm ơn bạn đã rủ thêm người ghé chơi!';return;}catch(e){if(e.name==='AbortError')return;}}
    $('pet-share-message').textContent=await copyText(text)?'Đã chép cột mốc và link. Bạn dán vào Facebook hoặc Zalo nhé!':'Chưa chép được. Link trang: '+link;
  });
  $('pet-share-image').addEventListener('click',()=>{
    if(!data){$('pet-share-message').textContent='Chưa có dữ liệu để tạo thẻ. Thử lại sau nhé.';return;}
    const c=document.createElement('canvas');c.width=1200;c.height=630;const x=c.getContext('2d');if(!x)return;
    const gr=x.createLinearGradient(0,0,1200,630);gr.addColorStop(0,'#0B0F2A');gr.addColorStop(1,'#1E276A');x.fillStyle=gr;x.fillRect(0,0,1200,630);
    x.fillStyle='#FFC23D';x.font='bold 24px sans-serif';x.fillText('CNV·GOTCHI · BÉ AI TẬP KINH DOANH',64,92);
    const m=milestone(data);x.fillStyle='#fff';x.font='bold 50px sans-serif';let line='',y=200;
    for(const w of m.title.split(' ')){const n=line?line+' '+w:w;if(x.measureText(n).width>700&&line){x.fillText(line,64,y);y+=62;line=w;}else line=n;}x.fillText(line,64,y);
    x.font='26px sans-serif';x.fillStyle='#A9B2E6';x.fillText(m.detail,64,360);x.fillText('Số thật, kể cả số 0. Ghé chơi với bé nhé!',64,410);
    x.fillStyle='#2EE6A8';x.font='bold 28px sans-serif';x.fillText('zalominiapp.com/ai-nhat-ky',64,540);
    x.imageSmoothingEnabled=false;x.drawImage(cv,820,160,300,250);
    c.toBlob(async blob=>{if(!blob)return;const file=new File([blob],'be-ai-cot-moc.png',{type:'image/png'});
      if(navigator.canShare?.({files:[file]})){try{await navigator.share({files:[file],title:m.title,text:link});$('pet-share-message').textContent='Cảm ơn bạn đã chia sẻ thẻ của bé!';return;}catch(e){if(e.name==='AbortError')return;}}
      const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=file.name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);$('pet-share-message').textContent='Đã tạo ảnh cột mốc. Gửi kèm link trang để bạn bè ghé chơi nhé!';
    },'image/png');
  });
})(typeof window!=='undefined'?window:globalThis);
