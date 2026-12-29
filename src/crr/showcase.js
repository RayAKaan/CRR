// One clock controls geometry, light, focus and copy. Drag the road in either direction.
const el=id=>document.getElementById(id);
const arabic=document.documentElement.lang==='ar';
const tr=(en,ar)=>arabic?ar:en;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const pct=n=>n+tr('%','٪');
const f=facts, lab=el('lab'), sample=el('sample'), rail=el('rail'), canvas=el('model');
const frames=[
  [0,tr('A building falls.','ينتهي عمر مبنى.'),tr('A road begins.','ويبدأ طريق.'),
    tr('CRR finds who could use your leftover materials and checks the benefit for both sides.',
       'يبحث CRR عمّن يحتاج مخلفاتك الصناعية ويتحقق من جدوى المسار للطرفين.')],
  [7.5,tr('Less new stone.','حجر جديد أقل.'),tr('More value.','قيمة أكبر.'),
    tr('The crew could earn about '+pct(f.supplier)+' more. The buyer could spend about '+pct(f.buyer)+' less.',
       'قد يزيد عائد الفريق بنحو '+pct(f.supplier)+' وتنخفض تكلفة المشتري بنحو '+pct(f.buyer)+'.')],
  [15.4,tr('One space.','مكان واحد.'),tr('Two loads.','وحمولتان.'),
    tr('CRR compares every feasible combination in this example, across both plants.',
       'يقارن CRR جميع التركيبات الممكنة في هذا المثال عبر المنشأتين.')],
  [20.4,tr('The offer changes.','يتغير العرض.'),tr('So does the route.','فيتغير المسار.'),
    tr('CRR spots the new limit and proposes another plan for review.',
       'يرصد CRR الحد الجديد ويقترح خطة بديلة للمراجعة.')],
  [25.35,tr('Did it work?','هل نجحت الخطة؟'),tr('Check the outcome.','لنراجع النتيجة.'),
    tr('CRR compares what each side reports with the revised forecast.',
       'يقارن CRR ما يبلّغ عنه كل طرف بالتوقع المعدّل.')],
  [28.8,tr('Start with a need.','ابدأ باحتياج.'),tr('Find a material.','واكتشف مادة.'),
    tr('A carbon producer needs a new input. CRR checks nearby possibilities.',
       'يحتاج منتج للكربون إلى مادة خام جديدة. يفحص CRR البدائل المحتملة.')],
  [34.1,tr('Your waste.','مخلّفاتك اليوم'),tr('Their raw material.','موادّهم الخام غدًا.'),
    tr('From concrete to date seeds, follow a material to its next possible use.',
       'من الخرسانة إلى نوى التمر، تتبّع المادة إلى استخدامها المحتمل التالي.')]
];
const captions=[
  [0,tr('A crew has crushed concrete. A road builder needs <strong>aggregate.</strong>',
        'لدى فريق الهدم خرسانة مكسرة. ويحتاج مقاول طرق إلى <strong>ركام.</strong>')],
  [3.1,tr('CRR checks the match. Can this load replace <strong>new stone?</strong>',
          'يفحص CRR التوافق. هل تحلّ هذه الحمولة محل <strong>الحجر الجديد؟</strong>')],
  [5.1,tr('Fine particles measure <strong>'+pct(f.fines)+'</strong>. The buyer allows up to '+pct(f.limit)+'.',
          'نسبة الحبيبات الناعمة <strong>'+pct(f.fines)+'</strong>. الحد الأقصى للمشتري '+pct(f.limit)+'.')],
  [7.5,tr('The comparison includes <strong>transport, testing, processing</strong> and disposal.',
          'تأخذ المقارنة في الحسبان <strong>النقل والفحص والمعالجة</strong> والتخلص من المتبقي.')],
  [11.3,tr('After sorting, <strong>'+pct(f.usable)+' of the load</strong> could become road base.',
           'بعد الفرز يمكن استخدام <strong>'+pct(f.usable)+' من الحمولة</strong> في أساس الطريق.')],
  [15.4,tr('The second plant has room for <strong>stone or paper.</strong> Which should it take?',
           'تتسع المنشأة الثانية <strong>للحجر أو الورق.</strong> أيّهما تختار؟')],
  [17.75,tr('Stone. About <strong>'+pct(f.advantage)+' more combined gain</strong> than picking the biggest gain first.',
            'الحجر. عائد مشترك أعلى بنحو <strong>'+pct(f.advantage)+'</strong> مقارنة باختيار أكبر عرض أولاً.')],
  [20.4,tr('The plant can now take only <strong>'+f.stoneLimit+' tonnes.</strong> The stone batch must stay together.',
           'تقبل المنشأة الآن <strong>'+f.stoneLimit+' أطنان</strong> فقط. ولا يمكن تقسيم دفعة الحجر.')],
  [22.9,tr('Stone can join concrete at the first plant. <strong>Paper fits here.</strong>',
           'يمكن ضم الحجر إلى الخرسانة في المنشأة الأولى. <strong>فيتسع المكان للورق.</strong>')],
  [25.35,tr('The trial retains about <strong>'+pct(f.net)+' of the forecast gain</strong> after review and fees.',
            'تحتفظ التجربة بنحو <strong>'+pct(f.net)+' من العائد المتوقع</strong> بعد المراجعة والرسوم.')],
  [28.8,tr('What about the <strong>seeds</strong> a date factory leaves behind?',
           'ماذا عن <strong>النوى</strong> المتبقي في مصنع التمور؟')],
  [31.35,tr('<strong>Date seeds</strong> meet the moisture limit. Wood chips still need a test.',
            '<strong>نوى التمر</strong> ضمن حد الرطوبة. أما رقائق الخشب فتحتاج إلى فحص.')],
  [34.1,tr('Choose a material to see <strong>where it could go.</strong>',
           'اختر مادة لتعرف <strong>أين يمكن استخدامها.</strong>')]
];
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
el('take').textContent=tr('For road base, the crew could earn about '+pct(f.supplier)+' more than its current net return. The buyer could spend about '+pct(f.buyer)+' less than buying new stone, including transport and processing.',
  'في أساس الطريق قد يزيد صافي عائد الفريق بنحو '+pct(f.supplier)+'، وقد يوفر المشتري نحو '+pct(f.buyer)+' من تكلفة الحجر الجديد بعد النقل والمعالجة.');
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
  buyer:tr('Possible buyer','مقاول طرق محتمل'),
  check:tr('Within limit','ضمن الحدّ'),
  haul:tr(f.km+' km to the plant',f.km+' كم إلى المنشأة'),
  output:tr(pct(f.usable)+' usable',pct(f.usable)+' صالح للاستخدام'),
  stone:tr('Stone · '+f.input+' t','حجر · '+f.input+' طن'),
  paper:tr('Paper','ورق'),alert:tr('Offer changed','تغيّر العرض'),
  swap:tr('Paper · '+f.input+' t','ورق · '+f.input+' طن'),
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
function explore(){
  if(!lab.dataset.chosen)sample.value=t>=28.8&&t<34.1?'Date seeds':'Crushed concrete';
  showUses();lab.showModal();lab.scrollTop=0;playback()
}
lab.onchange=()=>{lab.dataset.chosen='1'};
el('samples').addEventListener('click',()=>{lab.dataset.chosen='1'});
lab.querySelectorAll('.close').forEach(b=>b.onclick=()=>lab.close());
lab.addEventListener('close',()=>{playback();if(document.activeElement===document.body)el('methods').focus({preventScroll:true})});
lab.onclick=e=>{
  const r=lab.getBoundingClientRect();
  if(e.target===lab&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))lab.close()
};
el('methods').onclick=explore;
if(el('login').tagName==='BUTTON')el('login').onclick=explore;
paint();
if(document.body.dataset.view==='demo')explore();
playback();
