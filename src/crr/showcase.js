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
const base=cases['12/11/0.20'],journey=base.journey,pilot=journey.trial;
const seeds=journey.materials['demo-material-agriculture'];
const gap=sar(Math.abs(Number(pilot.variance_before_program_sar)));
const captions=[
  [0,tr('A demolition crew has <strong>'+input+' tonnes of crushed concrete.</strong> Who could use it?',
    'لدى فريق الهدم <strong>'+input+' طنًا من الخرسانة المكسّرة.</strong> من يحتاج إليها؟')],
  [4,tr('CRR finds a buyer who needs <strong>aggregate</strong> for construction.',
    'يجد CRR مشتريًا يحتاج إلى <strong>الركام</strong> للبناء.')],
  [7.7,tr('The buyer allows up to '+load.limit+'% fine particles. The lab report shows <strong>'+load.fines+'%.</strong>',
    'يقبل المشتري حتى '+load.limit+'٪ من الحبيبات الناعمة. يُظهر تقرير المختبر <strong>'+load.fines+'٪.</strong>')],
  [11.25,tr('CRR checks the cost of the <strong>'+load.km+' km trip</strong>, testing and processing.',
    'يحسب CRR تكلفة النقل لمسافة <strong>'+load.km+' كم</strong> والفحص والمعالجة.')],
  [15.35,tr('After sorting, <strong>'+output+' tonnes</strong> could replace newly quarried stone.',
    'بعد الفرز، يمكن أن تحلّ <strong>'+output+' طن</strong> محلّ حجر كان المشتري سيشتريه.')],
  [19.65,tr('The crew could earn <strong>'+supplier+' more.</strong> The buyer could save <strong>'+buyer+'.</strong>',
    'قد يزيد دخل فريق الهدم <strong>'+supplier+'</strong> ويوفّر المشتري <strong>'+buyer+'.</strong>')],
  [24,tr('Across town, another plant has room for just <strong>one load.</strong> Stone or paper?',
    'في الطرف الآخر من المدينة، تتّسع المنشأة <strong>لشحنة واحدة.</strong> حجر أم ورق؟')],
  [28,tr('CRR picks stone. That earns <strong>'+sar(base.gain)+' more</strong> overall than taking the biggest deal first.',
    'إرسال الحجر إلى هنا يزيد عائد المنشأتين <strong>'+sar(base.gain)+'</strong> مقارنة باختيار أكبر صفقة أولًا.')],
  [32,tr('The plant cuts its stone offer to <strong>'+journey.stone_limit+' tonnes.</strong> The whole load no longer fits.',
    'تخفض المنشأة عرضها للحجر إلى <strong>'+journey.stone_limit+' أطنان.</strong> لم تعد الشحنة الكاملة مناسبة.')],
  [35.85,tr('CRR pairs stone with concrete at the first plant. <strong>Paper fits here instead.</strong>',
    'يقترح CRR جمع الحجر مع الخرسانة في المنشأة الأولى. <strong>وهنا يتّسع المكان للورق.</strong>')],
  [39.95,tr('CRR checks the trial records. Both plants gained <strong>'+sar(pilot.gross_sar)+'</strong> before fees, '+gap+' below forecast.',
    'هل تحقّق العائد المتوقّع؟ يقارن CRR سجلات التجربة بالتقدير ويجد <strong>نقصًا قدره '+gap+'</strong> قبل الرسوم.')],
  [44.7,tr('CRR can start with a buyer, too. A carbon producer needs a <strong>new raw material.</strong>',
    'يمكن أن يبدأ CRR من المشتري أيضًا. يحتاج منتج الكربون إلى <strong>مادة خام جديدة.</strong>')],
  [48.95,tr('<strong>Date seeds</strong> meet the moisture limit. Wood chips still need a test.',
    '<strong>نوى التمر</strong> ضمن حدّ الرطوبة. أما رقائق الخشب فتحتاج إلى فحص.')],
  [53.7,tr('<strong>What could your material become?</strong> Try one of the '+Object.keys(journey.uses).length+' examples.',
    '<strong>ماذا يمكن أن تصبح مادتك؟</strong> جرّب أحد الأمثلة المتاحة.')]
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
// Each proof uses the same read-only scenario as the moving scene.
el('reroute').textContent=tr(
  'A new quote caps stone at '+journey.stone_limit+' tonnes. The '+input+'-tonne batch cannot be split. CRR sends it back into the plan with concrete, freeing the other plant for paper.',
  'يحدّد العرض الجديد كمية الحجر بـ '+journey.stone_limit+' أطنان. لا يمكن تقسيم شحنة الـ '+input+' طنًا. يقترح CRR جمعها مع الخرسانة وإتاحة المنشأة الثانية للورق.');
el('oldValue').textContent=sar(base.best.downside_sar);
el('newValue').textContent=sar(journey.updated.downside_sar);
for(const [label,key] of [
  [tr('Forecast after the new quote','التقدير بعد تعديل العرض'),'forecast_sar'],
  [tr('Suppliers earned more','زيادة دخل المورّدين'),'supplier_sar'],
  [tr('Buyers saved','وفر المشترين'),'buyer_sar'],
  [tr('Trial gain before fees','عائد التجربة قبل الرسوم'),'gross_sar'],
  [tr('Difference from forecast','الفرق عن التقدير'),'variance_before_program_sar'],
  [tr('Review and fees','تكلفة المراجعة والرسوم'),'program_sar'],
  [tr('Net trial gain','صافي العائد التجريبي'),'net_sar']
]){
  const row=el('ledger').tBodies[0].insertRow();
  row.insertCell().textContent=label;
  row.insertCell().textContent=sar(pilot[key])
}
el('review').textContent=tr('A separate reviewer checks the evidence. Only accepted records count towards reported results. This example has no verified savings.',
  'يتحقق مراجع آخر من الأدلة. لا تدخل في النتائج إلا السجلات المقبولة. لا يمثّل هذا المثال وفرًا مُثبتًا.');
el('clues').textContent=tr(
  'For a carbon trial, CRR looks for inputs with at most '+seeds.limit+'% moisture. Date seeds measure '+seeds.moisture+'%. Olive wood chips have no reading. A search for “dates” in the saved Saudi directory gives '+journey.date_leads+' leads to check.',
  'لتجربة الكربون يبحث CRR عن مواد لا تتجاوز رطوبتها '+seeds.limit+'٪. رطوبة نوى التمر '+seeds.moisture+'٪، ولا توجد قراءة لرقائق خشب الزيتون. أسفر البحث عن التمور في نسخة الدليل السعودي عن '+journey.date_leads+' نتيجة تحتاج إلى تحقق.');
const translations={
  'Date seeds':'نوى التمر','Olive pruning chips':'رقائق خشب الزيتون','Corrugated bales':'بالات الكرتون',
  'HDPE trim':'قصاصات البولي إيثيلين','Extrusion offcuts':'قصاصات الألمنيوم','Steel punchings':'مخلّفات قطع الفولاذ',
  'Clear cullet':'كسر زجاج شفاف','Cotton trim':'قصاصات قطن','Rubber granules':'حبيبات مطاط',
  'Crushed concrete':'خرسانة مكسّرة','Stone screenings':'غربلة الحجر','Fired tile rejects':'بلاط مرفوض',
  'Bare copper ends':'أطراف نحاس','Reclaimed rinse water':'مياه شطف مستردّة','Fruit pomace':'تفل الفاكهة',
  'Clean board trim':'قصاصات جبس','Carbon media trial':'تجربة وسائط الكربون','Carbon feedstock study':'دراسة خام الكربون',
  'Containerboard furnish':'صناعة ورق التغليف','Pellet trial':'تجربة تحبيب','Billet intake':'صناعة قوالب الألمنيوم',
  'Remelt intake':'إعادة الصهر','Glass furnace trial':'تجربة فرن زجاج','Nonwoven felt':'لباد غير منسوج',
  'Mat compound':'خليط لصناعة الحصائر','Road base trial':'تجربة أساس طريق','Aggregate trial':'تجربة الركام',
  'Mineral filler':'حشوة معدنية','Copper rod intake':'قضبان النحاس','Cooling loop study':'دراسة دورة التبريد',
  'Composting trial':'تجربة تسميد','Binder trial':'تجربة مادة رابطة'
};
const sample=el('sample');
for(const title of Object.keys(journey.uses)){
  sample.add(new Option(tr(title,translations[title]||title),title))
}
function showUses(){
  const status={
    INVESTIGATE:tr('Worth testing','يستحق الاختبار'),
    MISSING_INPUT:tr('Evidence needed','دليل ناقص'),
    CONFLICT:tr('Outside limits','خارج الحدود')
  };
  el('clues').hidden=sample.value!=='Date seeds'&&sample.value!=='Olive pruning chips';
  el('uses').replaceChildren();
  for(const [use,result] of Object.entries(journey.uses[sample.value])){
    const row=document.createElement('div'),label=document.createElement('span'),note=document.createElement('strong');
    row.className='row delta';label.textContent=tr(use,translations[use]||use);note.textContent=status[result];
    row.append(label,note);el('uses').append(row)
  }
}
sample.onchange=showUses;showUses();
const motion=el('motion'),canvas=el('model'),end=59;
const draw=canvas.getContext('2d',{alpha:false})?landscape(canvas,{
  buyer:tr('Buyer · '+load.km+' km','المشتري · '+load.km+' كم'),
  check:tr('Within the buyer’s limit','ضمن حدّ المشتري'),
  haul:tr('Freight · '+money('haul_sar'),'النقل · '+money('haul_sar')),
  output:tr(output+' t of aggregate',output+' طن من الركام'),
  stone:tr('Stone · '+input+' t','حجر · '+input+' طن'),
  paper:tr('Paper','ورق'),
  alert:journey.alerts.includes('BLOCKED:C')?tr('Offer changed','تغيّر العرض'):'',
  swap:tr('Paper · '+input+' t','ورق · '+input+' طن'),
  trial:tr('Forecast · '+sar(pilot.forecast_sar),'التقدير · '+sar(pilot.forecast_sar)),
  seed:tr('Date packing house','مصنع تعبئة التمور'),
  moisture:tr('Moisture '+seeds.moisture+'% · Limit '+seeds.limit+'%','رطوبة '+seeds.moisture+'٪ · الحد '+seeds.limit+'٪')
}):null;
let t=0,playing=!reduced.matches&&!!draw,last=null,request=0,previous='',still=reduced.matches||!draw;
function paint(){
  if(draw)draw(still?22.4:t);
  const words=still?summary:captions.filter(([at])=>t>=at).at(-1)[1];
  if(words!==previous){
    el('caption').innerHTML=words;previous=words;
    el('methods').firstChild.textContent=!still&&t>=53.7?
      tr('Explore materials ','استكشف المواد '):tr('How CRR decides ','كيف يختار CRR ')
  }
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
if(el('work'))el('login').onclick=()=>showDialog(el('work'));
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
  el('baselineValue').textContent=sar(greedy.downside_sar);
  el('planValue').textContent=sar(best.downside_sar);
  const scale=Math.max(1,Number(best.downside_sar),Number(greedy.downside_sar));
  for(const [id,plan] of [ ['baselineBar',greedy],['planBar',best] ]){
    const bar=el(id);
    if(bar){bar.max=scale;bar.value=Number(plan.downside_sar)}
  }
  el('difference').textContent=best.downside_sar===greedy.downside_sar?
    tr('Both approaches deliver the same modeled value.','تتساوى القيمة التقديرية للطريقتين.'):
    tr('CRR adds '+sar(Number(best.downside_sar)-Number(greedy.downside_sar))+' compared with taking the largest gain first.','الزيادة عند استخدام CRR مقارنةً باختيار أكبر ربح أولًا هي '+sar(Number(best.downside_sar)-Number(greedy.downside_sar))+'.');
  const reasons=[];
  if(cap==='0') reasons.push(tr('Plant 2 is closed.','المصنع الثاني مغلق.'));
  if(fines==='13') reasons.push(tr('Stone exceeds the 12% fines limit.','تتجاوز نسبة الناعم في الحجر الحد البالغ ١٢٪.'));
  if(haul==='1.50') reasons.push(tr('Higher freight requires revised terms for paper.','تتطلب زيادة تكلفة النقل تعديل شروط عرض الورق.'));
  if(best.selected.includes('A')) reasons.push(tr('Plant 1 can take both minerals together.','يستطيع المصنع الأول استقبال المادتين المعدنيتين معًا.'));
  if(best.selected.includes('C')) reasons.push(best.selected.includes('D')?
    tr('Plant 2 has room for both stone and paper.','يتسع المصنع الثاني للحجر والورق معًا.'):
    tr('Sending concrete to Plant 1 and stone to Plant 2 gives the higher combined value.','يحقق إرسال الخرسانة إلى المصنع الأول والحجر إلى الثاني قيمة إجمالية أعلى.'));
  const reason=reasons.join(' ');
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
function openLab(cap,haul,topicId){
  const section=topicId||(t<24?'batch':t<32?'network':t<40?'revision':t<44.7?'outcomes':'find');
  const ids=['batch','network','revision','outcomes','find'];
  const topics=[section,...ids.filter(id=>id!==section)].map(el);
  el('labTitle').after(...topics);
  for(const topic of topics)topic.open=topic.id===section;
  el('batch').querySelector('details').open=false;
  setInputs(cap,haul);showDialog(el('lab'))
}
controls.forEach(c=>c.onchange=compare);
el('methods').onclick=()=>openLab('12','0.20');
el('reset').onclick=()=>setInputs('12','0.20');
paint();playback();
if(document.body?.dataset?.view==='demo'){
  openLab('12','0.20','network');
  el('lab').addEventListener('close',()=>el('login').focus(),{once:true});
}
