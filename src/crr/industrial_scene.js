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
      poly(colors[1],-170,0,-69,-56,-13,-92,41,-81,170,0);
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
    if(out)mound(560,0,out*1.31);
    if(out&&t<31)for(let i=0;i<35;i++){
      const y=((t*2+i/35)%1)**1.7;
      rock(560+(rand()-.5)*19,-169+y*(169-out*100),rand()*6+2,stone)
    }
  }
  function excavator(t){
    const yellow='#ffaa1b',ochre='#b6621c';
    // Tracked base, counterweight, cab and hydraulic boom.
    box(ink,-78,-39,149,39);oval(ink,-78,-19,19);oval(ink,71,-19,19);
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
    oval('#081d23aa',-6,2,163,8);
    box(ink,-124,-39,240,18);box('#b6b0a2',4,-38,39,22);
    box(dark,15,-39,3,23);box(dark,36,-39,3,23);
    box('#203037',-124,-46,181,8);
    const tilt=ease(19,22.7,t)-ease(24,27.5,t);
    line('#9c8980',6,-57,-40,-100+148*Math.cos(tilt*.69),-46-148*Math.sin(tilt*.69));
    at(-115,-46,1,()=>{
      seed=250;
      const fraction=.76+.24*ease(3.5,4.8,t)-ease(20,24,t);
      if(fraction>0)at(75*fraction,-34,fraction,()=>mound(0,0,.55));
      poly(shadow,-9,-49,166,-49,144,1,0,1);
      poly(red,-8,-48,162,-48,146,-8,0,-8);
      for(let x=0;x<152;x+=20){
        line(shadow,4,x+8,-10,x+3,-47);line('#ff9260',2,x+6,-10,x+1,-47)
      }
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
      oval(ink,x,-20,21);oval('#33444a',x,-20,16);oval('#c1b6a9',x,-20,11);oval(dark,x,-20,6);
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
    at(x,y,size,()=>{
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
    box(ink,x-99,y-33,198,14);box('#c95129',x-99,y-38,198,7);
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
    trolley(left,-3,left);at(left,-65,.52,()=>mound(0,0,1,['#fec76e','#bd7831','#79503a']));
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
  function drawSky(dusk=false){
    const bg=dusk?gradient(0,road,'#92a4b5','#f1c6aa','#ff8840'):gradient(0,road,'#93bac3','#f2e7cf','#ffbd79');
    box(bg,0,0,w,h);
    const x=w*.79,y=road*(dusk?.678:.563),r=Math.min(road*.19,w*.134);
    const glow=c.createRadialGradient(x,y,0,x,y,r*2.6);
    glow.addColorStop(0,'#fff4b3');glow.addColorStop(1,'#ffbf7300');
    box(glow,0,0,w,h);
    for(let i=0;i<53;i++){
      const u=rand()*w,v=road*(.35+rand()*.52),s=rand()*w*.09;
      poly('#fff3d637',u-s,v,u+s*.4,v-1-rand()*4,u+s,v,u,v+1)
    }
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
    c=layer.getContext('2d');fn();c=screen;
    return layer
  }
  // Cache each depth plane independently. Only the equipment is redrawn.
  let sky,evening,grain,planes;
  function resize(){
    w=canvas.clientWidth;h=canvas.clientHeight;
    ratio=Math.max(.5,Math.min(devicePixelRatio||1,2,2600/w));
    canvas.width=w*ratio;canvas.height=h*ratio;
    road=h*.795;
    unit=Math.min(h/845,w/590);
    seed=42;
    sky=surface(w*ratio,h*ratio,()=>{c.scale(ratio,ratio);drawSky()});
    seed=42;evening=surface(w*ratio,h*ratio,()=>{c.scale(ratio,ratio);drawSky(true)});
    grain=surface(170,170,()=>{
      const bits=c.createImageData(170,170);
      for(let i=0;i<bits.data.length;i+=4){
        const v=rand()>.5?255:0;
        bits.data[i]=v;bits.data[i+1]=v;bits.data[i+2]=v;bits.data[i+3]=rand()*12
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
        box('#534847',0,-58,1700,60);box('#c18153',0,-69,1700,11);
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
  function annotate(t,x,y,begin,finish,label){
      if(t<=begin||t>=finish||!label)return;
      const opacity=ease(begin,begin+.48,t)-ease(finish-.48,finish,t);
      const size=Math.max(13,Math.min(20,w/90)),height=size*2.25;
      c.save();c.scale(ratio,ratio);c.globalAlpha=opacity;
      c.font='bold '+size+'px Arial';
      const width=c.measureText(label).width+size*2;
      const mid=Math.min(w-width/2-10,Math.max(width/2+10,x));
      const top=Math.min(y-height-25,Math.max(.382*h,road-341*unit))+6*(1-opacity);
      line(white,1.5,mid,top+height,x,y);oval(ink,x,y,6);oval(white,x,y,3);
      c.fillStyle=ink;c.beginPath();
      c.roundRect(mid-width/2,top,width,height,height*.5);c.fill();
      c.fillStyle=white;c.textAlign='center';c.textBaseline='middle';
      c.fillText(label,mid,top+height*.51);c.restore()
  }
  function draw(time){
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
    c.setTransform(1,0,0,1,0,0);c.drawImage(sky,0,0);
    const sunset=ease(20,54,time);
    if(sunset){c.globalAlpha=sunset;c.drawImage(evening,0,0);c.globalAlpha=1}
    c.setTransform(ratio,0,0,ratio,0,0);
    oval('#fff8d7',w*.79,road*(.563+.115*sunset),Math.min(road*.19,w*.134));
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
    if(visible(0,710)){
      seed=733;
      at(start-530,-44,1,frame);
      at(start-397,-41,1.34,()=>crane('#574240','#ec8651'));
      at(start-615,-22,1.54,()=>mound(0,0,1.45));
      at(start+276,-25,1,()=>mound(0,0,1.29));
      at(start-309,-14,1,()=>excavator(t));
      worker(start+163,-21,1.17,time)
    }
    if(visible(1180,280))at(start+1180,-8,1,()=>lab(time));
    if(visible(3450,580)){
      at(start+3126,-39,1,plant);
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
      at(start+x,-38,1.73,()=>palm('#2a403c','#706342'));
      at(start+x+63,-37,.93,()=>palm('#35473c','#79633e'))
    }
    if(visible(6437,890))at(start+6437,-26,1,()=>grove(time));
    if(visible(5592,380))at(start+5592,-26,1,()=>scales(time));
    if(visible(4660,1700))at(start+4660,-26,1,()=>yard(time));
    for(const x of [480,851,1740,2250,2880,4020,5130,6010,7070]){
      if(visible(x,100))streetlight(start+x,-24,time)
    }
    planes[5](-camera,33);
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
      c.restore()
    }
    box(ink,0,33,center*2+1,h/u);
    planes[6](-camera*1.5,56);
    c.setTransform(1,0,0,1,0,0);
    box(c.createPattern(grain,'repeat'),0,0,canvas.width,canvas.height);
    const note=(x,y,begin,finish,label)=>annotate(time,(start+x)*u,road-y*u,begin,finish,label);
    note(distance-42,120,4.25,7.7,tag.buyer);
    note(distance-42,120,7.8,10.65,tag.check);
    note(distance,87,11.3,15.3,tag.haul);
    note(3686,21+115*ease(26.3,31,t),20.35,23.9,tag.output);
    note(4543,138,25.75,31.45,tag.stone);
    note(4777,125,25.75,28.6,tag.paper);
    note(4543,117,31.6,33.3,tag.alert);
    note(4777+815*cart,128,34.2,38.8,tag.swap);
    note(4777+815*cart,126,39.3,44.6,tag.trial);
    note(6437-112,197,46.4,49.25,tag.seed);
    note(6437+184,72,49.45,53.2,tag.moisture);
  }
  return draw
}
