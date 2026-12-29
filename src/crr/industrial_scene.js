// World units are relative to the road. The camera and all the moving parts
// share one playhead so an interruption never separates a load from its truck.
function landscape(canvas,tag){
  const screen=canvas.getContext('2d',{alpha:false});
  let c=screen,w,h,unit,road,ratio,seed;
  const ink='#10262c',dark='#203b42',steel='#526972',white='#fff2d6',
    sun='#ffbe43',red='#ee4826',shadow='#973526',pi=Math.PI;
  const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296);
  function ease(a,b,t){const k=Math.max(0,Math.min(1,(t-a)/(b-a)));return k*k*(3-2*k)}
  function gradient(y,z,...colors){
    const g=c.createLinearGradient(0,y,0,z);
    colors.forEach((v,i)=>g.addColorStop(i/(colors.length-1),v));return g;
  }
  function box(fill,x,y,a,b){c.fillStyle=fill;c.fillRect(x,y,a,b)}
  function path(points){
    c.beginPath();c.moveTo(points[0],points[1]);
    for(let i=2;i<points.length;i+=2)c.lineTo(points[i],points[i+1]);
  }
  function poly(color,...points){path(points);c.closePath();c.fillStyle=color;c.fill()}
  function line(color,width,...points){path(points);c.lineWidth=width;c.strokeStyle=color;c.stroke()}
  function oval(fill,x,y,a,b=a){c.beginPath();c.ellipse(x,y,a,b,0,0,2*pi);c.fillStyle=fill;c.fill()}
  function at(x,y,scale,draw,angle=0,flip=false){
    c.save();c.translate(x,y);c.rotate(angle);c.scale(flip?-scale:scale,scale);draw();c.restore()
  }
  function cable(color,width,x,y,a,b,drop){
    c.beginPath();c.moveTo(x,y);c.quadraticCurveTo((x+a)/2,(y+b)/2+drop,a,b);
    c.strokeStyle=color;c.lineWidth=width;c.stroke()
  }
  function palm(color,light){
    poly(color,-4,1,-1,-52,-6,-109,-1,-112,4,-54,5,0);
    for(let j=0;j<12;j++){
      const a=j*.45-4.04;
      at(-3,-106,.7+rand()*.45,()=>{
        const hue=j%3?color:light;
        poly(hue,0,0,14,-9,27,-9,41,-1,53,15,38,5,24,1);
        for(let k=6;k<48;k+=3){
          const y=-6+((k-19)**2)*.019;
          poly(hue,k,y-1,k+5,y+1,k+3,y+5+rand()*8)
        }
      },a);
    }
    oval(color,-4,-106,8,10)
  }
  function rock(x,y,s,palette){
    const [a,b,d]=palette;
    poly(b,x-s,y,x-s*.84,y-s*.7,x+s*.16,y-s,x+s*.78,y-s*.76,x+s,y,x,y+s*.15);
    poly(a,x-s*.84,y-s*.7,x+s*.16,y-s,x+s*.78,y-s*.76,x,y-s*.43);
    poly(d,x,y-s*.43,x+s*.78,y-s*.76,x+s,y,x-s*.2,y+s*.14)
  }
  const stone=['#fff0ce','#bcaca0','#706469'];
  function mound(x,y,s,colors=stone){
    at(x,y,s,()=>{
      poly(colors===stone?concrete:colors[1],-170,0,-69,-56,-13,-92,41,-81,170,0);
      for(let i=0;i<460;i++){
        const rx=rand()*340-170, ry=-rand()*(1-Math.abs(rx)/170)*90;
        rock(rx,ry,rand()*9+2,rx>25&&rand()>.25?[colors[1],colors[2],colors[2]]:colors)
      }
    })
  }
  function crane(color,lit){
    box(color,-4,-198,10,198);
    for(let y=-183;y<0;y+=12){
      box(lit,-4,y,2,12);line(lit,1,-4,y,5,y+10,-4,y+10)
    }
    box(color,-48,-195,218,4);
    for(let x=-48;x<168;x+=9)line(color,1,x,-195,x+4,-201,x+9,-195);
    line(color,1,-48,-201,168,-201);line(color,2,-7,-199,0,-224,7,-199);
    line(color,1,-44,-199,0,-224,152,-199,0,-224,73,-199);
    box(color,-43,-192,25,14);box(color,5,-192,11,12);
    line(color,1,118,-193,118,-100,121,-100,121,-193);
    box(color,116,-100,7,5)
  }
  function skyline(){
    for(let i=0;i<125;i++){
      const x=rand()*1700,y=rand()*54+12;
      box('#b79180',x,-y,rand()*58+6,y);
    }
    for(let i=0;i<50;i++){
      const x=rand()*1640,y=rand()**3*130+25,b=rand()*34+10;
      box('#987e76',x,-y,b,y);box('#d29c7b',x,-y,b*.22,y);
      box('#987e76',x+6,-y-6,b*.43,7);box('#987e76',x+9,-y-15,1,15);
      for(let j=5;j<y-8;j+=6)box('#b68e78',x+4,-y+j,b-6,1)
    }
    // Concave crown on the distant tower.
    const tower='#897676';
    box(tower,250,-156,48,156);
    poly(tower,250,-154,250,-205,255,-205,259,-179,266,-166,275,-154);
    poly(tower,274,-154,288,-172,294,-205,298,-205,298,-154);
    box(tower,250,-205,48,5);box('#d8a483',250,-205,4,205);
    poly(tower,350,0,371,-164,389,0);oval('#f0b076',371,-117,6);
    for(let i=0;i<16;i++)at(rand()*1700,0,.25+rand()*.4,()=>palm('#977664','#a68172'))
  }
  function hills(width,color,high,lit){
    let y=0;
    for(let x=-10;x<width+50;){
      const z=high*(.5+.22*Math.sin(x/171)+.15*Math.sin(x/55)+rand()*.07);
      const dx=rand()*32+6;
      poly(color,x-1,0,x-1,-y,x+dx,-z,x+dx,0);
      if(z>y)poly(lit,x-1,-y,x+dx,-z,x+dx*.3,-z*.9);
      y=z;x+=dx
    }
  }
  function power(){
    for(const x of [-1,1]){
      line('#83645a',3,x*20,0,x*5,-121,0,-164);
      for(let y=0;y<120;y+=20)line('#83645a',1,x*(20-y*.12),-y,-x*(18-y*.12),-y-20);
    }
    for(let i=0;i<3;i++){
      const y=-148+i*24,b=20+i*6;
      poly('#83645a',-b,y,0,y-7,b,y);
      cable('#83645a',1,b,y,b+430,y,79);
      cable('#83645a',1,-b,y,-b+430,y,71)
    }
  }
  function mill(){
    const wall='#d7ad84',shade='#916960';
    box(wall,0,-71,330,71);box(shade,180,-71,150,71);
    for(let i=0;i<6;i++){
      poly(i<3?wall:shade,i*60,-70,i*60+56,-94,i*60+56,-70);
      box('#6c5854',i*60+4,-65,50,12);
      for(let j=0;j<5;j++)box(shade,i*60+4+10*j,-65,1,12)
    }
    for(let x=0;x<200;x+=49){
      box(wall,x,-138,46,138);oval(wall,x+23,-138,23,6);
      box(shade,x+25,-138,21,138);box('#ba886e',x+15,-138,10,138);
      box('#ffe4b4',x+5,-138,3,138);
      box('#745955',x,-145,48,5)
    }
    line(shade,5,-42,-147,180,-147,216,-50,287,-50);
    for(let i=0;i<3;i++){
      box(shade,230+i*24,-176,12,116);
      box(wall,230+i*24,-176,4,116);
      for(let j=0;j<3;j++)box('#edaf89',230+i*24,-170+j*17,12,8)
    }
  }
  function frame(){
    for(let x=0;x<324;x+=48){
      const height=x<73?170:x<190?222:108;
      box('#574b4a',x,-height,9,height);
      box('#eab583',x,-height,3,height);
      for(let y=0;y<height;y+=53){
        box('#794f41',x,-y,48,9);box('#f2bb81',x,-y,48,3);
        line('#4d4542',1,x,-y-3,x,-y-23,x+4,-y-23,x+4,-y);
        if(rand()<.35)box('#a97157',x+9,-y-42,39,42)
      }
    }
    line('#6b5044',3,11,0,58,-100,94,-54,136,-156)
  }
  function plant(){
    for(let j=0;j<3;j++)at(250+j*85,0,1,()=>{
      const y=-218-20*(j%2);
      box(dark,0,y,78,-y-71);box('#af7965',0,y,58,-y-71);
      box('#e7bd8c',0,y,35,-y-71);box('#fff0cb',6,y,9,-y-71);
      poly(steel,0,-71,78,-71,50,-35,23,-35);
      poly('#b79378',0,-71,45,-71,36,-35,23,-35);
      const cylinder=c.createLinearGradient(0,y,78,y);
      for(const [p,v] of [ [0,'#54223291'],[.23,'#a0502144'],[.63,'#ffdf9940'],
        [.79,'#fffdd7bd'],[1,'#9e452251'] ])cylinder.addColorStop(p,v);
      box(cylinder,0,y,78,-y-71);
      c.save();c.globalAlpha=.22;box(metal,0,y,78,-y-71);c.restore();
      box(gradient(y+7,y+32,'#341520ab','#52201900'),0,y+7,78,25);
      box(ink,-2,y,82,9);box(red,0,y+29,78,15);box(shadow,51,y+29,27,15);
      line(ink,6,6,0,6,-71,72,-71,72,0);
      for(let k=0;k<79;k+=12)box(ink,k,y-13,1.5,13);
      box(ink,0,y-13,78,1.5)
    });
    line(dark,9,241,0,241,-250,472,-250,472,-212);
    line(white,2,237,0,237,-254,472,-254);
    for(let i=0;i<32;i++)box(dark,227,-i*8,11,2);
    box(dark,227,-252,2,252);
    box('#925746',-70,-118,236,118);box('#cf8963',-70,-118,126,118);
    for(let i=-69;i<165;i+=6)box('#32263122',i,-117,2,117);
    box(dark,-77,-125,250,9);box(ink,-36,-86,76,86);
    for(let i=0;i<5;i++)box('#abb7a0',74+i*16,-96,14,19);
    box(ink,102,-36,600,7);
    for(let i=0;i<26;i++)line(dark,3,102+i*23,0,102+i*23,-30,125+i*23,0)
  }
  function belt(t){
    at(0,-42,1,()=>{
      box(ink,0,0,574,13);
      for(let x=0;x<554;x+=24)line(ink,2,x,0,x+12,21,x+24,0);
      box(ink,0,20,574,3);box(sun,0,2,574,3);
      for(let j=0;j<56;j++){
        const x=((t-22)*130-j*10);
        if(x>=0&&x<=574)rock(x,-2,6+Math.sin(j)*2,stone)
      }
    },-.22);
    for(let i=0;i<3;i++){
      const x=105+i*181;box(dark,x,-23-x*.224,9,23+x*.224);
      line(dark,4,x,0,x+72,-33-x*.224)
    }
    poly('#7e3927',-84,-42,57,-42,17,0,-46,0);
    poly(red,-84,-42,7,-42,-14,0,-46,0);box(ink,-87,-47,149,7);
    for(let i=0;i<6;i++)poly(sun,-84+i*23,-47,-76+i*23,-47,-70+i*23,-40,-78+i*23,-40);
    seed=746;
    const out=ease(26.3,31,t);
    if(out)instance('sorted',[-183,-107,183,6],()=>mound(0,0,1),560,0,out*1.31);
    if(out&&t<31)for(let i=0;i<35;i++){
      const y=((t*2+i/35)%1)**1.7;
      rock(560+(rand()-.5)*19,-169+y*(169-out*100),rand()*6+2,stone)
    }
  }
  function excavator(t){
    const yellow='#ffaa1b',ochre='#b6621c';
    // Tracked base, counterweight, cab and hydraulic boom.
    contact(-29,0,144,14);box(ink,-78,-39,149,39);oval(ink,-78,-19,19);oval(ink,71,-19,19);
    for(let x=-77;x<79;x+=19){oval(steel,x,-19,8);oval(ink,x,-19,5)}
    box(dark,-49,-56,99,19);box(ink,-86,-70,161,18);
    poly(yellow,-95,-70,-95,-101,-79,-110,24,-110,75,-78,75,-70);
    box(ochre,-95,-85,106,15);
    for(let i=-78;i<-37;i+=6)box(ink,i,-103,3,26);
    box(ink,-61,-144,7,34);
    poly(ink,-14,-70,-14,-152,33,-152,51,-86,51,-70);
    poly('#76a1a0',-7,-109,-7,-146,27,-146,39,-109);
    poly('#e6d7b1',-6,-146,27,-146,-6,-126);box(yellow,-14,-155,49,4);
    const rise=ease(0,3,t)-ease(5,9,t), dump=ease(2.9,3.9,t)-ease(5,7,t);
    const a=160+rise*20,b=-239-rise*43,x=272+rise*16,y=-135-rise*30;
    poly(ochre,21,-77,a-13,b+8,a+6,b-7,x+5,b+32,a+9,b+18,57,-72);
    line(yellow,17,43,-81,a,b,x,b+25);
    line(ink,9,9,-90,100,b+77);line(white,4,100,b+77,a,b+6);
    line(ink,7,a,b-13,x+19,b+14);
    line(yellow,18,x+14,b+12,x,y);
    line(white,4,x+33,b+16,x+18,y-16);
    for(const [u,v] of [ [43,-82],[a,b],[x,b+23],[x,y] ])oval(dark,u,v,6);
    at(x,y,1,()=>{
      poly(ink,-55,26,-4,-8,11,-5,9,15,-6,33,-42,33);
      poly('#6d5143',-41,25,-4,2,4,7,-9,25);
      if(t<3.6)for(let i=0;i<18;i++)rock(-40+rand()*31,rand()*12+6,rand()*6+3,stone)
    },-dump*1.5);
    if(t>3.3&&t<4.8)for(let i=0;i<42;i++){
      const f=(t-3.3-i*.019)/.68;
      if(f>0&&f<1)rock(x-28+f*28+rand()*23,y+15+f*f*53,4+rand()*4,stone)
    }
  }
  function truck(t,distance){
    contact(-33,3,188,15,.9);contact(-21,1,133,6);
    poly('#2b1c2455',-118,-7,113,-7,73,7,-192,7);
    box(ink,-124,-39,240,18);box('#b6b0a2',4,-38,39,22);
    box(dark,15,-39,3,23);box(dark,36,-39,3,23);
    box('#203037',-124,-46,181,8);
    const tilt=ease(19,22.7,t)-ease(24,27.5,t);
    line('#9c8980',6,-57,-40,-100+148*Math.cos(tilt*.69),-46-148*Math.sin(tilt*.69));
    at(-115,-46,1,()=>{
      seed=250;
      const fraction=.76+.24*ease(3.5,4.8,t)-ease(20,24,t);
      if(fraction>0)instance('load',[-183,-107,183,6],()=>mound(0,0,1),75*fraction,-34,fraction*.55);
      poly(shadow,-9,-49,166,-49,144,1,0,1);
      poly(red,-8,-48,162,-48,146,-8,0,-8);
      for(let x=0;x<152;x+=20){
        line(shadow,4,x+8,-10,x+3,-47);line('#ff9260',2,x+6,-10,x+1,-47)
      }
      c.save();c.globalAlpha=.15;box(metal,0,-47,146,36);c.restore();
      box(gradient(-47,-10,'#66152c82','#fff1a500','#48183252'),0,-47,146,37);
      box('#ffab6b',-11,-52,183,5);box(red,153,-54,28,5);
      box('#ecede2',1,-6,133,2)
    },-.69*tilt);
    // Cab, fender, headlamp, mirror and double rear axles.
    poly(red,50,-40,50,-112,100,-112,118,-71,119,-32,107,-29,56,-30);
    poly('#ff8752',50,-111,54,-118,98,-118,102,-111);
    poly(ink,58,-104,97,-104,111,-70,58,-70);
    poly('#73a8ab',63,-101,94,-101,104,-75,63,-75);
    poly('#ffe0b2',68,-101,94,-101,99,-87);
    box(shadow,54,-69,2,31);box(ink,62,-64,11,3);
    box(dark,107,-82,7,14);box(white,114,-47,7,7);box(ink,111,-36,13,9);
    box('#edbb7a',51,-42,58,3);box(dark,-124,-28,5,22);
    for(const x of [-91,-47,85]){
      contact(x,1,30,4,.98);oval(ink,x,-20,21);oval('#33444a',x,-20,16);oval('#c1b6a9',x,-20,11);oval(dark,x,-20,6);
      at(x,-20,1,()=>{
        for(let j=0;j<6;j++)oval(ink,8*Math.cos(j*pi/3),8*Math.sin(j*pi/3),1.4)
      },distance/20)
    }
  }
  // The yard and the packing house sit on the same road as the concrete plant.
  function beacon(x,y,on=true){
    if(!on){oval('#854e3b',x,y,3);return}
    oval('#ffe08f22',x,y,16);oval('#ffe08f55',x,y,8);oval('#ffefab',x,y,3)
  }
  function worker(x,y,size,t){
    contact(x,y,18*size,3*size);at(x,y,size,()=>{
      const reach=Math.sin(t*1.35)*.25+.38;
      line(ink,5,-6,0,-3,-20,2,-20,6,0);
      box('#285259',-6,-37,13,21);box('#ff8a2f',-7,-36,13,16);
      box(white,-7,-27,13,2);box(white,-7,-23,13,1);
      oval('#874830',0,-41,5);oval(sun,0,-45,6,4);
      box('#fff59f',-6,-45,15,2);
      line(dark,4,4,-34,10,-26,14,-30-reach*10)
    })
  }
  function streetlight(x,y,t){
    line(ink,3,x,y,x,y-138,x+15,y-155,x+45,y-155);
    box(ink,x+27,y-158,30,6);box('#ffebae',x+29,y-152,27,2);
    if(t>33){
      c.save();c.globalAlpha=ease(33,47,t);
      poly(gradient(y-150,y,'#fff2ad55','#fff2ad00'),x+30,y-150,x+54,y-150,x+108,y,x-34,y);
      beacon(x+42,y-151);c.restore()
    }
  }
  function shed(x,y,width,height,t){
    at(x,y,1,()=>{
      box('#714d43',0,-height,width,height);
      box('#bc7252',0,-height,width*.3,height);
      for(let k=0;k<width;k+=7)box('#42282130',k,-height,2,height);
      poly('#e9a566',-7,-height,width*.15,-height-33,width*.3,-height);
      poly(dark,width*.3,-height,width*.15,-height-33,width*.83,-height-33,width+7,-height);
      c.save();c.globalAlpha=.19;box(metal,0,-height,width,height);c.restore();
      box(gradient(-height,0,'#271a32ad','#581b2100','#27102270'),0,-height,width,height);
      box(ink,-6,-height,width+14,5);
      for(let k=16;k<width-20;k+=26){
        box('#273d42',k,-height+16,21,18);
        box(t>37?'#ffdd94':'#a2b2a8',k+2,-height+17,17,14);
        box(dark,k+10,-height+17,2,14)
      }
      for(let k=28;k<width-78;k+=110){
        box('#2b3436',k,-height*.62,78,height*.62);
        for(let j=0;j<4;j++)box(steel,k,-height*.62+4*j,78,2);
        box(sun,k-7,-31,4,31);box(sun,k+81,-31,4,31)
      }
    })
  }
  function lab(time){
    shed(-230,-23,247,134,time);
    box(white,-208,-100,137,28);
    box('#3b6765',-204,-96,129,20);
    for(let i=0;i<3;i++)box(white,-170+i*34,-100,3,28);
    worker(-53,-20,.94,time);
    // A small testing station and the weighbridge arm.
    box(ink,26,-239,8,220);box(steel,24,-236,3,216);
    line(ink,8,29,-230,60,-265,192,-265,212,-236);
    box(sun,91,-269,58,18);
    box(ink,110,-255,25,12);
    box(dark,208,-241,8,220);
    for(let i=0;i<4;i++)box(sun,206,-35-i*15,12,7);
    const pass=ease(8.85,9.8,time);
    box('#443932',233,-95,14,77);
    at(240,-90,1,()=>{
      box(white,-110,-4,115,8);
      for(let k=0;k<5;k++)box(red,-110+k*22,-4,11,8)
    },pass*1.36);
    oval(ink,240,-105,9);oval(pass>.2?'#70f7ba':'#ffb841',240,-105,6);
    if(time>6.4&&time<9.4){
      const x=44+ease(6.4,9.4,time)*155;
      poly('#fff4a54a',115,-243,135,-243,x+12,-20,x-12,-20);
      line('#ffe9a2',1,125,-243,x,-20)
    }
  }
  function paper(x,y){
    for(let i=0;i<3;i++){
      const u=x+53*i;
      box('#a25f37',u,y-61,51,61);
      for(let k=0;k<14;k++)box(k%3?'#d4995d':'#f2c988',u+rand()*4,y-k*4-7,45+rand()*6,3);
      for(let j=0;j<2;j++)box('#503c32',u+10+j*29,y-61,3,61);
      box('#ffedcc',u+19,y-35,14,10)
    }
  }
  function trolley(x,y,travel){
    contact(x,y,124,9);box(ink,x-99,y-33,198,14);box('#c95129',x-99,y-38,198,7);
    for(let j=0;j<4;j++){
      const u=x+[-74,-47,47,74][j];
      oval(ink,u,y-13,14);oval(steel,u,y-13,9);oval(ink,u,y-13,4);
      oval(white,u+6*Math.cos(travel/14),y-13+6*Math.sin(travel/14),1.6)
    }
  }
  function yard(time){
    seed=685;
    shed(-385,-19,325,163,time);shed(117,-24,368,131,time);
    for(let j=0;j<3;j++)at(267+80*j,-29,1,()=>{
      box('#4d3f37',0,-169,35,169);box('#ce9760',3,-169,14,169);
      for(let k=0;k<12;k++)box('#413633',0,-162+k*13,35,3)
    });
    // Gantry, driving carriage, reeved cables and the two competing loads.
    for(const x of [-258,257]){
      poly('#743b2f',x-35,-11,x-10,-229,x+11,-229,x+36,-11);
      poly('#e45e2e',x-35,-11,x-10,-229,x+3,-229,x-12,-11);
      box(ink,x-41,-18,82,18);box(sun,x-41,-19,82,6);
      line(ink,2,x+1,-205,x+16,-56);
      for(let j=0;j<11;j++)box(ink,x-4+j,-196+j*13,14,2)
    }
    box('#873928',-307,-249,616,35);box('#f5692f',-307,-247,616,24);
    for(let j=0;j<26;j++)box('#a84225',-304+24*j,-246,3,22);
    box(ink,-307,-269,616,2);
    for(let j=0;j<=28;j++)box(ink,-307+j*22,-269,2,20);
    for(const x of [-300,300])beacon(x,-272,Math.sin(time*4)>-.3);
    const swap=ease(31.6,34.4,time),left=-117-1380*ease(32.6,38,time);
    const hook=-117+swap*234;
    const lift=ease(35,37,time)-ease(37,38,time);
    const right=117+815*ease(38,43.3,time);
    const height=-144-42*ease(29.5,31.6,time)+85*ease(34.4,35,time)-lift*40-91*ease(38,39.7,time);
    box(ink,hook-42,-250,84,45);box('#eeb54b',hook-37,-243,74,33);
    box(dark,hook-29,-239,34,22);box('#8db1a6',hook-26,-237,28,16);
    for(let k=-1;k<2;k+=2){
      line(ink,2,hook+k*32,-207,hook+k*49,height,hook+k*21,-207);
      oval(steel,hook+k*32,-251,8)
    }
    box(dark,hook-89,height-10,178,10);
    for(let j=0;j<12;j++)box(sun,hook-86+j*15,height-9,9,7);
    worker(357,0,.91,time);
    // Wheels remain on a single rail. The mineral cart returns to the first site.
    box(ink,-1650,-1,2910,4);box('#ffd1a0',-1650,-3,2910,2);
    trolley(left,-3,left);
    instance('mineral',[-183,-107,183,6],()=>mound(0,0,1,['#fec76e','#bd7831','#79503a']),left,-65,.52);
    poly('#cc7234',left-95,-77,left+95,-77,left+84,-42,left-84,-42);
    for(let j=0;j<8;j++)box('#81412b',left-84+j*23,-76,4,34);
    box(sun,left-97,-81,194,6);
    trolley(right,-3,right);paper(right-78,-41-lift*40)
  }
  function scales(time){
    shed(-208,-22,462,177,time);streetlight(311,0,time);
    box(dark,-165,-70,9,67);box(dark,168,-70,9,67);
    box(ink,-193,-102,70,40);box(white,-187,-96,58,28);
    for(let k=0;k<12;k++)box(ink,-181+4*k,-92,1+k%3,20);
    worker(214,-11,1.18,time);
    box('#744736',-162,0,341,16);box(sun,-162,0,341,6);
    for(let i=0;i<16;i++)box(dark,-158+i*21,0,11,6);
    for(const x of [-161,172])beacon(x,-67,time>42.5)
  }
  function grove(time){
    seed=35;
    for(let i=-5;i<7;i++){
      const x=i*123+rand()*35,k=1.12+rand()*.72;
      at(x,-35,k,()=>palm('#426356','#a18a44'),.035*Math.sin(i+time*.75))
    }
    shed(107,-39,274,125,time);
    for(const [x,s] of [ [-320,1.95],[-170,2.08],[437,2.2] ]){
      at(x,-14,s,()=>{
        palm('#183f38','#56724a');
        for(let i=0;i<5;i++){
          const k=-26+i*11;
          line('#986e31',1.8,0,-106,k,-83);
          for(let j=0;j<26;j++)oval(j%4?'#ad4927':'#ffae38',k+rand()*10,-82+rand()*14,1.9,3.3)
        }
      },.024*Math.sin(time+x))
    }
    for(let j=0;j<4;j++){
      const x=-480+j*188;
      for(let k=0;k<60;k++)oval(k%3?'#314d36':'#6b793a',x+rand()*181,-15-rand()*30,15,9)
    }
    // A date packing line with sorting rollers, a gravity hopper and a seed bin.
    for(let j=0;j<3;j++)box(ink,-120+j*125,-101,8,101);
    box(dark,-131,-108,284,16);
    for(let i=0;i<19;i++){
      const x=-118+i*14.6;
      oval('#a8a998',x,-99,5);oval(ink,x+Math.sin(time*8)*2,-99+Math.cos(time*8)*2,2)
    }
    poly(shadow,-170,-186,-53,-186,-93,-109,-125,-109);
    poly(red,-170,-186,-98,-186,-106,-109,-125,-109);
    box(sun,-176,-190,128,7);
    for(let i=0;i<90;i++)oval(i%4?'#843622':'#ef9145',-157+rand()*91,-190-rand()*18,7,5);
    for(let i=0;i<18;i++){
      const x=-102+(i*14+time*60)%252;
      oval('#86362a',x,-116+Math.sin(x)*2,7,5);oval('#ffc96e',x-1,-119,3,1)
    }
    box('#59635a',38,-190,120,85);box('#fca445',33,-193,133,10);
    box('#273e36',47,-176,102,48);
    for(let i=0;i<3;i++)at(65+31*i,-152,1,()=>{
      oval('#cb9662',0,0,14);box(ink,-11,-2,22,4);oval(white,0,0,3)
    },time*(i%2?-3:3));
    for(let j=0;j<14;j++){
      const f=(time*1.25+j/14)%1;
      oval('#502e24',155+f*29,-105+f*f*63,4,2)
    }
    for(let j=0;j<90;j++)oval(j%3?'#5e352a':'#b36942',145+rand()*85,-38-rand()*18,4,3);
    box('#a96236',139,-41,100,41);
    for(let j=0;j<4;j++)box('#e99a56',138,-39+j*10,103,6);
    worker(-59,-4,1.2,time)
  }
  // A generated environment, in scene-linear RGB. Longitude wraps around the yard.
  // Bake the upper hemisphere only; the ground supplies the reflected warm light.
  const clamp01=v=>Math.min(1,Math.max(0,v));
  const mix=(a,b,k)=>a+(b-a)*k;
  const lattice=new Float32Array(16384);
  function noise(x,y){
    const a=Math.floor(x),b=Math.floor(y),u=ease(0,1,x-a),v=ease(0,1,y-b);
    const i=(b&127)*128,j=((b+1)&127)*128,k=a&127,l=(a+1)&127;
    return mix(mix(lattice[i+k],lattice[i+l],u),mix(lattice[j+k],lattice[j+l],u),v)
  }
  function tonemap(v){
    // Compress the high-radiance solar lobe before sRGB display.
    return 255*Math.pow(clamp01(v/(1+v)),1/2.2)
  }
  function environment(dusk){
    const nx=768,ny=160,hdr=new Float32Array(nx*ny*3);
    const zenith=dusk?[.47,.48,.96]:[.35,.97,1.52];
    const rim=dusk?[6,.64,.16]:[6,2,.72];
    for(let j=0;j<ny;j++){
      const y=j/(ny-1),haze=ease(.24,1,y),v=1.14*(1-y);
      for(let i=0;i<nx;i++){
        const u=i/nx*2*pi,du=u-3.67,dv=v-.52;
        const skyIndex=(j*nx+i)*3;
        const radius=du*du+dv*dv;
        const halo=1.4*Math.exp(-radius*7)+.014/(.003+radius);
        const stratum=(Math.sin(u*3)+1)*.08;
        const a=i/nx*16,b=13*y+stratum*5;
        const n=noise(a,b)+.48*noise(a*2,b*3)+.19*noise(a*4,b*9)+.1*noise(a*8,b*24);
        const cloud=ease(.83,1.45,n)*ease(.24,.5,y)*(1-ease(.66,.87,y));
        hdr[skyIndex]=mix(zenith[0],rim[0],haze)+halo+cloud*2.3;
        hdr[skyIndex+1]=mix(zenith[1],rim[1],haze)+halo*.6+cloud*1.02;
        hdr[skyIndex+2]=mix(zenith[2],rim[2],haze)+halo*.18+cloud*.44
      }
    }
    return {nx,ny,hdr}
  }
  function drawSky(map){
    const {nx,ny,hdr}=map,sw=526,sh=264,bits=c.createImageData(sw,sh);
    for(let j=0;j<sh;j++)for(let i=0;i<sw;i++){
      const x=nx*(.5+(i/sw-.5)*.29),y=j/sh*(ny-1),a=x|0,b=y|0;
      const k=(b*nx+a)*3,p=(j*sw+i)*4;
      for(let ch=0;ch<3;ch++){
        const h=k+ch,q=h+nx*3;
        bits.data[p+ch]=tonemap(mix(mix(hdr[h],hdr[h+3],x-a),
          mix(hdr[q],hdr[q+3],x-a),y-b))+(rand()-.5)*2
      }
      bits.data[p+3]=255
    }
    c.putImageData(bits,0,0)
  }
  function sunlight(x,y,r,time){
    c.save();
    const mist=c.createRadialGradient(x,y,r*.66,x,y,r*2.72);
    mist.addColorStop(0,'#fff3adbf');mist.addColorStop(.43,'#ffcc7333');mist.addColorStop(1,'#ffd88100');
    oval(mist,x,y,r*2.72);
    oval(gradient(y-r,y+r,'#fffde7','#fff6c6','#ffcb71'),x,y,r);
    c.beginPath();c.arc(x,y,r,0,2*pi);c.clip();
    for(let i=0;i<9;i++){
      const u=x-r*1.8+((time*.017+i*.64)%2.4)*r,v=y+r*(.13+i*.085);
      poly('#ffb35833',u,v,u+r*2,v-r*.012,u+r*.96,v+r*.043)
    }
    c.restore()
  }
  // Tangent-space normals from a periodic height field. Diffuse and rough specular
  // response are baked into small repeatable tiles rather than shaded every frame.
  function material(albedo,roughness,relief,stretch=1){
    const side=128,bits=c.createImageData(side,side);
    const bump=(x,y)=>noise((x&127)*.125,(y&127)*.125*stretch)*.55+noise((x&127)*.5,(y&127)*.5)*.45;
    for(let y=0;y<side;y++)for(let x=0;x<side;x++){
      const z=bump(x,y),k=4*(side*y+x);
      const dx=(z-bump(x+1,y))*relief,dy=(z-bump(x,y+1))*relief;
      const inv=1/Math.hypot(dx,dy,1);
      const light=clamp01((.6*dx-.66*dy+.45)*inv);
      const half=clamp01((.352*dx-.387*dy+.852)*inv);
      const spec=(1-roughness)*Math.pow(half,2+28*(1-roughness));
      // Estimate how much of the local hemisphere is blocked by higher neighbours.
        let blocked=0;
        for(const r of [1,4]){
          for(const sign of [-r,r]){
            blocked+=Math.max(0,bump(x+sign,y)-z)+Math.max(0,bump(x,y+sign)-z)
          }
        }
        const ao=clamp01(1-relief*blocked/8);
      for(let ch=0;ch<3;ch++){
        bits.data[k+ch]=albedo[ch]*(.73+.54*light)*ao+spec*(ch===2?89:144)
      }
      bits.data[k+3]=255
    }
    c.putImageData(bits,0,0)
  }
  function contact(x,y,width,depth,density=.73){
    c.save();c.translate(x,y);c.scale(width,depth);c.globalAlpha*=density;
    const shade=c.createRadialGradient(0,0,0,0,0,1);
    shade.addColorStop(0,'#130f1a');shade.addColorStop(.45,'#251421a5');shade.addColorStop(1,'#39202500');
    box(shade,-1,-1,2,2);c.restore()
  }
  // All stamps are bounded in the local coordinates of the actual art.
  // Keep the pivot at the ground line when drawing a scaled or mirrored instance.
  const stamps=new Map();
  function instance(id,bounds,paint,x,y,s=1,flip=false){
    let sprite=stamps.get(id);
    const [l,t,r,b]=bounds;
    if(!sprite){
      const previous=seed;
      seed=id.split('').reduce((n,ch)=>n*31+ch.charCodeAt(0)>>>0,617);
      const px=Math.min(2,Math.max(1,unit*ratio*1.25));
      sprite=surface((r-l)*px,(b-t)*px,()=>{
        c.scale(px,px);c.translate(-l,-t);paint()
      });
      stamps.set(id,sprite);seed=previous
    }
    at(x,y,s,()=>c.drawImage(sprite,l,t,r-l,b-t),0,flip)
  }
  // One fine path stitches the matter in the scene to its next possible use.
  function thread(x0,y0,x1,y1,bow,phase,opacity){
    if(opacity<=0)return;
    c.save();c.globalAlpha*=opacity;c.lineCap='round';
    const cpX=(x0+x1)*.5,cpY=(y0+y1)*.5-2*bow;
    const point=k=>[mix(x0,x1,k),mix(y0,y1,k)-4*bow*k*(1-k)];
    c.beginPath();c.moveTo(x0,y0);c.quadraticCurveTo(cpX,cpY,x1,y1);
    for(const [color,width] of [ ['#ff8d1b36',12],['#e97a2477',5],['#fff3aa',2] ]){
      c.strokeStyle=color;c.lineWidth=width;c.stroke()
    }
    for(let i=0;i<4;i++){
      const [x,y]=point((phase+i*.25)%1);
      oval('#ffd24c55',x,y,10);oval('#fffad3',x,y,4)
    }
    c.restore()
  }
  function dust(x,y,t,intensity){
    if(intensity<=0)return;
    c.save();seed=666;
    for(let i=0;i<52;i++){
      const life=(t*.39+i/52)%1;
      c.globalAlpha=intensity*Math.sin(life*pi)*(.14+rand()*.42);
      oval(i%3?'#ffdba0':'#fff8ce',x+rand()*104-life*108,y-life*(34+rand()*100),1+rand()*2)
    }
    c.restore()
  }

  function verge(){
    for(let i=0;i<240;i++){
      const x=rand()*1700,y=rand()*46;
      line('#79432e55',.8,x,-y,x+rand()*56,-y);
      if(i%7===0)for(let j=0;j<15;j++)oval('#605037',x+rand()*21,-y-rand()*6,rand()*6,4)
    }
  }
  function surface(width,height,fn){
    const layer=document.createElement('canvas');
    layer.width=Math.ceil(width);layer.height=Math.ceil(height);
    const parent=c;c=layer.getContext('2d');fn();c=parent;
    return layer
  }
  // Cache each depth plane independently. Only the equipment is redrawn.
  let sky,evening,grain,planes,metal,concrete;
  function resize(){
    w=canvas.clientWidth;h=canvas.clientHeight;
    ratio=Math.max(.5,Math.min(devicePixelRatio||1,2,2600/w));
    canvas.width=w*ratio;canvas.height=h*ratio;
    road=h*(w<620&&h<=580 ? .732 : w<=760&&h<=650 ? .757 : .795);
    unit=Math.min(h/845,w/590);
    stamps.clear();
    seed=42;
    if(!sky){
      for(let k=0;k<lattice.length;k++)lattice[k]=rand();
      sky=surface(526,264,()=>drawSky(environment(false)));
      evening=surface(526,264,()=>drawSky(environment(true)))
    }
    seed=75;
    const texture=(...args)=>screen.createPattern(surface(128,128,()=>material(...args)),'repeat');
    const asphalt=texture([77,68,64],.94,1.85);
    metal=texture([163,147,134],.32,1.1,4);
    concrete=texture([195,164,139],.88,1.6);
    grain=surface(170,170,()=>{
      const bits=c.createImageData(170,170);
      for(let i=0;i<bits.data.length;i+=4){
        const v=rand()>.5?255:0;
        bits.data[i]=v;bits.data[i+1]=v;bits.data[i+2]=v;bits.data[i+3]=rand()*6
      }
      c.putImageData(bits,0,0)
    });
    const plane=(height,draw,width=1700)=>{
      const pixel=Math.max(1,Math.min(unit*ratio,1.5));
      const tile=surface(width*pixel,(height+1)*pixel,()=>{
        c.scale(pixel,pixel);c.translate(0,height);draw()
      });
      return (origin,bottom=0)=>{
        for(let x=origin%width-width;x<w/c.getTransform().a*ratio+1;x+=width)
          c.drawImage(tile,x,bottom-height,width+.5,height+1)
      }
    };
    planes=[
      plane(210,()=>hills(1700,'#da9b77',202,'#faba80')),
      plane(225,skyline),
      plane(160,()=>hills(1700,'#ae7460',128,'#c88661')),
      plane(222,()=>{
        at(720,0,1,mill);at(1200,0,.7,mill);
        at(288,0,.81,()=>crane('#996155','#e59863'));
        for(let i=-1;i<4;i++)at(72+i*430,0,.83,power);
        for(let i=0;i<15;i++)at(rand()*1700,0,.48+rand()*.52,()=>palm('#745451','#966347'))
      }),
      plane(91,()=>{
        box('#d4925e',0,-63,1700,64);verge();
        for(let i=0;i<17;i++){
          box('#86513d',i*100,-36,3,32);
          box('#805642',i*100,-29,100,2);box('#805642',i*100,-16,100,1)
        }
      }),
      plane(88,()=>{
        box(asphalt,0,-58,1700,60);box(gradient(-58,2,'#23172cbb','#57353522','#eaa65b2a'),0,-58,1700,60);box('#c18153',0,-69,1700,11);
        box('#ffd69b',0,-65,1700,3);
        for(let i=0;i<17;i++)box('#ffdfaa',i*100,-11,58,3);
        for(let i=0;i<230;i++)box('#2826295e',rand()*1700,-rand()*53,rand()*32,1)
      }),
      plane(75,()=>{
        for(let i=0;i<82;i++){
          const x=rand()*1700,s=rand()**3;
          oval(ink,x,-8,rand()*31,rand()*13);
          for(let j=0;j<6;j++)poly(ink,x-2,-6,x+rand()*54-20,-6-s*rand()*56,x+5,-6)
        }
      })
    ]
  }
  // Keep annotations attached to the physical object in CSS pixels.
  const occupied=[];
  function annotate(t,x,y,begin,finish,label,ceiling,topLimit){
      if(t<=begin||t>=finish||!label)return;
      const opacity=ease(begin,begin+.48,t)-ease(finish-.48,finish,t);
      const size=Math.max(13,Math.min(20,w/90)),height=size*2.25;
      c.save();c.scale(ratio,ratio);c.globalAlpha=opacity;
      c.font='bold '+size+'px Arial';
      const width=c.measureText(label).width+size*2;
      const mid=Math.min(w-width/2-10,Math.max(width/2+10,x));
      // Anchor above the tallest moving part. Keep the whole chip clear of the
      // headline and earlier labels even when a narrow screen pushes it sideways.
      let top=Math.max(topLimit,Math.min(y-height-22,ceiling-height-8))+4*(1-opacity);
      const left=mid-width/2,right=mid+width/2;
      for(const r of occupied){
        if(left<r.right+8&&right>r.left-8&&top<r.bottom+6&&top+height>r.top-6)top=r.bottom+6
      }
      if(x<0||x>w||top+height>y-8)return c.restore();
      occupied.push({left,right,top,bottom:top+height});
      line(white,1.5,mid,top+height,x,y);oval(ink,x,y,6);oval(white,x,y,3);
      c.fillStyle=ink;c.beginPath();
      c.roundRect(mid-width/2,top,width,height,height*.5);c.fill();
      c.fillStyle=white;c.textAlign='center';c.textBaseline='middle';
      c.fillText(label,mid,top+height*.51);c.restore()
  }
  // Draw a section through the road at the end of the thread. The section
  // assembles from the same aggregate as the mound, independently of frame rate.
  function section(time,top,x,y){
    if(time>=5.8)return;
    const alpha=1-ease(4.35,5.8,time);
    const r=Math.min(w*.146,h*.115,(road-top)*.31);
    const cx=w*.767,cy=top+r+6;
    c.save();c.scale(ratio,ratio);c.globalAlpha=alpha;
    thread(x,y,cx,cy,r*.32,time*.26,1);
    at(cx,cy,r/100,()=>{
      oval('#10262c40',0,7,103);oval(white,0,0,103);oval(ink,0,0,100);
      c.beginPath();c.arc(0,0,95,0,pi*2);c.clip();
      box(gradient(-100,100,'#5ba5b5','#ffde93','#c16132'),-100,-100,200,200);
      oval('#fff5c6',37,-53,25);
      poly('#a05d3d',-100,-46,-45,-65,-10,-45,17,-50,99,-27,99,80,-100,80);
      box('#783923',-100,20,200,80);
      seed=823;
      for(let j=0;j<110;j++){
        const a=rand()*200-100,b=33+rand()*68;
        oval('#de915a',a,b,1+rand()*3,1.3)
      }
      const settle=ease(.12,2.8,time);
      box('#392f2e',-100,-15,200,42);
      for(let j=0;j<5;j++)for(let i=-7;i<8;i++){
        const dx=15*i+rand()*7;
        const lift=18*(1-ease(-100,dx+130,230*settle));
        rock(dx,22-j*8-lift+3*rand(),7+rand()*5,stone)
      }
      const edge=-8*(1-settle);
      box(ink,-100,-26+edge,200,13);
      box(steel,-100,-39+edge,200,13);
      for(let i=-3;i<3;i++)box('#fff6d6',41*i-(time*14)%41,-34+edge,23,3);
      for(let i=-2;i<=2;i++)box(ink,49*i,-55+edge,3,16);
      box(ink,-100,-54+edge,200,4);
      box(white,-100,-55+edge,200,1.5);
      c.fillStyle=white;c.textAlign='center';c.font='bold 25px Arial';c.fillText(tag.outputMass,0,65)
    });
    c.restore()
  }
  // Change just the buyer's dial when the dispatch fee is added. The printed
  // values snap to solved scenarios so scrubbing cannot invent a third offer.
  function comparison(time,top){
    if(time<11.5||time>=24)return;
    const alpha=ease(11.5,12.3,time)-ease(23.2,24,time);
    const r=Math.min(w*.133,h*.084,(road-top)*.213);
    const y=top+r+3,fee=ease(17.85,19,time);
    c.save();c.scale(ratio,ratio);c.globalAlpha=alpha;
    tag.terms.forEach((name,i)=>{
      const x=w*.5+(i?1:-1)*Math.min(w*.248,3*r);
      const value=i?mix(tag.saving,tag.fee,fee):tag.gain;
      at(x,y,r/60,()=>{
        oval('#10262c33',0,4,60);oval(ink,0,0,60);
        c.lineWidth=4;c.lineCap='round';
        for(const [color,n] of [ ['#406062',100],[i?sun:'#88dfc1',value] ]){
          c.beginPath();c.arc(0,0,54,-pi/2,pi*(n/50-.5));c.strokeStyle=color;c.stroke()
        }
        c.fillStyle=white;c.textAlign='center';c.font='bold 19px Arial';c.fillText(name,0,-7);
        c.direction='ltr';c.font='bold 27px Arial';
        c.fillText((i?'−':'+')+(i?(fee>.5?tag.fee:tag.saving):tag.gain)+'%',0,23)
      })
    });
    c.restore()
  }
  // The three assignments come from the network solver. Move the ends of
  // each line, keeping its source fixed even when the playhead runs backwards.
  function weave(time,top){
    if(time<23.45||time>39.5)return;
    const alpha=ease(23.45,24.5,time)-ease(38.6,39.5,time);
    const k=ease(27.55,28.65,time),rev=ease(35.5,36.65,time);
    const warning=time>=31.67&&time<35.5;
    const gap=Math.min((road-top)*.30,124),mid=(road+top)*.5;
    const size=Math.min(Math.max(13,w*.014),21,gap*.32);
    const width=Math.min(w*.28,size*8),height=size*2.52;
    const span=Math.min(w*.443,500),left=w/2-span+width/2,right=w-left;
    const destination=id=>mid+gap*({P1:-1,P2:0,null:1}[id]);
    const {first,best,revised}=tag.routes;
    c.save();c.scale(ratio,ratio);c.globalAlpha=alpha;
    box(gradient(top,road,'#0a292b00','#072931c7','#06272adc','#0a292b00'),0,top,w,road-top);
    function label(x,y,text,fill,color){
      c.fillStyle=fill;c.beginPath();c.roundRect(x-width/2,y-height/2,width,height,height*.38);c.fill();
      c.fillStyle=color;c.textAlign='center';c.textBaseline='middle';
      c.font='bold '+size+'px Arial';c.fillText(text,x,y+1,width-9)
    }
    tag.loads.forEach((name,i)=>{
      const y=mid+gap*(i-1);
      const to=mix(mix(destination(first[i]),destination(best[i]),k),destination(revised[i]),rev);
      const a=left+width*.45,b=right-width*.45,dx=b-a;
      const color=warning&&i===1?'#ff8055':['#a8f0d0','#ffca67','#fff4da'][i];
      c.save();c.beginPath();c.moveTo(a,y);
      c.bezierCurveTo(a+dx*.48,y,b-dx*.48,to,b,to);
      c.lineWidth=size*.7;c.strokeStyle='#0a2025b3';c.stroke();
      if(i===2&&k-rev>.95)c.setLineDash([6,6]);
      c.lineWidth=size*.22;c.strokeStyle=color;c.stroke();c.restore();
      if(!(warning&&i===1)&&!(i===2&&k-rev>.95)){
        for(let j=0;j<3;j++){
          const p=(time*.24+j/3)%1,q=1-p;
          const x=a+dx*(1.44*p*q*q+1.56*p*p*q+p*p*p),v=mix(y,to,p*p*(3-2*p));
          oval(color+'44',x,v,size*.67);oval(color,x,v,size*.31)
        }
      }
      label(left,y,name,ink,color)
    });
    tag.sites.forEach((name,i)=>{
      const alert=i===1&&warning;
      label(right,mid+gap*(i-1),alert?tag.blocked:name,alert?'#ff996c':i===2?'#c6d7ce':white,ink)
    });
    c.restore()
  }
  function draw(time,copyBottom){
    if(canvas.clientWidth!==w||canvas.clientHeight!==h)resize();
    // The first leg stops for inspection. The next pan follows the winning cart.
    const t=time<15?Math.min(18.99,time*1.32):Math.min(32,19+(time-15)*1.44);
    const distance=1290*ease(3.8,7.7,time)+2010*ease(9.7,15,time);
    const cart=ease(38,43.3,time),aerial=ease(52.5,59,time);
    const camera=distance-80+ease(0,7,time)*88-94*ease(12,16,time)+448*ease(17,23,time)
      +998*ease(22.6,26.9,time)+117*ease(33,36,time)+815*cart
      +845*ease(43,46.7,time)-1280*aerial;
    const scale=1+.09*ease(1,7,time)-.14*ease(11,15,time)+.11*ease(17,23,time)
      -.19*ease(23,26.5,time)+.15*ease(32,36,time)+.06*ease(43,48,time);
    const zoom=scale+(Math.min(.62,w/(unit*1900))-scale)*aerial;
    const u=unit*zoom,center=w/(2*u);
    seed=71;
    c.setTransform(1,0,0,1,0,0);c.drawImage(sky,0,0,canvas.width,canvas.height);
    const sunset=ease(20,54,time);
    if(sunset){c.globalAlpha=sunset;c.drawImage(evening,0,0,canvas.width,canvas.height);c.globalAlpha=1}
    c.setTransform(ratio,0,0,ratio,0,0);
    const sx=w*(.79-.066*sunset),sy=road*(.585+.158*sunset);
    sunlight(sx,sy,Math.min(road*.153,w*.129),time);
    const far=unit*(scale+.03*aerial);
    c.setTransform(far*ratio,0,0,far*ratio,0,road*ratio);
    planes[0](-camera*.045,-108);
    planes[1](w/(2*far)+157-camera*.093,-68);
    if(sunset>.5){
      // Building lights move with the skyline.
      c.save();c.globalAlpha=ease(.5,1,sunset);
      seed=625;
      const offset=w/(2*far)+157-camera*.093;
      for(let x=offset%1700-1700;x<w/far;x+=1700){
        seed=651;
        for(let j=0;j<150;j++)box('#ffe79e',x+rand()*1700,-74-rand()*40,3,2);
        for(let y=0;y<10;y++)for(let k=0;k<4;k++){
          if(rand()>.53)box('#ffe7b6',x+257+k*10,-130-y*9,4,2)
        }
      }
      c.restore()
    }
    planes[2](-camera*.168,-51);
    for(let i=0;i<7;i++){
      const x=w/(2*far)+106+i*24-time*18,y=-278+Math.sin(i)*17+Math.sin(time*.7+i)*5;
      const flap=Math.sin(time*4+i)*3;
      line('#664d42',1.5,x-6,y+flap,x,y+2,x+6,y+flap)
    }
    planes[3](w/(2*far)-981-camera*.38,-57);
    planes[4](-camera*.65,-8);
    c.setTransform(u*ratio,0,0,u*ratio,0,road*ratio);
    const start=center-camera;
    const visible=(x,pad)=>Math.abs(x-camera)<center+pad;
    const inView=(lo,hi)=>lo<=camera+center&&hi>=camera-center;
    if(inView(-1030,515)){
      seed=733;
      at(start-530,-44,1,frame);
      at(start-397,-41,1.34,()=>crane('#574240','#ec8651'));
      instance('rubble',[-183,-107,183,6],()=>mound(0,0,1),start-615,-22,2.23);
      instance('stone',[-183,-107,183,6],()=>mound(0,0,1),start+276,-25,1.29);
      contact(start+276,-25,208,18);
      at(start-309,-14,1,()=>excavator(t));
      worker(start+163,-21,1.17,time)
    }
    if(visible(1180,280))at(start+1180,-8,1,()=>lab(time));
    if(inView(3035,3990)){
      instance('kiln',[-82,-262,710,5],plant,start+3126,-39);
      contact(start+3448,-34,390,32,.88);
      at(start+3126,-26,1,()=>belt(t));
      worker(start+3935,-28,1.12,time);
      // Warm exhaust haze in the distance.
      for(let k=0;k<11;k++){
        const f=(time/5+k/11)%1;
        c.save();c.globalAlpha=(1-f)*.22;
        oval(white,start+3370-f*96,-298-f*62,5+f*28,6+f*12);c.restore()
      }
    }
    seed=320;
    for(const x of [680,1930,2770,4100,5910]){
      if(!inView(x-170,x+180))continue;
      instance('palm'+x%3,[-91,-195,91,5],()=>palm('#2a403c','#706342'),start+x,-38,1.73,x%2);
      instance('palm-small',[-91,-195,91,5],()=>palm('#35473c','#79633e'),start+x+63,-37,.93)
    }
    if(visible(6437,890))at(start+6437,-26,1,()=>grove(time));
    if(visible(5592,380))at(start+5592,-26,1,()=>scales(time));
    if(inView(3010,5920))at(start+4660,-26,1,()=>yard(time));
    for(const x of [480,851,1740,2250,2880,4020,5130,6010,7070]){
      if(visible(x,100))streetlight(start+x,-24,time)
    }
    // The dashed centerline and contact patches share the same road elevation.
    planes[5](-camera,33);
    // A cutaway runs out along the road from the load, then reappears under
    // the sorting belt. Each chip settles below the surface as the light passes.
    const reveal=ease(.45,1.34,time)-ease(3.8,5.2,time)+ease(19,20,time)-ease(22,23.5,time);
    if(reveal>0){
      const startTime=time<10?.45:19;
      const origin=start+(time<10?-78:3360);
      const reach=(time-startTime)*298;
      c.save();c.globalAlpha=reveal;
      const edge=origin+reach;
      const band=c.createLinearGradient(origin,0,edge+1,0);
      band.addColorStop(0,'#faad4344');band.addColorStop(.82,'#ffaf43aa');band.addColorStop(1,'#fff4a5');
      box(band,origin,23,reach,2);
      seed=4169;
      for(let j=0;j<reach/8;j++){
        const dx=j*8,settling=ease(0,84,reach-dx),k=rand();
        const x=origin+dx,y=28+6*k+settling*2;
        rock(x,y,2+rand()*4,['#ffdf93','#bb8041','#82502d']);
        if(settling<1)oval('#fff5ce',x,y-12*k*(1-settling),2.2*(1-settling))
      }
      c.restore()
    }
    for(const [x,width] of [ [-290,146],[1187,228],[3338,412],[4645,507],[5580,292],[6437,315] ]){
      if(visible(x,width))contact(start+x,-21,width,12,.63)
    }
    // The thread begins at the source, reappears when the plan changes, then
    // spans the corridor. Control points stay attached to the world, not the viewport.
    const rise=ease(.2,3.6,time);
    thread(start-55,-100,start+50+1140*rise,-83,90+60*rise,time*.22,
      ease(.2,1.8,time)-ease(5,7.5,time));
    thread(start+4543,-126,start+4777,-86,113,time*.16,
      ease(26,28,time)-ease(33,35,time));
    dust(start-80,-88,time,ease(1.9,2.8,time)-ease(3.3,5.5,time));
    dust(start+3630,-94,time,ease(19,22,time)-ease(23,26,time));
    if((time>4&&time<7.7)||(time>9.8&&time<15)){
      const speed=time<8?Math.sin(pi*(time-3.8)/3.9):Math.sin(pi*(time-9.7)/5.3);
      seed=982;
      for(let j=0;j<36;j++){
        const k=(time*1.7+j/36)%1;
        oval('#f7bf842d',start+distance-104-k*200*speed,-6-rand()*24*k,4+20*k*speed,2+16*k*speed)
      }
    }
    if(t>20&&t<24.5)for(let j=0;j<40;j++){
      const k=(t*2+j/40)%1;
      rock(start+3156+rand()*16-k*33,-97+k*k*28,6,stone)
    }
    const odometer=distance+4600*ease(20.65,29,time);
    if(visible(odometer,200))at(start+odometer,0,1,()=>truck(t,odometer));
    if(aerial){
      c.save();c.globalAlpha=ease(0,.32,aerial);
      // Pull back to the connected industrial corridor as its lights come on.
      for(let j=0;j<5;j++){
        const x=3100+(time*180+j*930)%4880;
        at(start+x,8,.46,()=>truck(16,x));
        poly('#fff2ad55',start+x+54,-11,start+x+138,-4,start+x+150,6,start+x+54,-8)
      }
      for(let x=2700;x<=7900;x+=116)beacon(start+x,-23);
      for(const [a,b,bow] of [ [3220,4660,308],[4660,5592,232],[5592,6437,316],[6437,7610,245] ]){
        thread(start+a,-152,start+b,-152,bow,time*.125,1)
      }
      c.restore()
    }
    box(ink,0,33,center*2+1,h/u);
    planes[6](-camera*1.5,56);
    c.setTransform(1,0,0,1,0,0);
    box(c.createPattern(grain,'repeat'),0,0,canvas.width,canvas.height);
    occupied.length=0;
    const note=(x,y,begin,finish,label,clearance=310)=>annotate(time,(start+x)*u,
      road-y*u,begin,finish,label,road-clearance*u,copyBottom);
    section(time,copyBottom,(start+distance-39)*u,road-105*u);
    note(distance-42,120,5.2,7.65,tag.source);
    note(distance-42,120,7.8,10.65,tag.check);
    comparison(time,copyBottom);
    weave(time,copyBottom);
    note(4777+815*cart,126,39.3,44.6,tag.trial);
    note(6437-112,197,46.4,49.25,tag.seed,349);
    note(6437+184,72,49.45,53.2,tag.moisture,345);
  }
  return draw
}
