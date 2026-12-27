const el=id=>document.getElementById(id);
const arabic=document.documentElement.lang==='ar';
const tr=(en,ar)=>arabic?ar:en;
const number=value=>Number(value).toLocaleString(arabic?'ar-SA-u-nu-latn':'en-US');
const sar=value=>number(value)+' '+tr('SAR','ريال');
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const load=cases['12/11/0.20'].concrete;
const input=number(load.input_t),output=number(load.output_t);
const supplier=sar(load.supplier_delta_sar['demo-material-construction']);
const buyer=sar(load.buyer_delta_sar),combined=sar(load.joint_delta_sar);
const captions=[
  [0,tr('A demolition crew has <strong>'+input+' tonnes of crushed concrete.</strong> Who could use it?',
    'لدى فريق الهدم <strong>'+input+' طنًا من الخرسانة المكسّرة.</strong> من يحتاج إليها؟')],
  [5.5,tr('CRR finds a buyer looking for aggregate, the small stones used in construction.',
    'يجد CRR مشتريًا يحتاج إلى الركام، وهو حصى يُستخدم في البناء.')],
  [11.3,tr('The buyer allows up to '+load.limit+'% fine particles. CRR checks the lab report and finds <strong>'+load.fines+'%.</strong>',
    'يقبل المشتري حتى '+load.limit+'٪ من الحبيبات الناعمة. تحتوي الشحنة على <strong>'+load.fines+'٪.</strong>')],
  [16.8,tr('Would the deal still pay after the <strong>'+load.km+' km trip</strong>, testing and processing?',
    'هل تبقى الصفقة مجدية بعد النقل لمسافة <strong>'+load.km+' كم</strong> والفحص والمعالجة؟')],
  [22.2,tr('The plant sorts the concrete. <strong>'+output+' tonnes</strong> can replace new stone.',
    'حتى لو صلح <strong>'+output+' طن فقط</strong> للاستخدام، يمكن للمشتري الاستغناء عن شراء هذه الكمية من الحجر.')],
  [28.2,tr('The crew earns <strong>'+supplier+' more.</strong> The buyer saves <strong>'+buyer+'.</strong>',
    'يزيد دخل فريق الهدم <strong>'+supplier+'.</strong> ويوفّر المشتري <strong>'+buyer+'.</strong>')]
];
const summary=tr(input+' tonnes of rubble could replace '+output+' tonnes of new stone. Together both sides gain <strong>'+combined+'.</strong>',
  'يمكن استبدال '+output+' طن من الحجر الجديد بـ '+input+' طنًا من الركام. مكسب الطرفين <strong>'+combined+'.</strong>');
const money=k=>sar(load[k]);
el('supply').textContent=supplier;
el('buy').textContent=buyer;
el('bar').style.setProperty('--share',100*Number(load.supplier_delta_sar['demo-material-construction'])/Number(load.joint_delta_sar)+'%');
for(const [label,value] of [
  [tr('Payment to crew','دفعة لفريق الهدم'),money('transfer_sar')],
  [tr('Current return and extra handling','العائد الحالي والمناولة الإضافية'),money('baseline_plus_handling_sar')],
  [tr('Extra earnings','الدخل الإضافي'),supplier],
  [tr('New stone the buyer no longer needs','قيمة الحجر الجديد المستغنى عنه'),money('avoided_purchase_sar')],
  [tr('Payment for concrete','ثمن الخرسانة'),money('transfer_sar')],
  [tr('Freight','النقل'),money('haul_sar')],
  [tr('Testing','الفحص'),money('fixed_sar')],
  [tr('Processing','المعالجة'),money('processing_sar')],
  [tr('Disposal of '+number(load.residual_t)+' tonnes','التخلص من '+number(load.residual_t)+' طن'),money('residual_cost_sar')],
  [tr('Buyer savings','وفر المشتري'),buyer]
]){
  const row=el('costs').tBodies[0].insertRow();
  row.insertCell().textContent=label;row.insertCell().textContent=value
}
el('balance').textContent=tr('Together they gain '+combined+' over their current arrangements. This estimate assumes '+output+' usable tonnes from '+input+'. The route still needs review and approval.',
  'مكسب الطرفين مقارنة بالوضع الحالي '+combined+' بافتراض الاستفادة من '+output+' طن من أصل '+input+' طنًا. لا يزال المسار بحاجة إلى مراجعة وموافقة.');
const motion=el('motion'),canvas=el('model'),end=32;
const draw=canvas.getContext('2d',{alpha:false})?landscape(canvas,{
  buyer:tr('Aggregate buyer · '+load.km+' km','مشتري الركام · '+load.km+' كم'),
  check:tr('Within the buyer’s limit','ضمن الحد المقبول للمشتري'),
  haul:tr('Freight · '+money('haul_sar'),'تكلفة النقل · '+money('haul_sar')),
  output:tr(output+' t of usable aggregate',output+' طن من الركام الصالح للاستخدام')
}):null;
let t=0,playing=!reduced.matches&&!!draw,last=null,request=0,previous='',still=reduced.matches||!draw;
function paint(){
  if(draw)draw(still?31:t);
  const words=still?summary:captions.filter(([at])=>t>=at).at(-1)[1];
  if(words!==previous){el('caption').innerHTML=words;previous=words}
}
function frame(now){
  request=0;
  if(last!==null)t=Math.min(end,t+Math.min(100,now-last)/1000);
  last=now;paint();
  if(t===end)playing=false;
  playback()
}
function playback(){
  const run=playing&&!document.hidden&&!document.querySelector('dialog[open]');
  if(run&&!request)request=requestAnimationFrame(frame);
  if(!run){
    cancelAnimationFrame(request);request=0;last=null
  }
  const replay=t===end;
  const label=replay?tr('Replay','إعادة العرض'):playing?tr('Pause','إيقاف مؤقت'):tr('Play','تشغيل');
  if(motion.title===label)return;
  motion.title=label;motion.setAttribute('aria-label',label);
  el('icon').setAttribute('d',replay?'M3 2v7h7L7 6a6 6 0 1 1-2 6H2a8.5 8.5 0 1 0 3-8Z':
    playing?'M5 3h3v14H5z M12 3h3v14h-3z':'M5 2l13 8-13 8Z')
}
motion.hidden=!draw;
motion.onclick=()=>{
  if(t===end)t=0;
  still=false;playing=!playing;playback()
};
reduced.addEventListener('change',()=>{
  still=reduced.matches||!draw;playing=!still;t=0;paint();playback()
});
document.addEventListener('visibilitychange',playback);
window.addEventListener('resize',paint);
function showDialog(dialog){dialog.showModal();playback();dialog.scrollTop=0}
el('login').onclick=()=>showDialog(el('work'));
document.querySelectorAll('dialog').forEach(d=>{
  d.addEventListener("close",playback);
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
  el('difference').textContent=tr('CRR adds '+sar(Number(best.downside_sar)-Number(greedy.downside_sar))+' compared with taking the largest gain first.','الزيادة عند استخدام CRR مقارنةً باختيار أكبر ربح أولًا هي '+sar(Number(best.downside_sar)-Number(greedy.downside_sar))+'.');
  const reason=fines==='13'?tr('Stone exceeds the 12% fines limit.','الحجر يتجاوز حد النعومة البالغ ١٢٪.'):
    haul==='1.50'?tr('Higher freight makes the paper offer unattractive.','تجعل تكلفة النقل المرتفعة عرض الورق غير مجدٍ.'):
    cap==='0'?tr('Plant 1 can take both minerals together.','يمكن للمنشأة الأولى استقبال المادتين المعدنيتين معًا.'):
    tr('Splitting concrete and stone between plants beats sending them together and using the second plant for paper.','توزيع الخرسانة والحجر بين المنشأتين أجدى من جمعهما معًا وتخصيص المنشأة الثانية للورق.');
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
function openLab(cap,haul){el('lab').querySelectorAll('details').forEach(d=>d.open=false);setInputs(cap,haul);showDialog(el('lab'))}
controls.forEach(c=>c.onchange=compare);
el('methods').onclick=()=>openLab('12','0.20');
el('reset').onclick=()=>setInputs('12','0.20');
paint();playback();
