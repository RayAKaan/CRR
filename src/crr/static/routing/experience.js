const $ = (s) => document.querySelector(s),
  root = $("#root"),
  modal = $("#panel");
let ar = false,
  reduced = matchMedia("(prefers-reduced-motion: reduce)").matches,
  mode = 0,
  selected = -1,
  focusDemand = -1,
  page = "landing",
  saved = [],
  frame,
  active = 0,
  model;
const T = (s) => s.split("|")[+ar] ?? s.split("|")[0],
  fmt = (n) => n.toLocaleString("en-US", { maximumFractionDigits: 2 }),
  sar = (n) => "<bdi>" + fmt(n) + " " + T("SAR|ر.س") + "</bdi>";
const icons = {
  go: "M4 12h16m-7-7 7 7-7 7",
  out: "M5 19 19 5M5 5h14v14",
  down: "M12 3v18m-7-7 7 7 7-7",
  plus: "M4 12h16M12 4v16",
  close: "M5 5l14 14M5 19 19 5",
  menu: "M2 9h20M2 15h20",
  pause: "M9 6v12M15 6v12",
  play: "M7 4v16l13-8z",
  globe:
    "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20",
};
const icon = (k) =>
  `<svg aria-hidden="true" class="ico ${k}" viewBox="0 0 24 24"><path d="${icons[k]}"/></svg>`;
const b = (k, v, c = "", label = "") =>
  `<button data-k="${k}" class="${c}" ${label ? 'aria-label="' + T(label) + '"' : ""}>${v}</button>`;
const logo = () =>
  b(
    "home",
    '<svg viewBox="0 0 44 40" aria-hidden="true"><path d="M1 34V22C1 10 9 3 22 3H41V11H22Q9 11 9 23V34ZM13 34V23Q13 15 23 15H41V23H22V34ZM26 34V27H41V34Z"/></svg>CRR',
    "brand",
    "CRR home|الرئيسية",
  );
const pill = (k, t, arrow = "go", cl = "") =>
  b(k, T(t) + "<i>" + icon(arrow) + "</i>", "pill " + cl);
function nav(w = false) {
  return `<header>${logo()}<nav>${b("story", T("How it works|كيف يعمل"))}${b("network", T("Material index|استكشف المسارات"))}${b("about", T("About CRR|عن المنصة"))}</nav><div class="actions">${b("lang", icon("globe") + (ar ? "EN" : "العربية"), "lang")}${w ? b("home", T("Home|الرئيسية") + icon("out"), "entry") : b("work", T("Workspace|مساحة العمل") + icon("out"), "entry")}${b("menu", icon("menu"), "mini", "Menu|القائمة")}</div></header>`;
}
function foot() {
  return `<footer>${logo()}<div>${b("method", T("Methodology|المنهجية"))}${b("terms", T("Terms|الشروط"))}${b("privacy", T("Privacy|الخصوصية"))}${b("motion", T(reduced ? "Enable motion|تفعيل الحركة" : "Pause motion|إيقاف الحركة"))}</div><small>${T("DEMO / SYNTHETIC DATA|عرض ببيانات افتراضية")}</small></footer>`;
}
let stream = 4,
  tonnes = 10;
function landing() {
  return `<section id="story"><div class="sticky">
  <div id="land"><div class="drawing"><canvas id="mono" aria-hidden="true"></canvas><canvas id="district" aria-hidden="true"></canvas><svg id="roads" aria-hidden="true"></svg></div><div class="pins"></div><div class="mapLegend" aria-hidden="true"><span class="lg lg-base">${T("Baseline route|?????? ???????")}</span><span class="lg lg-opp">${T("Candidate destination|???? ??????")}</span><span class="lg lg-proc">${T("Transformation|?????")}</span><span class="lg lg-sel">${T("Selected / best net|??????? / ???? ????")}</span></div></div>
  ${nav()}
  <article id="intro" class="copy">
   <p class="eyebrow">${T("Computational Resource Routing|??????? ???????? ???????")}</p>
   <h1>${T("What if waste<br>had a buyer?|مَن يشتري<br>مخلّفاتك؟")}</h1>
   <p>${T("CRR matches factory by‑products to businesses that need them. Compare what you keep after processing and freight.|تساعد المنصة المصانع في العثور على منشآت تستفيد من منتجاتها الثانوية ومقارنة العائد من كل مسار بعد التكاليف.")}</p>
   ${pill("jump1", "Follow a load|تتبّع شحنة", "down")}
  </article>
  <article id="chap" class="copy" inert>
   <label class="picker">${T("Example|مثال افتراضي")}<select id="stream">${catalog.map((m, i) => '<option value="' + i + '" ' + (i === stream ? "selected" : "") + ">" + T(m[1]) + "</option>").join("")}</select></label>
   <div class="narrative"></div>
  </article>
  <div class="landingFoot">
   <div class="steps">${["Overview|نظرة عامة", "Today|اليوم", "New uses|استخدامات جديدة", "Net value|صافي العائد"].map((s, i) => b("jump" + i, T(s))).join("")}</div>
   ${b("next", T("Scroll to follow the story|مرّر لمتابعة القصة") + icon("down"), "discover")}
   ${b("motion", icon(reduced ? "play" : "pause"), "switch", reduced ? "Enable motion|تفعيل الحركة" : "Pause motion|إيقاف الحركة")}
  </div>
 </div></section>
 <section id="network">
 <div class="line"><span>${T("Material index|دليل المواد")}</span><span>${T("6 materials · 12 possible uses · Illustrative data|٦ مواد · ١٢ استخدامًا محتملًا · بيانات افتراضية")}</span></div>
 <h2>${T("Find a use for what’s left.|ابحث عن استخدام للفائض.")}</h2>
 <div class="modes">${b("supply", T("I have material|لديّ مواد"))}${b("demand", T("I need material|أحتاج إلى مواد"))}</div>
 <p aria-live="polite" id="hint"></p><div class="list"></div><div id="match"></div></section>
 <section id="about"><div><small>${T("Computational Resource Routing|التوجيه الحاسوبي للموارد")}</small><h2>${T("The next time a load leaves.|في الشحنة المقبلة.")}</h2></div><div><p>${T("A factory can check who needs its surplus before it sells. A producer can look for a secondary source of raw material before it buys.|يمكن للمصنع معرفة من قد يستفيد من فائضه قبل البيع، وللمنتج البحث عن مصدر آخر لمواده الخام قبل الشراء.")}</p>
 <p>${T("CRR brings those decisions together. When the grade, volume or freight cost changes, compare the routes again. Sometimes your current buyer is still the best choice.|تجمع المنصة القرارين. عند تغيّر الدرجة أو الكمية أو تكلفة النقل، قارن المسارات مجددًا. قد يظل المشتري الحالي هو الخيار الأفضل.")}</p>
 <p>${T("This private demo uses fictional buyers and prices. Verify demand, specifications and permissions before acting.|يستخدم العرض الخاص مشترين وأسعارًا افتراضية. تحقّق من الطلب والمواصفات والتصاريح قبل أي إجراء.")}</p>${pill("work", "Compare a sample load|قارن شحنة افتراضية")}</div></section>${foot()}`;
}
function sample() {
  const data = catalog[stream];
  return {
    id: stream,
    t: tonnes,
    baseline: data[4],
    routes: data[3].map(([, , , p, k, cap, f]) => ({ p, k, cap, f, ok: true })),
  };
}
function names() {
  const d = catalog[stream];
  return [T("Usual buyer|المشتري الحالي"), ...d[3].map((r) => T(r[0]))];
}
const quantities = () => "<bdi>" + tonnes + " " + T("t|طن") + "</bdi>";
function valueRows() {
  const m = sample(),
    r = evaluate(m),
    all = [r.c, ...r.values],
    best = r.winners[0];
  const stateFor = (i) => { if (i > 0 && r.values[i - 1] === "capacity") return "blocked"; if (r.winners.includes(i)) return "selected"; return i === 0 ? "baseline" : "candidate"; };
  const labelFor = (i) => { const st = stateFor(i); if (st === "selected") return T("Best net|???? ????"); if (st === "blocked") return T("Over capacity|??? ?????"); if (st === "baseline") return T("Baseline|??????"); return T("Candidate|???? ?????"); };
  const note =
    r.winners.length > 1
      ? T("The highest returns are tied.|?????? ???? ????????.")
      : best
        ? T("Extra per load|??????? ??? ????") +
          " <b>" +
          sar(r.best - r.c) +
          "</b>"
        : T(
            "Keep the current route for this load.|?????? ?????? ???? ???? ??????.",
          );
  return (
    '<div class="rates" aria-label="' + T("Route comparison|?????? ????????") + '">' +
    all
      .map((v, i) => {
        const st = stateFor(i);
        const route = i > 0 ? m.routes[i - 1] : null;
        const detail = i === 0
          ? (T("Load|???????") + " " + fmt(m.t) + " t ? " + fmt(m.baseline) + " SAR/t")
          : (fmt(m.t) + " t ? (" + fmt(route.p) + " ? " + fmt(route.k) + ") ? " + (route.f === null ? "?" : fmt(route.f)) + " ? " + T("cap|???") + " " + fmt(route.cap) + " t");
        return (
          '<div class="rateRow state-' + st + (r.winners.includes(i) ? " best" : "") + '">' +
          '<span class="rateName"><span class="rateTitle">' + names()[i] + '</span><small class="rateState">' + labelFor(i) + " ? " + detail + "</small></span>" +
          "<b>" +
          (typeof v === "number" ? sar(v) : T("Max |???? ") + route.cap + T(" t| ??")) +
          "</b></div>"
        );
      })
      .join("") +
    '</div><div class="lift">' +
    note +
    "</div>" +
    ratekey()
  );
}
function ratekey() {
  return (
    '<div class="ratekey" role="note">' +
    '<span class="k-baseline">' +
    T("Usual buyer · baseline|المشتري الحالي · الأساس") +
    "</span>" +
    '<span class="k-best">' +
    T("Best net this load|أفضل صافي لهذه الشحنة") +
    "</span>" +
    '<span class="k-blocked">' +
    T("Blocked · needs quote or capacity|محجوب · يلزم عرض أو سعة") +
    "</span></div>"
  );
}
function chapters(i) {
  const d = catalog[stream],
    [a, buyer] = d[3],
    cost = sar(tonnes * d[4]);
  if (i === 1)
    return `<p class="stateLine"><span class="dot dot-base"></span>${T("Current destination shown as baseline|?????? ??????? ???? ?????")}</p><h2>${T("The usual <br>buyer.|?????? ?????? <br>???????.")}</h2>
 <p>${T("A " + T(d[0]).toLowerCase() + " sends " + tonnes + (tonnes === 1 ? " tonne" : " tonnes") + " of " + (stream === 5 ? T(d[1]) : T(d[1]).toLowerCase()) + " to its usual buyer. After costs, it keeps|???? ??????? ???? ????? " + tonnes + " ?? ??? ??????? ???????. ???? ?????? ??? ???????? ??")} <b>${cost}</b>.</p><p class="aside">${T("Source ? material ? existing destination ? net proceeds.|?????? ? ?????? ? ?????? ??????? ? ???? ??????.")}</p>${pill("jump2", "Find other uses|???? ??? ????????? ????", "down")}`;
  if (i === 2)
    return `<p class="stateLine"><span class="dot dot-opp"></span>${T("Candidate destinations appear as opportunities (not transactions)|??????? ???????? ???? ???? ?? ??????")}</p><h2>${T("Two more <br>possibilities.|?????? <br>???????.")}</h2>
 <p>${T("CRR compares the material with what other businesses need. It could be used to make|????? ?????? ?? ???????? ????? ????. ???? ?? ????? ??? ?????? ???")} <b>${(stream === 4 && !ar ? "a " : "") + T(a[2]).toLowerCase()}</b> ${T("or|??")} <b>${T(buyer[2]).toLowerCase()}</b>.</p>
 <p class="aside">${T("Required grade|??? ??????")} &nbsp;?&nbsp; ${T(d[2])}. ${T("Each route is evaluated before it is treated as feasible.|??????? ?? ???? ??? ??????? ??????.")}</p>${pill("jump3", "Compare the returns|???? ???????", "down")}`;
  return `<p class="stateLine"><span class="dot dot-sel"></span>${T("Selected = best feasible net for this load (illustrative)|??????? = ???? ???? ???? ???? ?????? (???????)")}</p><h2>${T("Which pays more?|?????? ???? ??????")}</h2>
 <p class="ex">${T("Net after preparation and freight. Try " + (a[5] + 1) + " tonnes to see a capacity limit.|?????? ??? ??????? ??????. ???? " + (a[5] + 1) + " ?? ????? ?? ?????.")}</p>
 <label class="slider"><span>${T("Load size|??? ??????")} <output id="amount">${quantities()}</output></span><input type="range" min="1" max="45" value="${tonnes}" id="tons" aria-label="${T("Load size in tonnes|??? ?????? ?????")}"></label>
 <div id="returns" aria-live="polite">${valueRows()}</div>
 ${pill("example", "See the calculation|???? ??????")}`;
}function photo(i) {
  const marks = [
    "M3 28 14 7l7 4-11 21zM14 7l12 1 7 4-12-1M21 11l12 1-11 20H10M7 27l8-15m1 16 7-13m-3 13 7-13",
    "M3 19 11 5l18 2 4 14-12 11zM3 19l13-4L11 5m5 10 13-8-5 14-8-6 5 17 3-11h9",
    "M3 12 21 4l12 6-18 8zM3 12v5l12 6 18-8v-5M3 21l12 6 18-8M3 25l12 6 18-8M15 18v5",
    "M2 26C16 32 28 5 16 5S6 31 17 31 32 6 23 6 11 30 22 30Q28 30 34 16M4 22Q11 21 15 13",
    "M4 29C-2 18 24-2 31 7S14 37 4 29ZM8 26Q20 13 27 11M11 26Q18 20 24 15",
    "M17 9a6 6 0 1 0 0 .01M32 13a6 6 0 1 0 0 .01M20 25a6 6 0 1 0 0 .01M10 7l3 3m-1 13 3 3m9-15 3 3",
  ];
  return (
    '<svg aria-hidden="true" viewBox="0 0 36 36" class="material"><path d="' +
    marks[i] +
    '"/></svg>'
  );
}
function list() {
  let demand = mode === 1;
  $(".list").classList.toggle("needs", demand);
  $(".modes")
    .querySelectorAll("button")
    .forEach((el, i) => el.setAttribute("aria-pressed", mode === i));
  $("#hint").textContent = T(
    demand
      ? "Choose your business to see what material you could use.|اختر العملية التي تحتاج إلى مدخلات."
      : "Choose a material to see who could use it.|اختر مادة فائضة لعرض استخدامين محتملين.",
  );
  $(".list").innerHTML = catalog
    .map(([src, m, , rs], i) =>
      b(
        "pick" + i,
        photo(i) +
          "<h3>" +
          T(m) +
          "</h3><span>" +
          T(src) +
          "</span>" +
          icon("plus"),
        "tile " + (selected === i ? "chosen" : ""),
      ),
    )
    .join("");
  if (demand)
    $(".list").innerHTML = catalog
      .flatMap(([src, m, , rs], i) =>
        rs.map(([org, , out], j) =>
          b(
            "need" + (i * 2 + j),
            photo(i) + "<span>" + T(org) + "</span>" + icon("go"),
            "need",
          ),
        ),
      )
      .join("");
  $("#match").innerHTML = selected < 0 ? "" : detail(selected);
}
function detail(i) {
  const [src, mat, spec, rs] = catalog[i];
  return `<div class="detail"><div class="from"><small>${T("EXAMPLE SOURCE|مصدر افتراضي")} / 0${i + 1}</small><h3>${T(mat)}</h3><p>${T(src)}</p>${photo(i)}<p>${T(spec)}</p></div>
 <svg class="fork" viewBox="0 0 100 400" preserveAspectRatio="none" aria-hidden="true"><path d="M0 200 C70 200 30 100 100 100M0 200 C70 200 30 300 100 300"/></svg>
 <div class="to">${rs.map(([buyer, via, end], j) => `<article class="${focusDemand === j ? "highlight" : ""}"><small>${T("POTENTIAL USE|استخدام محتمل")} 0${j + 1}</small><h3>${T(buyer)}</h3><p>${T(via)} &nbsp;${ar ? "←" : "→"}&nbsp; ${T(end)}</p>${b("check" + j, T("Check requirements|تحقق من الشروط") + icon("plus"))}</article>`).join("")}</div></div>
 <div class="pair"><p>${T("See how these options compare for a sample 10-tonne lot. You can change the figures.|قارن الخيارين لدفعة افتراضية من ١٠ أطنان. يمكنك تغيير الأرقام.")}</p>${pill("compare", "See comparison|شاهد المقارنة")}</div>`;
}
function fmtTitle(t) {
  return "<h2>" + T(t) + "<u>.</u></h2>";
}
function workspace() {
  return `<small>${T("LOCAL WORKSPACE / SYNTHETIC ONLY|مساحة عمل محلية / بيانات افتراضية")}</small>${fmtTitle("Compare routes|قارن المسارات")}<p>${T("Select a material to model two potential buyers against a current arrangement. Use fictional inputs only.|اختر مادة لمقارنة مشترين محتملين بوضعك الحالي. استخدم أرقامًا افتراضية فقط.")}</p><div class="choices">${catalog.map(([, m], i) => b("case" + i, photo(i) + T(m) + icon("out"))).join("")}</div><h3>${T("Saved in this tab|المحفوظ في علامة التبويب")}</h3><p>${T("Reloading clears this session.|تُمسح الجلسة عند إعادة تحميل الصفحة.")}</p>${saved.map((x, i) => b("saved" + i, "#" + (saved.length - i) + " / " + T(catalog[x.id][1]) + " · " + fmt(x.t) + " t " + icon("go"), "saved")).join("")}`;
}
function setup(i) {
  const data = catalog[i];
  model = {
    id: i,
    t: 10,
    baseline: data[4],
    routes: data[3].map(([, , , p, k, cap, f]) => ({ p, k, cap, f, ok: true })),
  };
}
const input = (key, label, n, min = 0) =>
  `<label>${T(label)}<input name="${key}" type="number" min="${min}" max="10000000" step="1" value="${n ?? ""}" required></label>`;
function edit() {
  let d = catalog[model.id];
  return `${b("work", T("‹ All materials|‹ كل المواد"))}${fmtTitle(d[1])}<p>${T(d[0])} · ${T("One whole lot. Synthetic prices in SAR per input tonne, after yield adjustments. Use whole numbers.|دفعة كاملة. أسعار افتراضية بالريال للطن المدخل بعد احتساب الفاقد. استخدم أعدادًا صحيحة.")}</p>
 <form><div class="baseline">${input("t", "Lot size · t|حجم الدفعة · طن", model.t, 1)}${input("base", "Current net / t|صافي العائد الحالي للطن", model.baseline, -10000000)}</div>
 <div class="offers">${model.routes
   .map(
     (
       x,
       j,
     ) => `<fieldset><small>${T("OPTION|الخيار")} 0${j + 1}</small><h3>${T(d[3][j][0])}</h3><p>${T(d[3][j][1])} ${ar ? "←" : "→"} ${T(d[3][j][2])}</p>
 <div class="fields">${input("p" + j, "Offer / t|العرض للطن", x.p)}${input("k" + j, "Preparation / t|التجهيز للطن", x.k)}${input("cap" + j, "Buyer capacity · t|سعة المشتري بالطن", x.cap)}${input("f" + j, "Freight / lot|النقل للدفعة", x.f)}</div>
 <label class="box"><input type="checkbox" name="unknown${j}" ${x.f === null ? "checked" : ""}>${T("Freight unknown|تكلفة النقل مجهولة")}</label>
 <label class="box"><input type="checkbox" name="ok${j}" ${x.ok ? "checked" : ""}>${T("Assume requirements met|افترض استيفاء الشروط")}</label></fieldset>`,
   )
   .join("")}</div>
 <p>${T("Check material condition|تحقق من حالة المادة")} · ${T(d[2])}</p><button class="pill">${T("Calculate net value|احسب صافي القيمة")}<i>${icon("go")}</i></button></form>`;
}
function read() {
  const f = $("form").elements,
    N = (k) => (f[k].value === "" ? "" : Number(f[k].value));
  model.t = N("t");
  model.baseline = N("base");
  model.routes = model.routes.map((_, j) => ({
    p: N("p" + j),
    k: N("k" + j),
    cap: N("cap" + j),
    f: f["unknown" + j].checked ? null : N("f" + j),
    ok: f["ok" + j].checked,
  }));
}
function results() {
  const d = catalog[model.id],
    r = evaluate(model),
    names = [
      T("Current arrangement|الخيار الحالي"),
      ...d[3].map((x) => T(x[0])),
    ],
    issues = {
      capacity: "Insufficient capacity|سعة غير كافية",
      spec: "Requirements unconfirmed|الشروط غير مؤكدة",
      quote: "Missing freight quote|تكلفة النقل مجهولة",
    };
  return `<small>CRR / ${T("ILLUSTRATIVE ROUTE REPORT|تقرير مسارات افتراضي")} · ${T(d[1])} · ${fmt(model.t)} t</small>
 ${fmtTitle(r.winners.length > 1 ? "Tied options|خيارات متعادلة" : r.winners[0] === 0 ? "Keep current|احتفظ بالخيار الحالي" : "Highest net value|أعلى صافي عائد")}
 <h3>${r.winners.map((i) => names[i]).join(" + ")}</h3>
 <p class="explain">${T("This example compares one whole lot after preparation and freight. The current arrangement is already net.|يقارن المثال دفعة كاملة بعد خصم التجهيز والنقل. المبلغ الحالي صافٍ بالفعل.")}</p>
 <div class="tools">${model.fromStory ? b("storyback", T("Example map|خريطة المثال")) : ""}${b("edit", T("Change figures|غيّر الأرقام") + icon("go"))}${b("method", T("How it’s calculated|طريقة الحساب"))}</div>
 <div class="result"><div>${T("Net per lot|صافي الدفعة")}<strong>${sar(r.best)}</strong></div><div>${T("Above current net|الزيادة عن الحالي")}<strong>${sar(r.best - r.c)}</strong></div></div>
 ${[r.c, ...r.values]
   .map((v, i) => {
     let x = model.routes[i - 1];
     return `<article class="row ${r.winners.includes(i) ? "win" : ""}"><div><strong>${names[i]}</strong><p>${!i ? fmt(model.baseline) + " SAR/t" : T(d[3][i - 1][1]) + " · " + T(d[3][i - 1][2]) + "<br><bdi>" + fmt(model.t) + " × (" + fmt(x.p) + " − " + fmt(x.k) + ") − " + (x.f === null ? "?" : fmt(x.f)) + " SAR</bdi> · " + T("Capacity|السعة") + " " + fmt(x.cap) + " t"}</p></div><b>${typeof v === "number" ? sar(v) : T(issues[v])}</b></article>`;
   })
   .join("")}
 <p>${T("Confirm before acting|تحقق قبل اتخاذ أي قرار")} · ${T(d[2])}. ${T("Check pricing, permissions and actual buyer terms. No trade, approval or savings are guaranteed.|تحقق من الأسعار والتصاريح وشروط المشتري الفعلية. لا نضمن أي صفقة أو موافقة أو توفير.")}</p>
 <div class="actions">${pill("save", "Save copy|احفظ نسخة")}${b("work", T("Other materials|مواد أخرى"))}${b("print", T("Print report|اطبع التقرير") + icon("out"))}</div>`;
}
function show(s) {
  cancelAnimationFrame(frame);
  if (stop) stop();
  stop = null;
  document.body.classList.toggle("still", reduced);
  page = s;
  document.documentElement.dir = ar ? "rtl" : "ltr";
  document.documentElement.lang = ar ? "ar" : "en";
  root.innerHTML =
    s === "landing"
      ? landing()
      : nav(s === "workspace") +
        "<main>" +
        { workspace, edit, results }[s]() +
        "</main>" +
        foot();
  window.scrollTo({ top: 0, behavior: "instant" });
  if (s === "landing") {
    list();
    motion();
  } else if (s === "edit") {
    let f = $("form");
    const sync = () =>
      model.routes.forEach((x, j) => {
        f.elements["f" + j].disabled = f.elements["unknown" + j].checked;
      });
    f.onchange = sync;
    sync();
    f.onsubmit = (e) => {
      e.preventDefault();
      read();
      show("results");
    };
  }
  root.querySelector("h1,h2").tabIndex = -1;
  root.querySelector("h1,h2").focus({ preventScroll: true });
}
function scrollToPart(id, offset = 0) {
  if (page !== "landing") show("landing");
  let node = $("#" + id);
  let top = scrollY + node.getBoundingClientRect().top + offset;
  node.tabIndex = -1;
  node.focus({ preventScroll: true });
  window.scrollTo({ top, behavior: reduced ? "instant" : "smooth" });
}
function info(s) {
  let copy = {
    terms: [
      "Terms of this demo|شروط العرض",
      "Private design preview. Use fictional data only. Examples are possible uses, not verified demand, approved processes or trading offers. No financial or regulatory assurances. Commercial terms require separate legal review.|عرض تصميم خاص. استخدم معلومات افتراضية فقط. الأمثلة لا تثبت طلبًا فعليًا أو إجراءات معتمدة أو عروضًا تجارية. لا ضمانات مالية أو تنظيمية. تخضع الشروط التجارية لمراجعة قانونية مستقلة.",
    ],
    privacy: [
      "Preview privacy|خصوصية العرض",
      "Inputs remain in this tab’s memory until reload. This demo sends no figures to a server and uses no analytics or tracking cookies. Printed files remain wherever you save them. A production privacy notice is still required.|تبقى الأرقام في ذاكرة التبويب حتى إعادة التحميل. لا يرسل العرض أرقامًا إلى خادم ولا يستخدم أدوات التتبع. تبقى الملفات حيث تحفظها. يلزم إعداد سياسة خصوصية للإطلاق.",
    ],
    method: [
      "How value is compared|كيفية المقارنة",
      "Net per lot = input tonnes × (offer per tonne − preparation per tonne) − freight. The offer must already account for usable yield. The entire lot must fit. Unmet requirements and missing freight block a route. An explicit zero is valid. All example buyers and prices are invented.|صافي الدفعة = عدد الأطنان × (سعر الطن − تكلفة تجهيز الطن) − الشحن. يجب أن يراعي العرض الفاقد وأن تستوعب السعة كامل الدفعة. لا يُقبل مسار بشروط غير مستوفاة أو نقل مجهول. الصفر قيمة صالحة. المشترون والأسعار افتراضيون.",
    ],
  }[s];
  if (s.startsWith("check")) {
    let d = catalog[selected],
      r = d[3][+s.slice(-1)];
    copy = [r[0], d[2], r[1]];
    copy.push(
      T("Sample capacity|سعة افتراضية") +
        " · " +
        r[5] +
        " t. " +
        T(
          "Confirm grade, traceability, process suitability, local approvals and written terms with the recipient. No buyer has been verified.|تحقق من الدرجة والتتبع وملاءمة العملية والموافقات والشروط المكتوبة مع المستلم. لم يتم تأكيد أي مشترٍ.",
        ),
    );
  }
  modal.innerHTML =
    b("close", icon("close"), "exit", "Close|إغلاق") +
    "<small>CRR / " +
    T("PREVIEW|عرض") +
    "</small><h3>" +
    T(copy[0]) +
    "</h3>" +
    copy
      .slice(1)
      .map((x) => "<p>" + T(x) + "</p>")
      .join("") +
    (s.startsWith("check")
      ? pill("compare", "Compare routes|قارن المسارات")
      : "");
  modal.showModal();
}
function choose(i, demand = -1) {
  selected = i;
  focusDemand = demand;
  list();
  scrollToPart("match", -12);
}
document.addEventListener("click", (e) => {
  let el = e.target.closest("[data-k]");
  if (!el) {
    $("nav")?.classList.remove("expanded");
    $("[data-k=menu]")?.setAttribute("aria-expanded", "false");
    return;
  }
  let k = el.dataset.k;
  $("nav").classList.toggle(
    "expanded",
    k === "menu" && !$("nav").classList.contains("expanded"),
  );
  let menu = $("[data-k=menu]");
  menu.setAttribute("aria-expanded", $("nav").classList.contains("expanded"));
  if (k === "menu") {
    if ($("nav").classList.contains("expanded"))
      $("nav button").focus({ preventScroll: true });
    return;
  }
  if (modal.open) modal.close();
  if (k === "close") return;
  if (k === "home") return show("landing");
  if (k.startsWith("via")) {
    let id = +k.slice(3);

    if (id === 1) {
      scrollToPart("story", $("#story").offsetHeight * 0.265);
      return;
    }
    const item = catalog[stream],
      route = item[3][id - 2];
    modal.innerHTML =
      b("close", icon("close"), "exit", "Close|إغلاق") +
      "<small>" +
      T("Possible use · Sample data|استخدام محتمل · بيانات افتراضية") +
      "</small><h3>" +
      T(route[0]) +
      "</h3><p>" +
      T(item[1]) +
      " " +
      (ar ? "←" : "→") +
      " " +
      T(route[1]) +
      " " +
      (ar ? "←" : "→") +
      " " +
      T(route[2]) +
      "</p><p>" +
      T(item[2]) +
      ".</p><p>" +
      T("Capacity|السعة") +
      " · " +
      route[5] +
      T(" tonnes| طن") +
      "</p>" +
      pill("example", "See the calculation|اعرض الحساب");
    return modal.showModal();
  }
  if (k === "example") {
    model = sample();
    model.fromStory = true;
    return show("results");
  }
  if (k === "storyback") {
    stream = model.id;
    show("landing");
    k = "jump3";
  }
  if (k === "story" || k === "next") {
    if (page !== "landing") show("landing");
    if (k === "next" && active === 3) return scrollToPart("network");
    k = "jump" + (k === "story" ? 1 : active + 1);
  }
  if (["network", "about"].includes(k)) return scrollToPart(k);
  if (k === "lang") {
    let y = scrollY;
    if (page === "edit") read();
    ar = !ar;
    show(page);
    window.scrollTo(0, y);
    return;
  }
  if (k === "motion") {
    let y = scrollY;
    if (page === "edit") read();
    let where = el.closest("footer") ? "footer" : ".landingFoot";
    reduced = !reduced;
    show(page);
    window.scrollTo(0, y);
    $(where + " [data-k=motion]").focus({ preventScroll: true });
    return;
  }
  if (k.startsWith("jump"))
    return scrollToPart(
      "story",
      +k.slice(-1) *
        0.326 *
        ($("#story").offsetHeight - $(".sticky").offsetHeight) +
        10,
    );
  if (k === "work") return show("workspace");
  if (k === "supply" || k === "demand") {
    mode = k === "supply" ? 0 : 1;
    selected = focusDemand = -1;
    list();
    return;
  }
  if (k.startsWith("way")) {
    mode = 0;
    return choose(+k.slice(3), 0);
  }
  if (k.startsWith("need")) {
    let id = +k.slice(4);
    return choose(Math.floor(id / 2), id % 2);
  }
  if (k.startsWith("pick")) return choose(+k.slice(4));
  if (k.startsWith("case") || k === "compare") {
    setup(k === "compare" ? selected : +k.slice(4));
    return show(k === "compare" ? "results" : "edit");
  }
  if (k === "edit") return show("edit");
  if (k === "save") {
    saved.unshift(structuredClone(model));
    return show("workspace");
  }
  if (k.startsWith("saved")) {
    model = structuredClone(saved[+k.slice(5)]);
    return show("results");
  }
  if (k === "print") return window.print();
  info(k);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("nav")?.classList.contains("expanded")) {
    $("nav").classList.remove("expanded");
    $("[data-k=menu]").setAttribute("aria-expanded", "false");
    $("[data-k=menu]").focus();
  }
});
function boot() {
  let n = 0,
    done = false;
  setTimeout(() => {
    if (!done) $("#loading").hidden = false;
  }, 300);
  const jobs = [
    "550 40px Sans",
    "14px Mono",
    "18px Arabic",
    "400 96px Head",
  ].map((font) =>
    document.fonts
      .load(font)
      .finally(() => ($("#loading progress").value = ++n)),
  );

  Promise.race([
    Promise.allSettled(jobs),
    new Promise((ok) => setTimeout(ok, 2200)),
  ]).then(() => {
    done = true;
    $("#loading").hidden = true;
    show("landing");
  });
}
boot();
