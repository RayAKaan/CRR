"""Build a local browser check page from the verified static demo."""

import html
import sys
from pathlib import Path

ENTRIES = ("index", "ar/index", "crr/demo/index", "ar/crr/demo/index")
SIZES = ((320, 568), (360, 640), (390, 844), (768, 720), (1280, 880), (844, 390))


def harness(base: Path):
    frames = []
    for name in ENTRIES:
        page = html.escape((base / (name + ".html")).read_text("utf8"))
        for width, height in SIZES:
            frames.append(
                f'<iframe title="{name}-{width}" width="{width}" height="{height}" '
                f'srcdoc="{page}"></iframe>'
            )
    return "<!doctype html><meta charset=utf-8><body>" + "".join(frames) + CHECKS


CHECKS = """<script>
window.addEventListener('load',()=>{
 const failures=[];let n=0,changes=0,scenes=0;
 for(const f of document.querySelectorAll('iframe')){
  const d=f.contentDocument,by=id=>d.getElementById(id),rect=el=>el.getBoundingClientRect();
  const check=(ok,msg)=>{if(!ok)failures.push(f.title+' '+msg)};
  try{
   check(d.documentElement.scrollWidth<=d.documentElement.clientWidth+1,'width');
   check(by('lab').open===f.title.includes('demo'),'demo entry');
   check(rect(by('login')).bottom<=rect(d.querySelector('.intro')).top,'header');
   if(!by('lab').open)by('methods').click();
   check(by('lab').open,'dialog');
   for(const el of d.querySelectorAll('details')){
     el.open=true;check(by('lab').scrollWidth<=by('lab').clientWidth+1,'details width');
   }
   const goals=by('goals').children;
   check(goals.length===6,'actions');
   for(const goal of goals){
     goal.click();
     check(goal.getAttribute('aria-pressed')==='true'&&by('answer').textContent.length>30,'answer');
     by('jump').click();
     check(!by('lab').open&&d.activeElement===by('rail'),'seek');
     by('methods').click();
   }
   check(by('transcript').children.length>10,'transcript');
   by('switch').addEventListener('click',event=>event.preventDefault(),{once:true});
   by('switch').click();
   check(by('switch').hash.startsWith('#270-0-1-5-'),'language state');
   const select=by('sample');
   check(select.options.length===16,'library');
   for(const el of select.options){
     select.value=el.value;select.dispatchEvent(new Event("change",{bubbles:true}));
     check(by('uses').children.length&&
       !by('uses').textContent.includes('undefined'),'uses '+el.value);
     check(by('lab').scrollWidth<=by('lab').clientWidth+1,'library width');changes++;
   }
   const seeds=by('samples').children[1];seeds.click();
   check(!by('clues').hidden&&seeds.getAttribute('aria-pressed')==='true','specimen');
   by('lab').querySelector('.close').click();check(!by('lab').open,'return');
   const press=key=>by('rail').dispatchEvent(new KeyboardEvent('keydown',{key,cancelable:true}));
   press('Home');
   for(let i=0;i<14;i++){
     check(rect(by('caption')).top>=rect(by('model')).height*.78,'caption hits truck');
     check(rect(by('caption')).bottom<=rect(by('rail')).top+5,'touch rail');
     if(+f.width<=760&&+f.height>560)
       check(rect(by('caption')).bottom<=rect(by('methods')).top+4,'caption vs methods');
     check(rect(d.querySelector('.intro')).bottom<=rect(by('model')).height*.45,'copy');
     check(rect(d.querySelector('h1')).width>=d.querySelector('h1').scrollWidth-1,'heading width');
     check(rect(d.querySelector('nav')).left>=0&&
       rect(d.querySelector('nav')).right<=+f.width,'nav');
     press('ArrowRight');scenes++;
   }
   check(by('rail').getAttribute('aria-valuenow')==='100','end');
   by('motion').click();check(by('rail').getAttribute('aria-valuenow')==='0','replay');
   by('motion').click();n++;
  }catch(e){failures.push(f.title+' '+e.message)}
 }
 document.body.textContent=JSON.stringify({frames:n,changes,scenes,
  failures:[...new Set(failures)]});
});
</script>"""


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(harness(Path(sys.argv[1])), encoding="utf8")
