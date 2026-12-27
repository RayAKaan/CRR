const el=id=>document.getElementById(id);
const arabic=document.documentElement.lang==='ar';
const tr=(en,ar)=>arabic?ar:en;
const number=value=>Number(value).toLocaleString(arabic?'ar-SA-u-nu-latn':'en-US');
const sar=value=>number(value)+' '+tr('SAR','ريال');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const base=cases['12/11/0.20'], expanded=cases['24/11/0.20'];
const extra=Number(expanded.best.downside_sar)-Number(base.best.downside_sar);
const chapters=Array.from(document.querySelectorAll('.chapter'));
const story=[
  {title:el('title').textContent,headline:el('headline').innerHTML,text:el('text').textContent,
   plan:expanded.best},
  {title:tr('01 / Picking one deal at a time','٠١ / اختيار كل صفقة على حدة'),
   headline:tr('The biggest offer<br> <em>looks best.</em>','أكبر عرض<br><em>يبدو الأفضل.</em>'),
   text:tr('Three loads, 12 tonnes each. The biggest offer takes concrete and stone together. Paper takes the last space at Plant 2.',
     'لديك ١٢ طنًا من كل من الخرسانة والحجر والورق. يذهب الحجر والخرسانة معًا إلى المنشأة الأولى، ويشغل الورق كامل طاقة الثانية.'),
   plan:base.greedy,caption:tr('Combined gain over current use, biggest deal first.','العائد الإضافي المشترك عند اختيار أكبر صفقة أولًا.')},
  {title:tr('02 / Comparing the whole network','٠٢ / مقارنة الشبكة بالكامل'),
   headline:tr('Same materials.<br><em>More value.</em>','المواد نفسها.<br><em>قيمة أكبر.</em>'),
   text:tr('CRR compares the offers together. Send stone to Plant 2 instead of paper. Concrete goes to Plant 1. Paper stays on its old route.',
    'يقارن CRR العروض التي يمكن تنفيذها معًا. الحجر أعلى عائدًا من الورق في المنشأة الثانية. تذهب الخرسانة إلى الأولى ويبقى الورق على مساره الحالي.'),
   plan:base.best,diff:base.gain,caption:tr('Up from '+sar(base.greedy.downside_sar)+' with the same two plants.','بدلًا من '+sar(base.greedy.downside_sar)+' بالمنشأتين نفسيهما.')},
  {title:tr('03 / Testing an expansion','٠٣ / اختبار التوسعة'),
   headline:tr('What are 12 more<br>tonnes <em>worth?</em>','ما قيمة إضافة<br><em>١٢ طنًا؟</em>'),
   text:tr('Plant 2 now has room for paper too. The extra capacity is worth up to '+sar(extra)+'. Spending more would erase that gain.',
    'عند مضاعفة طاقة المنشأة الثانية، يمكنها استقبال الورق أيضًا. تضيف التوسعة '+sar(extra)+' في هذا المثال. إذا تجاوزت تكلفتها هذا المبلغ فلن تكون مجدية هنا.'),
   plan:expanded.best,diff:extra,caption:tr('Compared with CRR’s plan, before expansion costs.','مقارنة بخطة CRR قبل تكلفة التوسعة.')}
];
const high=cases['24/11/1.50'].best;
const freightGain=Number(high.downside_sar)-Number(cases['12/11/1.50'].best.downside_sar);
const freightStory={
  title:tr('Freight test / 0.20 → 1.50 SAR per tonne-km','اختبار النقل / من ٠٫٢٠ إلى ١٫٥٠ ريال لكل طن كم'),
  headline:tr('More space.<br><em>No extra gain.</em>','مساحة أكبر.<br><em>دون عائد إضافي.</em>'),
  text:tr('Higher freight makes the paper offer too costly. CRR keeps paper on its old route. Doubling capacity now adds '+sar(freightGain)+'.',
    'مع ارتفاع تكلفة النقل، لم يعد عرض الورق مجديًا. يبقي CRR الورق على مساره الحالي. عائد مضاعفة الطاقة الآن '+sar(freightGain)+'.'),
  plan:high,caption:tr('Same modeled result at 12 and 24 tonnes.','العائد التقديري نفسه عند ١٢ و٢٤ طنًا.')
};
let highFreight=false;
const playLabel=el('act').textContent,skipLabel=el('skip').textContent;
let renderDistrict=()=>{};
let progress;
let step=0,playing=false,timer,started,remaining=7000;
function schedule(){
  clearTimeout(timer);clearInterval(progress);
  chapters.forEach(c=>c.style.setProperty('--progress','100%'));
  if(!playing||document.hidden)return;
  started=performance.now();
  const update=()=>chapters[step].style.setProperty('--progress',
    Math.min(100,100-(remaining-(performance.now()-started))/70)+'%');
  update();progress=setInterval(update,90);
  timer=setTimeout(()=>{
    if(step===3){pause();return}
    display(step+1,true);
  },remaining);
}
function pause(){
  if(playing)remaining=Math.max(0,remaining-(performance.now()-started));
  playing=false;clearTimeout(timer);clearInterval(progress);buttons();
}
function buttons(){
  const done=step===3&&!playing;
  el('act').textContent=playing?tr('Pause','إيقاف مؤقت'):done?(highFreight?tr('Restore freight','استعد السعر السابق'):tr('Raise freight','ارفع تكلفة النقل')):
    step===0?playLabel:tr('Continue story','متابعة القصة');
  el('skip').textContent=step===0?skipLabel:step===3?tr('Replay','إعادة العرض'):tr('Next','التالي');
  el('action').querySelector('path').setAttribute('d',playing?'M3 2h4v12H3z M10 2h4v12h-4z':
    done?'M0 7h12L7 2l2-1 7 7-7 7-2-1 5-5H0z':'M3 1 15 8 3 15Z');
}
function display(index,run=false,freight=false){
  highFreight=freight;
  step=index;playing=run;remaining=7000;
  document.body.dataset.step=step;
  const s=highFreight?freightStory:story[step];
  el('title').textContent=s.title;el('headline').innerHTML=s.headline;
  el('text').textContent=s.text;el('money').hidden=step===0;
  el('amount').textContent=number(s.plan.downside_sar);
  el('diff').hidden=!s.diff;el('diff').textContent=s.diff?'+'+sar(s.diff):'';
  el('qualifier').textContent=s.caption||'';
  el('model').setAttribute('aria-label',s.text);
  el('two').textContent=tr('Plant 2','المنشأة ٢')+(step?' · '+(step===3?'24':'12')+tr(' t',' طن'):'');
  el('paper').textContent=step===2||highFreight?tr('Paper · unchanged','الورق · بلا تغيير'):tr('Paper','ورق');
  chapters.forEach((button,i)=>button.setAttribute('aria-current',String(i===step)));
  const words=el('words');words.classList.remove('enter');void words.offsetWidth;
  if(index||started)words.classList.add('enter');
  el('lang').href=(arabic?'/':'/?ar=1')+'#'+(highFreight?'freight':step);
  buttons();schedule();renderDistrict(s.plan.selected);
}
chapters.forEach((button,index)=>button.onclick=()=>display(index));
el('home').onclick=()=>display(0);
el('next').onclick=()=>display((step+1)%4);
el('prev').onclick=()=>display((step+3)%4);
el('skip').onclick=()=>step===3?display(1,true):display(step===0?2:step+1);
el('action').onclick=()=>{
  if(playing)return pause();
  if(!step)return display(1,true);
  if(step===3)return display(3,false,!highFreight);
  playing=true;buttons();schedule();
};
document.addEventListener('visibilitychange',()=>{
  if(document.hidden&&playing)pause();
});
function showDialog(dialog){
  pause();dialog.showModal();dialog.scrollTop=0;
}
el('login').onclick=()=>showDialog(el('work'));
document.querySelectorAll('dialog').forEach(d=>{
  d.querySelectorAll('.close').forEach(b=>b.onclick=()=>d.close());
  d.addEventListener('click',event=>{
    const box=d.getBoundingClientRect();
    if(event.target===d&&(event.clientX<box.left||event.clientX>box.right||
      event.clientY<box.top||event.clientY>box.bottom))d.close();
  });
});
const controls=['capacity','fines','haul'].map(el);
const names={A:tr('Concrete + stone → 1','خرسانة وحجر ← ١'),B:tr('Concrete → 1','خرسانة ← ١'),
 C:tr('Stone → 2','حجر ← ٢'),D:tr('Paper → 2','ورق ← ٢')};
function compare(){
  const [cap,fines,haul]=controls.map(c=>c.value);
  const {best,greedy,options}=cases[controls.map(c=>c.value).join('/')];
  const gain=Number(cases['24/'+fines+'/'+haul].best.downside_sar)-Number(cases['12/'+fines+'/'+haul].best.downside_sar);
  el('labResult').textContent=tr('Largest first ','الأكبر أولًا ')+sar(greedy.downside_sar)+' · CRR '+sar(best.downside_sar);
  const reason=fines==='13'?tr('Stone exceeds the 12% fines limit.','الحجر يتجاوز حد النعومة البالغ ١٢٪.'):
    haul==='1.50'?tr('Higher freight makes the paper offer unattractive.','تجعل تكلفة النقل المرتفعة عرض الورق غير مجدٍ.'):
    cap==='0'?tr('Plant 1 can take both minerals together.','يمكن للمنشأة الأولى استقبال المادتين المعدنيتين معًا.'):
    tr('Stone and paper compete for space at Plant 2.','يتنافس الحجر والورق على طاقة المنشأة الثانية.');
  el('reason').textContent=reason+' '+tr('Expanding from 12 to 24 tonnes adds ','تضيف التوسعة من ١٢ إلى ٢٤ طنًا ')+sar(gain)+'.';
  el('routes').replaceChildren();
  for(const [id,row] of Object.entries(options)){
    const selected=best.selected.includes(id);
    const trEl=el('routes').insertRow();
    trEl.insertCell().textContent=names[id];
    trEl.insertCell().textContent=selected?tr('Selected · ','مختار · ')+sar(row.value):
      row.status==='BLOCKED'?tr('Fines above limit','تجاوز حد النعومة'):
      cap==='0'&&'CD'.includes(id)?tr('Plant closed','المنشأة مغلقة'):
      row.status!=='ROBUST'?tr('Revise terms','مراجعة الشروط'):
      id==='D'?tr('No space left','الطاقة غير كافية'):tr('Batch used elsewhere','الدفعة مستخدمة في مسار آخر');
  }
}
function setInputs(cap,haul){
  el('capacity').value=cap;el('fines').value='11';el('haul').value=haul;compare();
}
function openLab(cap,haul){setInputs(cap,haul);showDialog(el('lab'))}
controls.forEach(c=>c.onchange=compare);
el('methods').onclick=()=>openLab(step===3?'24':'12',highFreight?'1.50':'0.20');
el('reset').onclick=()=>setInputs('12','0.20');
const motion=el('motion');
motion.hidden=reduced.matches;
reduced.addEventListener('change',()=>motion.hidden=reduced.matches);
if(el('model').getContext('2d'))renderDistrict=district(el('model'),reduced,motion);
else {el('scene').hidden=true;motion.hidden=true}
if(location.hash==='#freight')display(3,false,true);
else display(/^#[0-3]$/.test(location.hash)?Number(location.hash[1]):0);
