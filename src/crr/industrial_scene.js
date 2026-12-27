/* Original orthographic model. World coordinates are projected in drawing units.
   Cache terrain and buildings separately so the trucks can pass behind the mills. */
function district(canvas, reduced, motion) {
  const W=1000,H=800, tau=Math.PI*2, sin=Math.sin,cos=Math.cos;
  const scale=Math.min(2,Math.max(1,window.devicePixelRatio*canvas.clientWidth/W));
  function layer(el=document.createElement('canvas')){
    el.width=W*scale; el.height=H*scale;
    const ctx=el.getContext('2d');
    ctx.scale(scale,scale);ctx.lineJoin='round';ctx.lineCap='round';
    return ctx;
  }
  const ground=layer(), works=layer(),frame=layer(canvas);
  let g=ground,seed=4162;
  const rand=()=> (seed=seed*16807%2147483647)/2147483647;
  const P=(x,y,z=0)=>[500+.866*(x-y),398+.465*(x+y)-.885*z];
  function shape(points,fill,stroke,width=1){
    g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));
    if(fill){g.closePath();g.fillStyle=fill;g.fill()}
    if(stroke){g.strokeStyle=stroke;g.lineWidth=width;g.stroke()}
  }
  const poly=(pts,color)=>shape(pts.map(v=>P(...v)),color);
  const line=(pts,color,w)=>shape(pts.map(v=>P(...v)),null,color,w);
  function spot(x,y,z,r,color,aspect=.52){
    g.beginPath();g.ellipse(...P(x,y,z),r,r*aspect,0,0,tau);
    g.fillStyle=color;g.fill();
  }
  const white=['#fffef5','#dbd8c9','#959f9e'], tin=['#dae1df','#a9b6b3','#546764'],
        ink=['#526862','#344c49','#152e30'], clay=['#ff9556','#e75219','#983713'],
        sand=['#edcfa2','#d5ae80','#ae865a'],glass=['#a8c6c4','#628887','#254949'];
  function rect(x,y,w,d,z,c){
    poly([ [x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]],c);
  }
  function box(x,y,w,d,h,p,z=0){
    const a=x+w,b=y+d,t=z+h;
    poly([ [x,b,z],[a,b,z],[a,b,t],[x,b,t]],p[1]);
    poly([ [a,y,z],[a,b,z],[a,b,t],[a,y,t]],p[2]);
    rect(x,y,w,d,t,p[0]);
  }
  function shadow(x,y,w,d,h){
    const a=x+w,b=y+d,l=h*.85,k=h*.19;
    poly([ [x,y],[a+l,y-k],[a+l,b-k],[a,b],[x,b]],'#343b3938');
    rect(x-2,y-1,w+6,d+3,0,'#252d3030');
  }
  function drum(x,y,z,r,h,p=white){
    const [u,v]=P(x,y,z),t=v-.885*h;
    const shade=g.createLinearGradient(u-r,v,u+r,v);
    for(const [n,c] of [ [0,p[1]],[.22,p[0]],[.49,p[1]],[.79,p[2]],[1,p[2]]])
      shade.addColorStop(n,c);
    g.fillStyle=shade;g.beginPath();g.ellipse(u,v,r,.54*r,0,0,Math.PI);
    g.lineTo(u-r,t);g.lineTo(u+r,t);g.fill();
    spot(x,y,z+h,r,p[0],.54);spot(x,y,z+h,r*.87,p[1],.54);
  }
  // Cut limestone, a wind-eroded escarpment and a surveyed grid.
  const edge=[ [-280,-228],[-221,-280],[198,-280],[278,-201],[278,181],
    [201,268],[15,268],[-28,289],[-162,289],[-276,194]];
  g.save();g.shadowColor='#705b3938';g.shadowBlur=38*scale;g.shadowOffsetY=25*scale;
  poly(edge.map(([x,y])=>[x,y,-38]),'#b4976d');g.restore();
  for(let i=2;i<9;i++){
    const [x,y]=edge[i],[u,v]=edge[i+1];
    for(const [top,bottom,c] of [ [0,-40,'#bc986c'],[-23,-25,'#d2b080'],[-10,-17,'#a3835d'],[0,-6,'#e6c896']]){
      poly([ [x,y,top],[u,v,top],[u,v,bottom],[x,y,bottom]],c);
      if(u-x<v-y)poly([ [x,y,top],[u,v,top],[u,v,bottom],[x,y,bottom]],'#48311837');
    }
  }
  poly(edge,'#e7cea3');g.save();g.clip();
  for(let y=-400;y<380;y+=6){
    let pts=[];
    for(let x=-340;x<=340;x+=8)pts.push([x,y+8*sin(x*.03+y*.01)+24*sin(x*.012+y*.016)]);
    line(pts,'#fff3d452',.9);
  }
  for(let i=0;i<4300;i++)spot(rand()*570-285,rand()*570-285,0,.3+rand()*1.25,
    rand()<.5?'#aa784845':'#fff1cfa0');
  function ridge(x,y,w,d,h){
    const ring=Array.from({length:46},(_,i)=>{
      const t=i*tau/46,rough=1+.07*sin(t*7)+.045*sin(t*11);
      return [w*cos(t)*rough,d*sin(t)*rough];
    });
    for(let k=0;k<h;k+=3){
      const pts=ring.map(([u,v])=>[x+u*(1-k/h*.8)+k*.2,y+v*(1-k/h*.75),k]);
      poly(pts.map(([x,y,z])=>[x,y,z-3]),'#b89062');poly(pts,k%9?'#e3bd86':'#f5d6a4');
    }
  }
  ridge(-95,-283,120,48,36);ridge(-272,-40,42,135,30);ridge(170,-280,110,45,24);
  ridge(-70,278,100,32,18);ridge(281,78,36,80,21);
  g.restore();
  function road(points,w=22){
    line(points,'#f9edd1',w+7);line(points,'#767d75',w);
    line(points,'#9da19a',w-3);
    g.setLineDash([4,5]);line(points,'#f9f5db',1);g.setLineDash([]);
  }
  road([ [-117,-232],[-117,226],[101,226],[101,-232],[-117,-232]],12);
  road([ [0,-269],[0,263]]);
  for(const y of [-182,0,182])road([ [-171,y],[0,y]]);
  for(const y of [-132,132])road([ [0,y],[163,y]]);
  const depots=[ [-189,-182],[-189,0],[-189,182],[175,-132],[175,132]];
  depots.forEach(([x,y],i)=>{
    const w=i<3?63:74;
    rect(x-w,y-65,w*2,130,0,'#b2a998');rect(x-w,y-65,w*2-3,127,1,'#ded9c9');
    for(let j=0;j<7;j++){
      line([ [x-w+j*18,y-65,1],[x-w+j*18,y+62,1]],'#c4c1b5',.65);
      line([ [x-w,y-64+j*19,1],[x+w-3,y-64+j*19,1]],'#c4c1b5',.65);
    }
    for(let j=0;j<5;j++)line([ [x+6+j*8,y+46,1],[x+6+j*8,y+58,1]],'#ffffed',1.3);
  });
  function palm(x,y,s){
    line([ [x,y],[x+19*s,y-5*s]],'#523c2938',2*s);
    line([ [x,y],[x-1,y,18*s]],'#69553a',2.6*s);
    for(let j=0;j<11;j++){
      const a=j*2.4,l=s*(7+rand()*7),u=l*sin(a),v=l*cos(a);
      poly([ [x-1,y,18*s],[x+u*.6+v*.17,y+v*.6-u*.17,22*s],
        [x+u,y+v,15*s],[x+u*.55-v*.12,y+v*.55+u*.12,21*s]],
        ['#617249','#435732','#253e2f','#96a161'][j%4]);
    }
  }
  for(const [x,y] of [ [-88,-205],[64,-183],[-74,-73],[61,58],[-64,230],[157,30],[239,-27],[216,227],[-204,91]]){
    for(let i=0;i<17;i++){
      const a=x+rand()*27,b=y+rand()*23;
      spot(a,b,0,3+rand()*4,'#6655354d');spot(a,b,2,2+rand()*3,i%2?'#858952':'#b89561',.85);
    }
    for(let i=0;i<3;i++)palm(x+rand()*22,y+rand()*16,.75+rand()*.65);
  }
  function solar(x,y){
    for(let a=0;a<3;a++)for(let b=0;b<5;b++){
      const u=x+17*a,v=y+10*b;
      rect(u+3,v-1,15,8,0,'#3c3e3a62');
      poly([ [u,v,4],[u+15,v,4],[u+15,v+8,1],[u,v+8,1]],'#44636b');
      for(let k=1;k<4;k++)line([ [u+k*3.75,v,4],[u+k*3.75,v+8,1]],'#abc2bd',.42);
      line([ [u,v+4,2.5],[u+15,v+4,2.5]],'#afc4c5',.5);
    }
  }
  solar(-90,55);
  function mast(x,y){
    for(const d of [-1,1]){
      line([ [x+8*d,y,0],[x+2*d,y,48],[x,y,63]],'#465552',1.8);
      for(let z=0;z<48;z+=8)line([ [x+d*(8-z/8),y,z],[x-d*(7-z/8),y,z+8]],'#55615c',1);
    }
    for(let z of [43,55])line([ [x-12,y,z],[x+12,y,z]],'#49504c',2);
  }
  for(let y of [-109,9,127]){
    mast(56,y);
    if(y<127)for(let d of [-12,12]){
      line(Array.from({length:18},(_,j)=>[56+d,y+118*j/17,55-10*sin(j*Math.PI/17)]),'#4a514f',.85);
    }
  }
  g=works;
  function mill(x,y,w,d,h,p=white){
    shadow(x,y,w,d,h);
    box(x,y,w,d,h,p);
    for(let a=3;a<w;a+=3)line([ [x+a,y+d,0],[x+a,y+d,h]],'#17211f22',.8);
    for(let a=2;a<d;a+=3)line([ [x+w,y+a,0],[x+w,y+a,h]],'#19252533',1);
    box(x-1,y-1,w+2,d+2,2,white,h);
    for(let a=2;a<w;a+=4)line([ [x+a,y,h+2],[x+a,y+d,h+2]],'#54666044',.85);
    for(let a=4;a<w-4;a+=8)box(x+a,y+d,6,1,5,glass,h-10);
    for(let a=4;a<d-8;a+=15){
      box(x+w,y+a,1,11,13,ink);box(x+w,y+a+1,1.3,9,11,tin);
      box(x+w,y+a-1,3,13,1,clay,13);
    }
    for(let a=5;a<w-10;a+=19){
      box(x+a,y+6,11,9,3,tin,h+2);
      spot(x+a+5,y+10,h+5,3.2,'#50615e');
    }
  }
  function tank(x,y,h,r){
    shadow(x-r*.72,y-r*.72,r*1.5,r*1.5,h);
    drum(x,y,0,r,h);drum(x,y,h*.69,r+.2,4,clay);
    drum(x,y,h,r*.96,1.5);drum(x,y,h+1.5,r*.24,3,tin);
    for(let j=0;j<2;j++)line([ [x+r*.64+j*2,y+r*.68-j*2,0],[x+r*.64+j*2,y+r*.68-j*2,h+4]],'#32433e',.8);
  }
  function container(x,y,p){
    box(x,y,26,10,10,p);
    for(let j=2;j<26;j+=2)line([ [x+j,y+10,0],[x+j,y+10,10]],'#25272445',1);
  }
  function crane(x,y){
    shadow(x,y,6,6,119);
    for(let i=0;i<2;i++)line([ [x+i*6,y],[x+i*6,y,121]],'#b65020',2.2);
    for(let i=0;i<20;i++)line([ [x+(i%2)*6,y,i*6],[x+6-(i%2)*6,y,i*6+6]],'#ed6d25',2);
    for(let z of [112,119])line([ [x-27,y,z],[x+91,y,z]],'#b7501a',2.6);
    for(let j=0;j<19;j++)line([ [x-26+j*6,y,112+j%2*7],[x-20+j*6,y,119-j%2*7]],'#f57a27',2);
    line([ [x-23,y,119],[x+3,y,141],[x+81,y,119]],'#3f4742',1.3);
    line([ [x+3,y,119],[x+3,y,141]],'#da6019',3);
    box(x-26,y-3,15,8,10,ink,107);box(x+6,y-4,9,9,10,clay,103);
    for(let j=0;j<=3;j+=3)line([ [x+61+j,y,113],[x+61+j,y,70]],'#42483f',.9);
    box(x+60,y-1,5,3,5,clay,65);
  }
  function pile(x,y,r,c){
    for(let i=0;i<28;i++){
      const a=tau*i/28,b=tau*(i+1)/28;
      poly([ [x+3,y-2,r],[x+cos(a)*r,y+sin(a)*r,1],[x+cos(b)*r,y+sin(b)*r,1]],c[(cos(a)>.3?2:0)+i%2]);
    }
  }
  // Concrete works, stone yard, baling shed and two processors.
  crane(-230,-202);mill(-230,-172,65,36,30);
  for(let j=0;j<3;j++)tank(-192+j*21,-216,56,11);
  for(let j=0;j<22;j++)box(-180+rand()*38,-170+rand()*22,7,6,5+rand()*9,j%2?tin:white);
  mill(-238,-53,52,46,45,tin);
  for(let j=0;j<3;j++)pile(-218+j*34,22,21,['#9f917e','#b9ab91','#645e53','#77705f']);
  for(let j=0;j<2;j++)line([ [-211,-20+j*7,44],[-148,15+j*7,27]],'#425250',4);
  mill(-232,132,62,70,37);
  for(let j=0;j<3;j++)for(let k=0;k<3;k++){
    box(-166+j*10,181+k*12,9,11,14,sand);box(-163+j*10,181+k*12,1,11,14.4,white);
  }
  container(-209,219,clay);container(-176,219,ink);
  for(let j=0;j<2;j++){
    const x=150+j*27;
    shadow(x,-161,9,9,122);
    drum(x,-161,0,8,121);for(let z=78;z<119;z+=17)drum(x,-161,z,8.1,8,clay);
    drum(x,-161,121,8,2,ink);
  }
  mill(126,-140,84,58,52);
  for(let j=0;j<3;j++)tank(225,-171+27*j,69,14);
  container(158,-79,ink);
  for(let j=0;j<3;j++)tank(135+j*24,96,74,14);
  mill(128,117,79,50,39,ink);
  tank(218,125,55,17);tank(220,164,38,19);
  container(135,176,clay);container(165,176,tin);

  const routes=[
    [-182,-132,'#f15920'],[0,-132,'#f15920'],[0,132,'#007865'],[182,132,'#007865']
  ].map(([a,b,color])=>{
    const d=Math.sign(b-a);
    const pts=[ [-126,a],[-16,a],[-7,a+d*3],[0,a+d*14],[0,b-d*14],[7,b-d*3],[16,b],[105,b]];
    const lengths=pts.slice(1).map(([x,y],i)=>Math.hypot(x-pts[i][0],y-pts[i][1]));
    return {pts,lengths,total:lengths.reduce((a,b)=>a+b),color};
  });
  const segments={A:[0,1],B:[0],C:[2],D:[3]};
  let current=[],next=[],began=0,handle=0,visible=true,painted=-100;
  function draw(t){
    const ratio=reduced.matches||stopped?1:Math.min(1,Math.max(0,(t-began)/960));
    g=frame;g.clearRect(0,0,W,H);g.drawImage(ground.canvas,0,0,W,H);
    for(const i of next){
      const {pts,color}=routes[i];
      const path=pts.map(p=>P(...p));
      if(!current.includes(i)&&ratio<1){
        g.setLineDash([ratio*routes[i].total,1000]);
      }
      shape(path,null,'#fff3dc',12);shape(path,null,color,8);
      g.setLineDash([]);
    }
    for(const i of next){
      const {pts,lengths,total,color}=routes[i];
      let l=((t/13000+i*.33)%1)*total;
      if(!current.includes(i)&&l>ratio*total)continue;
      let j=0;while(j<lengths.length-1&&l>lengths[j])l-=lengths[j++];
      const [x,y]=pts[j],[u,v]=pts[j+1],k=l/lengths[j];
      const a=x+(u-x)*k,b=y+(v-y)*k;
      spot(a+3,b,0,13,'#24372d65');
      const vertical=Math.abs(v-y)>Math.abs(u-x);
      box(a-(vertical?4:10),b-(vertical?10:4),vertical?8:20,vertical?20:8,5,ink);
      box(a-(vertical?4:10),b-(vertical?(v>y?10:2):4),vertical?8:12,vertical?12:8,7,white,4);
      box(a+(vertical?-4:4),b+(vertical?(v>y?4:-10):-4),vertical?8:6,vertical?6:8,6,
          color==='#007865'?ink:clay,3);
    }
    g.drawImage(works.canvas,0,0,W,H);
  }
  let stopped=false,offset=0,frozen=0;
  motion.onclick=()=>{
    stopped=!stopped;
    if(stopped)frozen=performance.now()-offset;
    else offset=performance.now()-frozen;
    const label=stopped?tr('Resume traffic','تشغيل حركة الشاحنات'):tr('Pause traffic','إيقاف حركة الشاحنات');
    motion.setAttribute('aria-label',label);motion.title=label;
    motion.querySelector('path').setAttribute('d',stopped?'M5 2 18 10 5 18Z':'M5 3h3v14H5z M12 3h3v14h-3z');
    start();
  };
  function tick(t){
    if(t-painted>31){draw(t-offset);painted=t}
    if(!stopped&&!reduced.matches&&visible&&!document.hidden)handle=requestAnimationFrame(tick);
  }
  function start(){
    cancelAnimationFrame(handle);
    draw(reduced.matches?1100:stopped?frozen:performance.now()-offset);
    if(!stopped&&!reduced.matches&&visible&&!document.hidden)handle=requestAnimationFrame(tick);
  }
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;start()}).observe(canvas);
  document.addEventListener('visibilitychange',start);reduced.addEventListener('change',start);
  return selected=>{
    current=next;next=selected.flatMap(id=>segments[id]);
    began=stopped?frozen:performance.now()-offset;start();
  };
}
