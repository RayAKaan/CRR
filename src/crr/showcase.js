// One clock controls geometry, light, focus and copy. Drag the road in either direction.
const el=id=>document.getElementById(id);
const arabic=document.documentElement.lang==='ar';
const tr=(en,ar)=>arabic?ar:en;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const pct=n=>n+tr('%','٪');
const f=facts, lab=el('lab'), sample=el('sample'), rail=el('rail'), canvas=el('model');
const frames=[
  [0,tr('Your rubble.','ركامك اليوم.'),tr('Their next road.','طريقهم غدًا.'),
    tr('CRR matches leftover materials with buyers and estimates what each side could gain.',
       'يبحث CRR عمّن يمكنه استخدام فائض المواد ويحسب ما قد يكسبه الطرفان.')],
  [7.5,tr('Both sides','الطرفان'),tr('could gain.','قد يستفيدان.'),
    tr('The crew could earn about '+pct(f.supplier)+' more. The builder could spend about '+pct(f.buyer)+' less than buying new stone.',
       'قد يزيد عائد الفريق بنحو '+pct(f.supplier)+' وقد يوفر المقاول نحو '+pct(f.buyer)+' مقارنةً بشراء حجر جديد.')],
  [11.5,tr('Same load.','الحمولة نفسها.'),tr('One extra fee.','رسم إضافي.'),
    tr('Add a dispatch fee and the builder’s estimated saving falls from '+pct(f.buyer)+' to '+pct(f.feeBuyer)+'.',
       'مع رسم إضافي للإرسال ينخفض الوفر المتوقع للمقاول من '+pct(f.buyer)+' إلى '+pct(f.feeBuyer)+'.')],
  [15.4,tr('Three loads.','ثلاث حمولات.'),tr('Two plants.','مصنعان.'),
    tr('The second plant can take stone or paper. Which brings the most value across both plants?',
       'يستطيع المصنع الثاني استقبال الحجر أو الورق. أيهما يحقق مكسبًا أكبر للمصنعين معًا؟')],
  [20.4,tr('A limit drops.','تنخفض السعة.'),tr('Routes change.','تتغيّر المسارات.'),
    tr('Plant 2 can now take only '+f.stoneLimit+' tonnes of stone. CRR finds another plan for your review.',
       'يستقبل المصنع الثاني الآن '+f.stoneLimit+' أطنان من الحجر فقط. يقترح CRR خطة أخرى لمراجعتها.')],
  [25.35,tr('What held up','ماذا تحقق'),tr('in the trial?','في التجربة؟'),
    tr('CRR checks the results both sides report against the revised forecast.',
       'يقارن CRR ما أبلغ به الطرفان بالتوقعات المعدّلة.')],
  [28.8,tr('Need an input?','تحتاج إلى مادة؟'),tr('Look upstream.','ابحث عن مصدر.'),
    tr('A carbon producer needs dry material. CRR compares date seeds with wood chips.',
       'يحتاج مصنع كربون إلى مادة جافة. يقارن CRR نوى التمر برقائق الخشب.')],
  [34.1,tr('Your waste.','مخلّفاتك اليوم.'),tr('Their raw material.','موادّهم الخام.'),
    tr('Explore a material, compare routes or check what a trial actually delivered.',
       'استكشف مادة أو قارن المسارات أو راجع نتائج تجربة.')]
];
const captions=[
  [0,tr('Can '+f.input+' tonnes of concrete yield <strong>'+f.output+' tonnes of road base?</strong>',
        'هل تنتج من '+f.input+' طنًا من الخرسانة <strong>'+f.output+' طنًا لقاعدة الطريق؟</strong>')],
  [4,tr('Fine particles measure <strong>'+pct(f.fines)+'</strong>. The builder allows up to '+pct(f.limit)+'.',
        'نسبة الحبيبات الدقيقة <strong>'+pct(f.fines)+'</strong>. الحد الأقصى للمقاول '+pct(f.limit)+'.')],
  [7.5,tr('Costs include <strong>'+f.km+' km of hauling, testing and sorting.</strong>',
          'تشمل التكاليف <strong>النقل لمسافة '+f.km+' كم والفحص والفرز.</strong>')],
  [11.5,tr('The buyer pays the fee. <strong>The crew’s return stays the same.</strong>',
           'يدفع المشتري الرسم. <strong>لا يتغير عائد الفريق.</strong>')],
  [15.4,tr('Picking the biggest gain first sends <strong>paper to Plant 2.</strong>',
           'اختيار أكبر مكسب أولًا يرسل <strong>الورق إلى المصنع الثاني.</strong>')],
  [17.75,tr('<strong>Stone instead</strong> adds about '+pct(f.advantage)+' to the combined gain.',
            '<strong>اختيار الحجر بدلًا منه</strong> يزيد المكسب المشترك بنحو '+pct(f.advantage)+'.')],
  [20.4,tr('The <strong>'+f.input+' tonnes of stone</strong> must stay together.',
           'يجب أن تبقى حمولة الحجر البالغة <strong>'+f.input+' طنًا</strong> معًا.')],
  [22.9,tr('Stone joins concrete. <strong>Paper fits at Plant 2.</strong>',
           'ينضم الحجر إلى الخرسانة. <strong>والورق يناسب المصنع الثاني.</strong>')],
  [25.35,tr('About <strong>'+pct(f.net)+' of the expected gain</strong> remains after review and fees.',
            'تبقّى نحو <strong>'+pct(f.net)+' من المكسب المتوقع</strong> بعد المراجعة والرسوم.')],
  [28.8,tr('Which material meets the <strong>'+pct(f.moistureLimit)+' moisture limit?</strong>',
           'أيّ المادتين يطابق <strong>حد الرطوبة البالغ '+pct(f.moistureLimit)+'؟</strong>')],
  [31.35,tr('<strong>Date seeds pass this check.</strong> The wood chips need a test.',
            '<strong>نوى التمر ضمن الحد.</strong> رقائق الخشب تحتاج إلى فحص.')],
  [34.1,tr('Which decision is <strong>yours?</strong>','ما القرار الذي <strong>يهمّك؟</strong>')]
];
// Give readers the same narrative without requiring playback or a sequence of seeks.
frames.forEach(([start,a,b,summary],i)=>{
  const title=document.createElement('h3'),copy=document.createElement('p');
  title.textContent=a+' '+b;copy.textContent=summary;
  for(const [at,words] of captions){
    if(at>=start&&at<(frames[i+1]?.[0]??Infinity))copy.append(' '+words.replace(/<\/?strong>/g,''))
  }
  el('transcript').append(title,copy)
});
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

// Miniature samples share the landscape's palette and are drawn once, at double resolution.
function specimen(kind){
  const tile=document.createElement('canvas'); tile.width=196;tile.height=106;
  tile.setAttribute('aria-hidden','true');
  const c=tile.getContext('2d');if(!c)return tile;c.scale(2,2);
  function shape(color,...points){
    c.fillStyle=color;c.beginPath();
    for(let i=0;i<points.length;i+=2)c.lineTo(points[i],points[i+1]);
    c.closePath();c.fill()
  }
  function spot(x,y,w,h,a,color){
    c.fillStyle=color;c.beginPath();c.ellipse(x,y,w,h,a,0,Math.PI*2);c.fill()
  }
  spot(49,42,37,6,0,'#68210022');
  if(kind===0){
    for(const [x,y,r] of [ [40,32,19],[26,41,11],[60,40,17],[45,45,8],[76,43,6] ]){
      shape('#74696a',x-r,y,x-r*.7,y-r,x+r*.5,y-r,x+r,y,x,y+2);
      shape('#d3beb0',x-r,y,x-r*.7,y-r,x+r*.15,y-r*.64,x,y+2);
      shape('#fff7d6',x-r*.7,y-r,x,y-r*1.3,x+r*.5,y-r,x+r*.15,y-r*.64)
    }
  }else if(kind===1){
    for(const [x,y,a] of [ [42,24,-.9],[59,21,.4],[67,34,-.5],[31,36,-.3],[51,39,.25] ]){
      c.save();c.translate(x,y);c.rotate(a);
      spot(0,0,13,6.5,0,'#673320');spot(-1,-1,12,5.4,0,'#b55527');
      spot(-2,-3,8,1.4,0,'#efac59');spot(0,1,11,1.3,0,'#53261f');c.restore()
    }
  }else if(kind===2){
    for(let i=0;i<10;i++){
      const x=19+Math.sin(i)*2,y=32-i*2.5;
      shape(i%2?'#b36740':'#da9658',x,y,x+58,y+5,x+49,y+13,x-4,y+9);
      shape('#ffdf9d',x,y,x+58,y+5,x+48,y+9,x-4,y+5)
    }
    for(const x of [31,59])shape('#374845',x,9,x+3,9,x-3,16,x-3,45,x-6,45,x-6,16)
  }else{
    for(let i=0;i<4;i++){
      const x=17+i*13,y=27-Math.sin(i)*15;
      shape('#2d6366',x,y,x+28,y-5,x+19,y+11,x+2,y+18);
      shape('#65a498',x,y,x+15,y+3,x+2,y+18);
      shape('#c7e2cb',x,y,x+28,y-5,x+15,y+3)
    }
  }
  return tile
}
for(const title of Object.keys(f.uses))sample.add(new Option(tr(title,translations[title]||title),title));
const examples=['Crushed concrete','Date seeds','Corrugated bales','Clear cullet'];
const names=[tr('Concrete','خرسانة'),tr('Seeds','نوى'),tr('Paper','ورق'),tr('Glass','زجاج')];
examples.forEach((key,i)=>{
  const b=document.createElement('button');b.append(specimen(i),names[i]);
  b.onclick=()=>{sample.value=key;showUses()};el('samples').append(b)
});
const states={
  INVESTIGATE:tr('Worth testing','يستحق الاختبار'),
  MISSING_INPUT:tr('Test needed','يلزم فحص'),
  CONFLICT:tr('Outside limits','خارج الحدود')
};
function showUses(){
  const value=sample.value;
  chooseGoal(goal);
  [...el('samples').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(value===examples[i])));
  el('uses').replaceChildren();
  for(const [use,result] of Object.entries(f.uses[value])){
    const row=document.createElement('div'),label=document.createElement('span'),note=document.createElement('strong');
    row.className='choice';row.dataset.state=result==='INVESTIGATE'?'candidate':'blocked';
    label.textContent=tr(use,translations[use]||use);note.textContent=states[result];
    row.append(label,note);el('uses').append(row)
  }
  el('clues').hidden=!['Date seeds','Olive pruning chips'].includes(value);
  el('clues').textContent=tr('Carbon media requires at most '+pct(f.moistureLimit)+' moisture. Date seeds measure '+pct(f.moisture)+'. The wood chips have no reading.',
    'الحد الأقصى للرطوبة لوسائط الكربون '+pct(f.moistureLimit)+'. رطوبة نوى التمر '+pct(f.moisture)+'، ولا توجد قراءة لرقائق الخشب.')
}
sample.onchange=showUses;
el('take').textContent=tr('In the aggregate trial, the crew could earn about '+pct(f.supplier)+' more than its current net return. The buyer could spend about '+pct(f.buyer)+' less than buying new stone, including transport and processing.',
  'في أساس الطريق قد يزيد صافي عائد الفريق بنحو '+pct(f.supplier)+'، وقد يوفر المشتري نحو '+pct(f.buyer)+' من تكلفة الحجر الجديد بعد النقل والمعالجة.');
el('take').textContent+=' '+tr('With an extra dispatch fee, the buyer saves about '+pct(f.feeBuyer)+'.','مع رسم إرسال إضافي يوفّر المشتري نحو '+pct(f.feeBuyer)+'.');
el('change').textContent=tr('Planning the loads together gives about '+pct(f.advantage)+' more combined gain than taking the largest gain first. When the stone offer shrinks, CRR proposes moving stone with concrete so paper can go to the other plant.',
  'يزيد العائد المشترك بنحو '+pct(f.advantage)+' مقارنة باختيار أكبر مكسب أولاً. عندما يتقلص عرض الحجر يقترح CRR نقله مع الخرسانة ليذهب الورق إلى المنشأة الأخرى.');
for(const [label,value] of [
  [tr('Before review and fees','قبل المراجعة والرسوم'),f.beforeFees],
  [tr('After review and fees','بعد المراجعة والرسوم'),f.net]
]){
  const row=el('ledger').tBodies[0].insertRow();
  row.insertCell().textContent=label;row.insertCell().textContent='≈ '+pct(value)
}
const motion=el('motion'),end=38;
const draw=canvas.getContext('2d',{alpha:false})?landscape(canvas,{
  source:tr('Crushed concrete','خرسانة مكسّرة'),
  check:tr(pct(f.fines)+' fines · '+pct(f.limit)+' limit','دقائق '+pct(f.fines)+' · الحد '+pct(f.limit)),
  routes:f.routes,loads:[tr('Concrete','خرسانة'),tr('Stone','حجر'),tr('Paper','ورق')],
  sites:[tr('Plant 1','مصنع ١'),tr('Plant 2','مصنع ٢'),tr('Keep as is','دون تغيير')],
  terms:[tr('Crew','الفريق'),tr('Builder','المقاول')],
  gain:f.supplier,saving:f.buyer,fee:f.feeBuyer,outputMass:f.output+' '+tr('t','طن'),
  blocked:f.stoneLimit+' '+tr('t max','طن فقط'),
  trial:tr('Checking the trial','مراجعة التجربة'),
  seed:tr('Date packing house','مصنع تعبئة التمور'),
  moisture:tr('Moisture '+pct(f.moisture)+' · Limit '+pct(f.moistureLimit),'رطوبة '+pct(f.moisture)+' · الحد '+pct(f.moistureLimit))
}):null;

const heading=document.querySelector('h1'),intro=document.querySelector('.intro p');
const clamp=t=>Math.min(end,Math.max(0,t));
let t=0,playing=!reduced.matches&&!!draw,last=null,request=0,previous=null,words='',drag=null;
let copyBottom;
function paint(){
  const cue=el('gesture'),hide=t>3||!!drag;
  if(cue.hidden!==hide)cue.hidden=hide;
  const scene=frames.findLast(entry=>entry[0]<=t);
  if(scene!==previous){
    heading.replaceChildren(scene[1]+' ',document.createElement('em'));
    heading.lastChild.textContent=scene[2];intro.textContent=scene[3];
    if(previous&&playing&&!drag){
      const box=heading.parentNode;box.classList.remove('arrive');void box.offsetWidth;box.classList.add('arrive')
    }
    previous=scene;copyBottom=0
  }
  const caption=captions.findLast(entry=>entry[0]<=t)[1];
  if(words!==caption){
    words=caption;el('caption').innerHTML=words;
    rail.setAttribute('aria-valuetext',el('caption').textContent)
  }
  const progress=t/end*100;
  rail.style.setProperty('--progress',progress+'%');
  rail.setAttribute('aria-valuenow',Math.round(progress));
  if(!copyBottom)copyBottom=heading.parentNode.offsetTop+heading.parentNode.offsetHeight+8;
  if(draw)draw(t*59/end,copyBottom)
}
function tick(now){
  request=0;
  if(last!==null)t=clamp(t+Math.min(150,now-last)/1000);
  last=now;paint();
  if(t===end)playing=false;
  playback()
}
function playback(){
  if(playing&&!document.hidden&&!lab.open&&!drag){
    if(!request)request=requestAnimationFrame(tick)
  }else{
    cancelAnimationFrame(request);request=0;last=null
  }
  const label=t===end?tr('Replay','إعادة العرض'):playing?tr('Pause','إيقاف مؤقت'):tr('Play','تشغيل');
  if(motion.title===label)return;
  motion.title=label;motion.setAttribute('aria-label',label);
  el('icon').setAttribute('d',t===end?'M17 4V0L12 5L17 10V7A6 6 0 1 1 6 5L4 3A9 9 0 1 0 17 4':
     playing?'M4 2H8V18H4ZM12 2H16V18H12Z':'M4 1L19 10L4 19Z')
}
motion.hidden=false;
motion.onclick=()=>{if(t===end)t=0;playing=!playing;paint();playback()};
document.addEventListener('visibilitychange',playback);
window.addEventListener('resize',()=>{copyBottom=0;paint()});
reduced.addEventListener('change',()=>{if(reduced.matches){playing=false;playback()}});
rail.onkeydown=event=>{
  const times=captions.map(a=>a[0]);
  const target={Home:0,End:end,ArrowLeft:times.findLast(x=>x<t)??0,ArrowRight:times.find(x=>x>t)??end,
    ArrowDown:clamp(t-1),ArrowUp:clamp(t+1)}[event.key];
  if(typeof target!=='number')return;
  event.preventDefault();playing=false;t=target;paint();playback()
};
function seek(e){
  const dx=e.clientX-drag.x;
  const bounds=rail.getBoundingClientRect();
  // The strip seeks absolutely. Pulling the world left moves the camera east.
  t=clamp(drag.strip?end*(e.clientX-bounds.left)/bounds.width:drag.at-dx*end/bounds.width);
  paint()
}
for(const area of [canvas,rail]){
  area.onpointerdown=e=>{
    if(drag||e.button!==0)return;
    area.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,x:e.clientX,at:t,strip:area===rail};
    playback();if(drag.strip)seek(e)
  };
  area.onpointermove=e=>{if(drag?.id===e.pointerId)seek(e)};
  area.onlostpointercapture=e=>{
    if(drag?.id!==e.pointerId)return;
    if(t===end)playing=false;
    drag=null;playback()
  }
}
// Each question has a useful answer even with motion paused. Seek only on request.
const goals=[
  [tr('Use my surplus','استغلال الفائض'),1.5,
   tr('Who could use my leftovers?','من يستفيد من فائض المواد؟'),
   tr('A road builder could use '+f.output+' of the '+f.input+' tonnes after sorting. Pick a material below to check possible uses.',
      'قد يستفيد مقاول طرق من '+f.output+' طن من أصل '+f.input+' طنًا بعد الفرز. اختر مادة لاستكشاف استخداماتها.')],
  [tr('Source an input','توفير مادة'),32,
   tr('Which supplier should I check first?','أي مصدر أفحص أولًا؟'),
   tr('Date seeds meet the moisture limit for carbon media. Ask for a wood chip test before comparing offers.',
      'رطوبة نوى التمر مناسبة لوسط الكربون. اطلب فحص رقائق الخشب قبل مقارنة العروض.')],
  [tr('Compare costs','مقارنة التكاليف'),13,
   tr('Will the saving survive delivery?','هل يبقى الوفر بعد التوصيل؟'),
   tr('With an extra dispatch fee the builder saves about '+pct(f.feeBuyer)+' instead of '+pct(f.buyer)+'. Confirm the full delivered price.',
      'مع رسم الإرسال الإضافي يوفّر المقاول نحو '+pct(f.feeBuyer)+' بدلًا من '+pct(f.buyer)+'. تحقّق من السعر شاملًا التوصيل.')],
  [tr('Plan capacity','تخطيط السعة'),24,
   tr('What if a plant cuts its intake?','ماذا لو انخفضت سعة مصنع؟'),
   tr('The stone no longer fits at Plant 2. CRR moves it beside concrete in the proposed plan. Confirm capacity before accepting.',
      'لم يعد المصنع الثاني يتسع للحجر. يقترح CRR وضعه مع الخرسانة. تحقّق من السعة قبل القبول.')],
  [tr('Check quality','فحص الجودة'),5.6,
   tr('Does this batch meet the spec?','هل تطابق الحمولة المواصفات؟'),
   tr('Fine particles are '+pct(f.fines)+' against a '+pct(f.limit)+' limit. Verify the remaining specifications and permissions before use.',
      'نسبة الدقائق '+pct(f.fines)+' والحد '+pct(f.limit)+'. راجع بقية المواصفات والتصاريح قبل الاستخدام.')],
  [tr('Verify results','مراجعة النتائج'),27,
   tr('How much value did we keep?','كم بقي من المكسب؟'),
   tr('The trial retained about '+pct(f.net)+' of the revised forecast. Check both parties’ records and fees before reporting a gain.',
      'حققت التجربة نحو '+pct(f.net)+' من التوقع المعدّل. راجع سجلات الطرفين والرسوم قبل إعلان المكسب.')]
];
let goal=0,manual=false;
const intents=['supply','source','cost',null,'quality',null];
function decision(value,i){
  const entries=Object.entries(f.uses[value]);
  const [use,status]=entries.find(([,state])=>state==='INVESTIGATE')||
    entries.find(([,state])=>state==='MISSING_INPUT')||entries[0]||[];
  const name=tr(value,translations[value]||value);
  const label=tr(use,translations[use]||use);
  const next=!status ? tr('Try another material. No use matches this profile yet.','جرّب مادة أخرى. لم نجد استخدامًا مطابقًا بعد.')
    :status==='CONFLICT'?tr('This use falls outside the limits. Check another input before pricing.',
      'هذه المادة خارج حدود الاستخدام. افحص مادة أخرى قبل التسعير.')
    :status==='MISSING_INPUT'?tr('Ask for the missing test before comparing offers.',
      'اطلب نتيجة الفحص الناقصة قبل مقارنة العروض.')
    :i===1?tr('Compare other inputs for this use against the same requirements.',
      'قارن المواد الأخرى لهذا الاستخدام وفق المتطلبات نفسها.')
    :i===2?tr('Compare transport and processing with the current cost. A material match alone cannot predict savings.',
      'قارن النقل والمعالجة بالتكلفة الحالية. تطابق المادة وحده لا يحدد الوفر.')
    :i===4?tr('Verify the batch test and permissions before accepting this material.',
      'تحقّق من فحص الدفعة والتصاريح قبل قبول هذه المادة.')
    :tr('Ask a buyer to confirm the specification and volume they can take.',
      'اطلب من المشتري تأكيد المواصفات والكمية التي يستطيع استلامها.');
  return [status?name+' · '+label:name,next]
}
function chooseGoal(i){
  goal=i;
  const [,time,title,answer]=goals[i];
  const value=sample.value,slug=f.samples[value];
  const specific=intents[i]&&(slug!=='construction'||i===1);
  const workspace=lab.querySelector('.ways a');
  if(workspace?.hasAttribute('data-invited')){
    const group=workspace.parentElement;
    const anchor=intents[i]?el('clues'):el('jump');
    if(anchor.nextElementSibling!==group)anchor.after(group)
  }
  if(workspace){
    const target=new URL(workspace.href);
    target.searchParams.delete('start');target.searchParams.delete('network');
    if(i===3)target.searchParams.set('network','1');
    else if(i!==5)target.searchParams.set('start',i===1?'need':'offer');
    if(workspace.dataset.invited!==undefined){
      target.searchParams.delete('start');target.searchParams.delete('network');
      const targets=['road-sample-standard','need','road-sample-extra',
        arabic?'network_ar':'network_en','road-missing-standard','reviews'];
      target.searchParams.set('destination',specific?intents[i]+'-'+slug:targets[i]);
      workspace.textContent=i===3?tr('Open network plan','فتح خطة الشبكة'):
        i===5?tr('Open reviews','فتح المراجعات'):
        tr('Continue with ','متابعة مع ')+tr(value,translations[value]||value)
    }
    workspace.href=target.href
  }
  [...el('goals').children].forEach((b,k)=>b.setAttribute('aria-pressed',String(k===i)));
  const [heading,detail]=specific?decision(value,i):[title,answer];
  el('question').textContent=heading;
  el('answer').textContent=i===1&&value==='Date seeds'?answer:detail;
  el('materialTitle').textContent=intents[i]?tr('What could it become?','ماذا يمكن أن تصبح؟'):
    tr('Explore a separate material','استكشف مادة أخرى بشكل مستقل');
  el('jump').firstChild.textContent=specific?tr('Watch the story example ','شاهد مثال القصة '):tr('Show in the story ','شاهد في القصة ');
  el('jump').onclick=()=>{
    playing=false;t=time;lab.close();paint();playback();rail.focus({preventScroll:true})
  }
}
goals.forEach(([label],i)=>{
  const b=document.createElement('button');b.textContent=label;
  b.onclick=()=>{
    goal=i;lab.dataset.chosen='1';
    if(!manual&&i<2)sample.value=examples[i];
    showUses()
  };
  el('goals').append(b)
});
chooseGoal(0);
function explore(){
  if(!lab.dataset.chosen){
    chooseGoal(t<4?0:t<7.5?4:t<15.4?2:t<25.35?3:t<28.8?5:t<34.1?1:0);
    sample.value=t>=28.8&&t<34.1?'Date seeds':'Crushed concrete'
  }
  showUses();lab.showModal();lab.scrollTop=0;playback()
}
lab.onchange=()=>{manual=true;lab.dataset.chosen='1'};
el('samples').addEventListener('click',()=>{manual=true;lab.dataset.chosen='1'});
lab.querySelectorAll('.close').forEach(b=>b.onclick=()=>lab.close());
lab.addEventListener('close',()=>{playback();if(document.activeElement===document.body)el('methods').focus({preventScroll:true})});
lab.onclick=e=>{
  const r=lab.getBoundingClientRect();
  if(e.target===lab&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))lab.close()
};
el('methods').onclick=explore;
if(el('login').tagName==='BUTTON')el('login').onclick=explore;
// Only bounded indexes for this public example cross the language switch.
const switcher=el('switch');
function carryExample(e){
  const link=e.currentTarget;
  link.hash=[Math.round(t*10),+playing,+lab.open,goal,Math.max(0,sample.selectedIndex)].join('-')
}
el('lang').onclick=carryExample;
switcher.onclick=carryExample;
let openExample=document.body.dataset.view==='demo';
if(/^#\d{1,3}-[01]-[01]-[0-5]-\d{1,2}$/.test(location.hash)){
  const [position,run,open,i,selected]=location.hash.slice(1).split('-').map(Number);
  t=clamp(position/10);playing=playing&&!!run&&t<end;openExample=!!open;
  if(open&&selected<sample.length){
    manual=true;chooseGoal(i);sample.selectedIndex=selected;lab.dataset.chosen='1'
  }
}
const resume=new URLSearchParams(location.search).get('example')||'';
for(const [title,slug] of Object.entries(f.samples)){
  const i=intents.findIndex(intent=>intent&&resume===intent+'-'+slug);
  if(i<0||location.hash)continue;
  manual=true;sample.value=title;goal=i;lab.dataset.chosen='1';openExample=true;break
}
paint();
if(openExample)explore();
playback();
