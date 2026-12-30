"""Render a disposable local browser audit from synthetic integration-test responses."""

from html import escape

SIZES = [(320, 568), (390, 844), (768, 720), (1280, 820)]


def harness(pages, ar):
    frames = []
    for name, page in pages.items():
        for width, height in SIZES:
            frames.append(
                f'<iframe title="{name}-{width}" width="{width}" height="{height}" '
                f'srcdoc="{escape(page)}"></iframe>'
            )
    return (
        '<!doctype html><meta charset="utf-8"><body data-dir="'
        + ("rtl" if ar else "ltr")
        + '">'
        + "".join(frames)
        + CHECKS
    )


CHECKS = """<script>
window.addEventListener("load", () => {
 const failures = [], frames = document.querySelectorAll("iframe");
 let forms=0, controls=0, offline=0, samples=0;
 const luminance = rgb => rgb.slice(0,3).map(x=>x/255)
   .map(c=>c<=0.04045?c/12.92:((c+0.055)/1.055)**2.4)
   .reduce((sum,c,i)=>sum+c*[0.2126,0.7152,0.0722][i],0);
 const rgb = color => color.startsWith("rgb") ? color.match(/[0-9.]+/g).map(Number) : [];

 for(const frame of frames) {
  const d=frame.contentDocument, w=frame.contentWindow;
  const check=(ok,msg)=>{if(!ok) failures.push(frame.title+" "+msg)};
  try {
   check(d.documentElement.dir===document.body.dataset.dir,"direction");
   check(d.querySelectorAll("h1").length===1,"page heading");
   check(!d.querySelector("[name=api_key]"),"credential");
   const fit=()=>d.documentElement.scrollWidth<=d.documentElement.clientWidth+1;
   check(fit(),"page width");
   for(const s of d.querySelectorAll("main details")) s.open=true;
   check(fit(),"expanded width");
   // Only solid backgrounds. Gradients, transparency and art need visual review.
   for(const el of d.querySelectorAll("main :is(p,h1,h2,h3,button,a,small,summary,label,strong)")){
    if(!el.getClientRects().length || !el.textContent.trim())continue;
    const style=w.getComputedStyle(el);
    const fg=rgb(style.color);
    if(fg.length!==3)continue;
    let bg=[];
    for(let n=el;n;n=n.parentElement){
     const rule=w.getComputedStyle(n);
     if(rule.backgroundImage!=="none" || rule.opacity!=="1")break;
     const v=rgb(rule.backgroundColor);
     if(v.length===3){bg=v;break}
     if(v[3]!==0)break;
    }
    if(!bg.length)continue;
    samples++;
    const a=luminance(fg), b=luminance(bg), size=parseFloat(style.fontSize);
    const large=size>=24 || (size>=18.67 && Number(style.fontWeight)>=700);
    check((Math.max(a,b)+.05)/(Math.min(a,b)+.05)>=(large?3:4.5),
      "contrast "+el.tagName+" "+fg+" on "+bg);
   }
   const error=d.querySelector("[aria-invalid=true]");
   if(error) {
    error.focus();
    check(error===d.activeElement && error.autofocus,"error focus");
    check(!!d.getElementById(error.getAttribute("aria-describedby")),"error description");
   }
   const fields="main input:not([type=hidden]),main textarea,main select,main button";
   for(const el of d.querySelectorAll(fields)){
    const r=el.getBoundingClientRect();
    if(!r.width)continue;
    controls++;
    const label=el.labels?.[0];
    const title=label?.textContent.trim()||el.textContent.trim()||el.getAttribute("aria-label");
    check(!!title,el.name+" label");
    const target=el.type==="checkbox" ? label : el;
    check(target.getBoundingClientRect().height>=43.9,el.name+" touch");
   }
   for(const form of d.querySelectorAll("main form[method=post]")){
    forms++;
    if(!d.querySelector("script") || !form.querySelector("button")) continue;
    Object.defineProperty(w.navigator,"onLine",{value:false,configurable:true});
    const btn=form.querySelector("button");
    const before=new w.URLSearchParams(new w.FormData(form)).toString();
    const attempt=new w.SubmitEvent("submit",{bubbles:true,cancelable:true,submitter:btn});
    form.dispatchEvent(attempt);
    const note=d.querySelector(".connection[role=alert]");
    check(attempt.defaultPrevented && !!note,"offline notice");
    check(before===new w.URLSearchParams(new w.FormData(form)).toString(),"input retention");
    delete w.navigator.onLine;
    w.dispatchEvent(new w.Event("online"));
    check(!d.querySelector(".connection"),"reconnect");
    offline++;
   }
  } catch(err){ failures.push(frame.title+" "+err.message) }
 }
 document.body.textContent=JSON.stringify({frames:frames.length,controls,forms,offline,samples,
 failures:[...new Set(failures)]});
});
</script>"""
