const $ = (s) => document.querySelector(s),
  app = $("#app"),
  modal = $("#modal");
let scatterTime = -5000,
  ar = false,
  reduce = matchMedia("(prefers-reduced-motion: reduce)").matches,
  screenName = "home",
  anim,
  timer,
  step = 0,
  playing = false,
  elapsed = 0,
  historyList = [],
  fromHistory = false;
const sample = {
  t: 20,
  base: 700,
  direct: 760,
  price: 1100,
  yield: 90,
  sort: 100,
  freight: 1800,
  residue: 0,
  cap: 20,
};
let lot = { ...sample },
  original = { ...lot };
const L = (a, b) => (ar ? b : a),
  F = (v) => Number(v).toLocaleString("en-US", { maximumFractionDigits: 3 }),
  money = (v) => "<bdi>" + F(v) + " " + L("SAR", "ر.س") + "</bdi>";
const keys = {
  arrow: "M4 12H20M13 5l7 7-7 7",
  up: "M5 19L19 5M5 5h14v14",
  down: "M12 3v18M5 14l7 7 7-7",
  play: "M7 4l13 8-13 8Z",
  pause: "M8 5v14M16 5v14",
  close: "M5 5l14 14M19 5L5 19",
  plus: "M4 12h16M12 4v16",
  menu: "M2 8h20M2 16h20",
  globe:
    "M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0M2 12h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20Z",
  back: "M20 12H4M11 5l-7 7 7 7",
};
const I = (k) =>
    `<svg class="ico ${k}" aria-hidden="true" viewBox="0 0 24 24"><path d="${keys[k]}"/></svg>`,
  btn = (a, t, c = "") => `<button data-do="${a}" class="${c}">${t}</button>`;
function logo() {
  return btn(
    "home",
    '<svg width="41" height="35" viewBox="0 0 44 36" aria-hidden="true"><path fill="currentColor" d="M0 18 11 1h12L12 18l11 17H11zM17 18 28 1h13L30 18l11 17H28z"/></svg>CRR',
    "logo",
  );
}
function header(work = false) {
  return `<header>${logo()}<nav id="nav">${work ? btn("work", L("My scans", "عملياتي")) + btn("new", L("New scan", "تحليل جديد")) + btn("guide", L("Help", "مساعدة")) : btn("scan", L("Value Scan", "تحليل القيمة")) + btn("method", L("How it works", "كيف يعمل")) + btn("faq", L("FAQ", "الأسئلة الشائعة"))}</nav><div class="end">${btn("lang", I("globe") + (ar ? "EN" : "العربية"), "language")}${btn(work ? "home" : "work", (work ? L("Overview", "الرئيسية") : L("Workspace", "مساحة العمل")) + I("up"), "outline")}${btn("menu", I("menu") + '<span class="sr">Menu</span>', "menu")}</div></header>`;
}
function footer() {
  return `<footer>${logo()}<div>${btn("terms", L("Terms", "الشروط"))}${btn("privacy", L("Privacy", "الخصوصية"))}${btn("access", L("Accessibility", "إمكانية الوصول"))}${btn("sources", L("Methodology", "المنهجية"))}</div><small>${L("Internal preview · Synthetic data", "عرض داخلي · بيانات افتراضية")}</small></footer>`;
}
function home() {
  return `<div class="hero">${header()}<div class="center"><div class="art" aria-hidden="true"><div id="rock"></div><canvas></canvas></div><button class="scatter" data-do="scatter"><span>✳</span> ${L("Scatter", "بعثر")}</button><div class="intro">
<div class="eyebrow"><i></i>${L("Industrial resource intelligence", "ذكاء الموارد الصناعية")}</div>
<h1>${L("Turn offcuts<br>into <em>value.</em>", "حوّل بقايا التصنيع<br>إلى <em>قيمة.</em>")}</h1>
<p>${L("Compare routes for your industrial surplus and see what you keep after processing, yield loss and freight.", "قارن خيارات الاستفادة من الفائض الصناعي واكتشف صافي العائد بعد المعالجة والفاقد والنقل.")}</p>
<div class="actions">${btn("scan", L("Try Value Scan", "جرّب تحليل القيمة") + I("arrow"), "solid")}${btn("tour", "<span>" + I("play") + "</span>" + L("Watch tour", "شاهد الجولة") + " <small>01:00</small>", "watch")}</div></div></div>
<div class="rail">${btn("scan", I("down") + L("Scroll to explore", "مرّر للاستكشاف"), "eyebrow explore")}<div class="spec"><b>02</b><span>HDPE<br><small>${L("HIGH-DENSITY POLYETHYLENE", "بولي إيثيلين عالي الكثافة")}</small></span>${motionBtn()}</div></div></div>
<section id="scan" class="pale"><div class="label">01 &nbsp; / &nbsp; ${L("VALUE SCAN • SYNTHETIC EXAMPLE", "تحليل القيمة • مثال افتراضي")}</div><h2>${L("Is sorting worth <em>the cost?</em>", "هل يستحق الفرز <em>تكلفته؟</em>")}</h2><p>${L("20 tonnes of HDPE offcuts in Riyadh. Change the freight quote to see when the better option changes.", "٢٠ طنًا من بقايا البولي إيثيلين في الرياض. غيّر سعر النقل لتعرف متى يتغيّر الخيار الأفضل.")}</p>
${interactive(false)}<div class="actions">${btn("report", L("View sample report", "عرض تقرير المثال") + I("up"), "dark")}${btn("new", L("Create a scenario", "أنشئ سيناريو") + I("arrow"), "link")}</div></section>
<section id="method"><div class="scene"></div><div class="how"><div class="label">02 &nbsp; / &nbsp; ${L("HOW IT WORKS", "كيف يعمل")}</div><h2>${L("One lot.<br>Three <em>routes.</em>", "دفعة واحدة.<br>ثلاثة <em>خيارات.</em>")}</h2>
${[
  [
    L("Keep your collector", "الاستمرار مع المشتري الحالي"),
    L(
      "Start with what you take home today, net of all costs.",
      "ابدأ بصافي عائدك الحالي بعد كل التكاليف.",
    ),
  ],
  [
    L("Sell directly", "البيع المباشر"),
    L(
      "Compare an alternative net offer for the same quantity.",
      "قارن صافي عرض بديل للكمية نفسها.",
    ),
  ],
  [
    L("Sort first", "الفرز أولاً"),
    L(
      "Price the accepted tonnes, then subtract sorting, rejected material costs and freight.",
      "احسب قيمة الأطنان المقبولة ثم اطرح تكاليف الفرز والمرفوضات والنقل.",
    ),
  ],
]
  .map(
    ([k, v], i) =>
      `<article><small>0${i + 1}</small><div><strong>${k}</strong><p>${v}</p></div></article>`,
  )
  .join("")}</div></section>
<section id="faq" class="pale"><div class="label">03 &nbsp; / &nbsp; FAQ</div><h2>${L("The <em>details.</em>", "<em>التفاصيل.</em>")}</h2>
${[
  [
    L("Does CRR find a buyer?", "هل يجد النظام مشتريًا؟"),
    L(
      "Value Scan compares terms you supply. It does not verify a buyer or arrange a sale.",
      "يقارن التحليل الشروط التي تقدمها دون توثيق مشترٍ أو ترتيب عملية بيع.",
    ),
  ],
  [
    L("What if a quote is missing?", "ماذا لو كان العرض ناقصًا؟"),
    L(
      "If freight or accepted capacity is unknown, we exclude sorting and show what to check. Zero is a valid explicit cost.",
      "عند غياب تكلفة النقل أو القدرة الاستيعابية نستبعد الفرز. الصفر تكلفة صالحة إذا أُدخل صراحةً.",
    ),
  ],
  [
    L("Are these market prices?", "هل هذه أسعار السوق؟"),
    L(
      "All figures here are fictional. They illustrate a decision and cannot establish real savings.",
      "جميع الأرقام هنا افتراضية للتوضيح ولا تثبت تحقيق وفر فعلي.",
    ),
  ],
  [
    L("Can I share my results?", "هل يمكنني مشاركة النتائج؟"),
    L(
      "Open the report and use browser print to save a PDF. This preview stores scans in memory until reload.",
      "افتح التقرير واستخدم الطباعة لحفظ ملف PDF. تُحفظ النتائج مؤقتًا حتى إعادة تحميل الصفحة.",
    ),
  ],
]
  .map(
    ([q, a]) =>
      `<details><summary>${q}${I("plus")}</summary><p>${a}</p></details>`,
  )
  .join("")}
</section>${footer()}`;
}
function motionBtn() {
  return btn(
    "motion",
    I(reduce ? "play" : "pause") +
      '<span class="sr">' +
      L(reduce ? "Resume motion" : "Pause motion", reduce ? "تشغيل" : "إيقاف") +
      "</span>",
    "round",
  );
}
function names() {
  return ar
    ? ["الحالي", "مباشر", "بعد الفرز"]
    : ["Current", "Direct sale", "Sorted sale"];
}
function reason(code) {
  return {
    grade: L("Grade rejected", "الدرجة مرفوضة"),
    expired: L("Quote expired", "انتهت صلاحية العرض"),
    yield: L("Zero yield", "لا إنتاج"),
    unknown: L("Capacity unknown", "السعة مجهولة"),
    capacity: L("Insufficient capacity", "السعة غير كافية"),
    freight: L("Freight unknown", "تكلفة النقل مجهولة"),
  }[code];
}
function title(d) {
  let text = d.winners.map((i) => names()[i]).join(" + ");
  return d.winners.length > 1
    ? L("Tie · ", "تعادل · ") + text
    : [
        L("Keep current", "احتفظ بالوضع الحالي"),
        L("Direct sale leads", "البيع المباشر أفضل"),
        L("Sorted sale leads", "الفرز أفضل"),
      ][d.winners[0]];
}
function bars(d) {
  let lo = Math.min(0, ...d.values),
    hi = Math.max(0, ...d.values),
    span = hi - lo || 1;
  return d.values
    .map(
      (v, i) =>
        `<div class="bar ${d.winners.includes(i) ? "win" : ""}"><div>${names()[i]}<strong>${v === null ? reason(d.reason) : money(v)}</strong></div><div class="track"><u style="left:${(100 * (Math.min(v, 0) - lo)) / span}%;width:${(100 * Math.abs(v)) / span}%"></u></div></div>`,
    )
    .join("");
}
function interactive(work) {
  let max = Math.max(4000, lot.freight || 0, original.freight || 0);
  return `<div class="calc"><div class="chart"><div class="label">${L("MONTHLY NET PROCEEDS", "صافي العائد الشهري")}</div><h3 id="winner" aria-live="polite"></h3><div id="bars"></div><div id="gain"></div></div>
<div class="controls"><label for="fee">${L("Freight per lot · SAR", "النقل لكل دفعة · ر.س")}</label><input aria-label="Freight SAR" id="fee" type="number" required min="0" max="10000000" step="0.001" value="${lot.freight}"><input id="slider" type="range" aria-label="${L("Freight per lot", "النقل لكل دفعة")}" min="0" max="${max}" step="1" value="${lot.freight}">
<div class="presets">${work ? btn("restore", L("Reset scenario", "إعادة الضبط")) : [1800, 2600, 2700].map((n) => btn("p" + n, F(n))).join("")}</div>
<label class="check"><input id="none" type="checkbox" ${lot.noFreight ? "checked" : ""}>${L("Freight unknown", "تكلفة النقل مجهولة")}</label><p id="switch"></p></div></div>`;
}
function hint(d) {
  return d.reason
    ? reason(d.reason) +
        " · " +
        L(
          "Sorting excluded. Confirm terms before comparing.",
          "الفرز مستبعد. تحقق من الشروط أولاً.",
        )
    : d.threshold < 0
      ? L(
          "Sorting falls behind even with free freight.",
          "الفرز أقل ربحًا حتى مع النقل المجاني.",
        )
      : L(
          "Sorting ties the best alternative at ",
          "يتعادل الفرز مع أفضل بديل عند ",
        ) +
        money(d.threshold) +
        L(
          " freight. Above that, sorting falls behind.",
          " للنقل. بعد ذلك يكون الفرز أقل ربحًا.",
        );
}
function refresh() {
  const d = compare(lot);
  $("#winner").textContent = title(d);
  if (!$("#bars .bar")) $("#bars").innerHTML = bars(d);
  else {
    let div = document.createElement("div");
    div.innerHTML = bars(d);
    [...$("#bars").children].forEach((b, i) => {
      let a = div.children[i];
      b.className = a.className;
      b.querySelector("strong").innerHTML = a.querySelector("strong").innerHTML;
      b.querySelector("u").style.cssText = a.querySelector("u").style.cssText;
    });
  }
  $("#gain").innerHTML =
    L("Gain over current", "الزيادة عن الحالي") +
    "<b>" +
    money(d.gain) +
    "</b>";
  $("#switch").innerHTML = hint(d);
  $("#slider").disabled = $("#none").checked = !!lot.noFreight;
}
function loadCalc() {
  const fee = $("#fee"),
    slider = $("#slider");
  fee.disabled = !!lot.noFreight;
  function apply(v, unknown) {
    delete lot.date;
    fee.disabled = !!unknown;
    lot.noFreight = unknown;
    lot.freight = v;
    fee.value = v;
    slider.max = Math.max(+slider.max, +v);
    slider.value = v;
    refresh();
  }
  slider.oninput = () => apply(+slider.value, false);
  fee.oninput = () => {
    delete lot.date;
    let valid = fee.value !== "" && fee.validity.valid;
    lot.noFreight = !valid;
    if (valid) {
      lot.freight = +fee.value;
      slider.max = Math.max(+slider.max, lot.freight);
      slider.value = lot.freight;
    }
    refresh();
    fee.disabled = false;
    $("#none").checked = false;
    slider.disabled = false;
    if (!valid)
      $("#switch").textContent = L(
        "Enter a valid non-negative quote or mark it unknown.",
        "أدخل قيمة صالحة أو اختر مجهول.",
      );
  };
  $("#none").onchange = (e) => apply(lot.freight, e.target.checked);
  document
    .querySelectorAll(".presets button")
    .forEach(
      (b) =>
        (b.onclick = () =>
          b.dataset.do === "restore"
            ? apply(original.freight, original.noFreight)
            : apply(+b.dataset.do.slice(1), false)),
    );
  refresh();
}
function work() {
  return `<div class="label">${L("WORKSPACE / LOCAL SESSION", "مساحة العمل / جلسة محلية")}</div><h2>${L("Your <em>scans.</em>", "<em>تحليلاتك.</em>")}</h2><p>${L("Use fictional figures only. Saved comparisons clear when you reload this page.", "استخدم أرقامًا افتراضية فقط. تُمسح النتائج عند إعادة تحميل الصفحة.")}</p>
<div class="actions">${btn("new", L("New comparison", "مقارنة جديدة") + I("plus"), "dark")}${btn("sample", L("Try the 20-tonne example", "جرّب مثال ٢٠ طنًا") + I("arrow"), "link")}</div>
<div class="history">${historyList.length ? historyList.map((x, i) => btn("open" + i, `<b>#${historyList.length - i} · HDPE / ${F(x.t)} t</b> <span>${title(compare(x))}</span><strong>${money(compare(x).best)}</strong>${I("up")}`)).join("") : `<p>${L("Your first saved comparison will appear here.", "ستظهر مقارنتك المحفوظة الأولى هنا.")}</p>`}</div>`;
}
function form() {
  let inputs = [
    ["t", "Input tonnes", "الكمية بالطن"],
    ["base", "Current net / input t", "الصافي الحالي لكل طن مدخل"],
    ["direct", "Direct net / input t", "الصافي المباشر لكل طن مدخل"],
    ["price", "Sorted price / accepted t", "سعر الطن المقبول بعد الفرز"],
    ["yield", "Accepted yield %", "نسبة القبول ٪"],
    ["cap", "Capacity · accepted t", "السعة بالأطنان المقبولة"],
    ["sort", "Sorting cost / input t", "تكلفة فرز الطن المدخل"],
    ["residue", "Disposal / rejected t", "تكلفة التخلص لكل طن مرفوض"],
    ["freight", "Freight / lot", "النقل لكل دفعة"],
  ];
  return `<div class="label">RIYADH &nbsp;/&nbsp; HDPE &nbsp;/&nbsp; SAR</div><h2>${L("Compare a <em>lot.</em>", "قارن <em>دفعة.</em>")}</h2><p>${L("One monthly lot of clean offcuts. Enter synthetic terms in SAR. Current and direct prices include all costs.", "دفعة شهرية من البقايا النظيفة. أدخل أرقامًا افتراضية بالريال. الأسعار الحالية والمباشرة تشمل التكاليف.")}</p>
<form id="details">${inputs.map(([k, en, aa], i) => `${i === 0 || i === 3 ? "<h3>" + (i ? L("Sorting offer", "عرض الفرز") : L("Existing and direct offers", "العرض الحالي والمباشر")) + "</h3>" : ""}<label>${L(en, aa)}<input type="number" name="${k}" required step="0.001" max="${k === "yield" ? 100 : 10000000}" min="${k === "t" ? 0.001 : i === 1 || i === 2 ? -10000000 : 0}" value="${lot[k] ?? ""}"></label>`).join("")}
<div class="checks">${[
    ["noFreight", "Freight unknown", "النقل مجهول"],
    ["noCap", "Capacity unknown", "السعة مجهولة"],
    ["rejected", "Grade rejected", "الدرجة مرفوضة"],
    ["expired", "Sorted quote expired", "انتهت صلاحية عرض الفرز"],
  ]
    .map(
      ([k, e, a]) =>
        `<label class="check"><input type="checkbox" name="${k}" ${lot[k] ? "checked" : ""}>${L(e, a)}</label>`,
    )
    .join("")}</div>
<div class="actions"><button type="submit" class="dark">${L("Compare options", "قارن الخيارات")}${I("arrow")}</button>${btn("fill", L("Use example", "استخدم المثال"), "link")}</div></form>`;
}
function readForm() {
  const f = $("#details");
  for (let el of f.elements)
    if (el.name)
      lot[el.name] =
        el.type === "checkbox" ? el.checked : el.value === "" ? "" : +el.value;
}
function results() {
  return `<div class="label">${L("SCENARIO / SYNTHETIC", "سيناريو / افتراضي")} · HDPE · ${F(lot.t)} t</div><h2>${L("Test your <em>options.</em>", "اختبر <em>الخيارات.</em>")}</h2><p>${L("Adjust freight to test a new scenario. Saved comparisons stay unchanged.", "غيّر تكاليف النقل لاختبار سيناريو جديد. لن تتغير النتائج المحفوظة.")}</p>${interactive(true)}
<div class="actions">${btn("save", L("Save snapshot", "حفظ النتيجة"), "dark")}${btn("report", L("View report", "عرض التقرير") + I("up"), "link")}${btn("edit", L("Edit inputs", "تعديل القيم"), "link")}</div>`;
}
function report() {
  let d = compare(lot);
  return `<div class="paper"><div class="label">CRR &nbsp;/&nbsp; VALUE SCAN &nbsp; · &nbsp; ${L("SYNTHETIC", "افتراضي")} &nbsp; · &nbsp; ${lot.date || new Date().toISOString().slice(0, 10)}</div>
 <h2>${title(d)}</h2><p>HDPE / ${F(lot.t)} t / ${L("Riyadh · Monthly", "الرياض · شهري")}</p>
 <div class="receipt">${names()
   .map(
     (n, i) =>
       `<div>${n}<b>${d.values[i] === null ? reason(d.reason) : money(d.values[i])}</b></div>`,
   )
   .join(
     "",
   )}<div class="total">${L("Monthly gain over current", "الزيادة الشهرية عن الحالي")}<b>${money(d.gain)}</b></div></div>
 <p>${hint(d)}</p><h3>${L("Calculation record", "تفاصيل الحساب")}</h3>
 <p>${L("Net per input tonne · Current / direct", "صافي الطن المدخل · الحالي / المباشر")} &nbsp; ${money(lot.base)} / ${money(lot.direct)}<br>${L("Accepted / capacity", "المقبول / السعة")} &nbsp; ${F(d.accepted)} t (${F(lot.yield)}%) / ${lot.noCap ? "—" : F(lot.cap) + " t"}</p>
 <div class="receipt">${[
   [L("Sorted gross", "إجمالي الفرز") + " @ " + F(lot.price) + "/t", d.gross],
   [L("Less sorting", "تكلفة الفرز") + " @ " + F(lot.sort) + "/t", d.cost],
   [
     L("Less disposal", "تكلفة التخلص") + " @ " + F(lot.residue) + "/t",
     d.residue,
   ],
   [L("Less freight", "تكلفة النقل"), lot.noFreight ? null : lot.freight],
 ]
   .map(([k, v]) => `<div>${k}<b>${v === null ? "—" : money(v)}</b></div>`)
   .join(
     "",
   )}</div><p class="fine">${L("Synthetic inputs only. Confirm grade, quote expiry, capacity, yield, freight and applicable permissions before acting. This estimate does not verify a buyer, authorize a trade or guarantee returns.", "بيانات افتراضية فقط. تحقق من الدرجة والصلاحية والقدرة والعائد والنقل والتصاريح. التقدير لا يؤكد وجود مشترٍ أو يجيز صفقة أو يضمن عائدًا.")}</p></div>
 <div class="actions">${btn("print", L("Print / Save PDF", "طباعة أو حفظ PDF"), "dark")}${btn("return", L("Back to comparison", "العودة للمقارنة"), "link")}</div>`;
}
const content = () => ({
  terms: [
    L("Preview terms", "شروط العرض"),
    L(
      "For internal evaluation with fictional figures only. No accounts, trading, buyer verification, paid services or operational permissions are offered. Confirm inputs independently.",
      "للتقييم الداخلي بأرقام افتراضية فقط. لا حسابات أو تداول أو توثيق مشترين أو خدمات مدفوعة أو تصاريح تشغيل. تحقق من المدخلات بشكل مستقل.",
    ),
    L(
      "Draft only. Operator, jurisdiction, liability and service terms need legal approval before release.",
      "مسودة فقط. يلزم اعتماد قانوني لبيانات المشغّل والاختصاص والمسؤولية وشروط الخدمة قبل الإطلاق.",
    ),
  ],
  privacy: [
    L("Privacy in this preview", "الخصوصية في العرض"),
    L(
      "Use invented inputs only. Comparisons stay in this tab’s memory until reload. The demo does not send inputs to a server, use tracking cookies or run analytics. Exported PDFs stay wherever you save them.",
      "استخدم بيانات افتراضية. تبقى المقارنات في ذاكرة التبويب حتى إعادة التحميل. لا تُرسل المدخلات إلى خادم ولا نستخدم ملفات تتبع أو تحليلات. تبقى ملفات PDF حيث تحفظها.",
    ),
    L(
      "Production data handling and privacy notices require review.",
      "تحتاج معالجة البيانات وإشعارات الخصوصية إلى مراجعة قبل الإطلاق.",
    ),
  ],
  access: [
    L("Accessibility", "إمكانية الوصول"),
    L(
      "Use Tab and Enter for navigation and arrow keys for the freight control. Enter the amount directly for precision. The tour is silent and captioned.",
      "استخدم Tab وEnter للتنقل والأسهم لتعديل سعر النقل أو اكتب المبلغ مباشرة. الجولة صامتة ومصحوبة بنص.",
    ),
  ],
  sources: [
    L("Methodology", "المنهجية"),
    L(
      "Current and direct net = tonnes × net price. Sorted net = accepted tonnes × price, less sorting on input tonnes, disposal on rejected tonnes and freight. Accepted tonnes = input × yield.",
      "الصافي الحالي والمباشر = الأطنان × صافي السعر. صافي الفرز = الكمية المقبولة × السعر ناقص تكاليف الفرز والتخلص والنقل. المقبول = المدخل × نسبة القبول.",
    ),
    L(
      "The whole lot must fit. Missing freight or capacity, rejection, expiry and zero yield exclude sorting. Estimates use synthetic terms, no outside prices. Displayed amounts round to three decimals.",
      "يجب استيعاب الدفعة بالكامل. غياب السعة أو النقل والرفض وانتهاء العرض أو انعدام العائد تستبعد الفرز. الأسعار افتراضية وتُقرّب إلى ثلاث منازل.",
    ),
  ],
  guide: [
    L("A quick walkaround", "جولة سريعة"),
    L(
      "1. Enter your monthly tonnes and current net. 2. Add the direct and sorted terms. 3. Change freight in the comparison, save a snapshot and open its report.",
      "١. أدخل الكمية والصافي الحالي. ٢. أضف العرض المباشر وعرض الفرز. ٣. غيّر تكلفة النقل واحفظ النتيجة وافتح التقرير.",
    ),
  ],
});
function tour() {
  const data = [
    [
      "Your current route",
      "مسارك الحالي",
      "20 t × 700 SAR",
      "Your collector pays a net SAR 14,000 each month.",
      "تحصل على ١٤ ألف ريال شهريًا.",
    ],
    [
      "Two more offers",
      "عرضان إضافيان",
      "18 t × 1,100 SAR",
      "Direct sale nets SAR 15,200. At 90% yield, sorting nets SAR 16,000 after SAR 2,000 processing and SAR 1,800 freight.",
      "البيع المباشر يحقق ١٥٬٢٠٠ ريال. الفرز يحقق ١٦ ألفًا بعد المعالجة والنقل.",
    ],
    [
      "The tipping point",
      "نقطة التعادل",
      "2,600 SAR",
      "At this freight price both alternatives net SAR 15,200.",
      "عند هذا السعر يتعادل الخياران عند ١٥٬٢٠٠ ريال.",
    ],
    [
      "The winner changes",
      "تغيّر الخيار الأفضل",
      "2,700 SAR",
      "Add SAR 100 to freight and direct sale takes the lead.",
      "أضف ١٠٠ ريال إلى الشحن فيتصدر البيع المباشر.",
    ],
    [
      "A missing quote",
      "عرض ناقص",
      "— SAR",
      "Unknown freight excludes sorting. Confirm the quote before deciding.",
      "غياب تكلفة النقل يستبعد الفرز. تأكد من العرض قبل أن تقرر.",
    ],
    [
      "Review the decision",
      "راجع القرار",
      "+1,200 SAR",
      "Direct sale beats current by SAR 1,200 a month. Try changing the numbers yourself.",
      "يتجاوز البيع المباشر الوضع الحالي بمقدار ١٬٢٠٠ ريال شهريًا. جرّب تغيير الأرقام بنفسك.",
    ],
  ];
  const d = data[step];
  modal.innerHTML =
    closeButton() +
    `<div class="film ${playing ? "" : "paused"}" style="--pos:${step * 18}%"><div class="label">0${step + 1} / 06 · ${L("SYNTHETIC TOUR", "جولة افتراضية")}</div><h3>${d[+ar]}</h3><bdi>${d[2]}</bdi><p>${d[3 + +ar]}</p></div><div class="scrub"><progress max="60" value="${elapsed}"></progress><div class="actions">${btn("prev", I("back") + '<span class="sr">Back</span>', "round")}${btn("toggle", playing ? L("Pause", "إيقاف") : L("Play", "تشغيل"), "solid")}${btn("next", step < 5 ? L("Next", "التالي") : L("Explore", "استكشف"), "link")}${btn("again", L("Restart", "إعادة"), "link")}</div></div>`;
}
function closeButton() {
  return btn(
    "close",
    I("close") + '<span class="sr">Close</span>',
    "round close",
  );
}
function startTour() {
  playing = !reduce;
  step = elapsed = 0;
  tour();
  modal.showModal();
  timer = setInterval(() => {
    if (!playing || document.hidden) return;
    elapsed++;
    if (elapsed >= 60) {
      playing = false;
      elapsed = 60;
      tour();
    } else if (Math.floor(elapsed / 10) !== step) {
      step++;
      tour();
    } else $("progress").value = elapsed;
  }, 1000);
}
modal.onclose = () => clearInterval(timer);
function show(s) {
  scatterTime = -5000;
  cancelAnimationFrame(anim);
  screenName = s;
  document.documentElement.dir = ar ? "rtl" : "ltr";
  document.documentElement.lang = ar ? "ar" : "en";
  document.body.className = (reduce ? "still " : "") + s;
  app.innerHTML =
    s === "home"
      ? home()
      : header(true) +
        '<main class="pale">' +
        { work, form, results, report }[s]() +
        "</main>" +
        footer();
  if ($("#fee")) loadCalc();
  if (s === "home") orbit();
  if (s === "form") {
    const f = $("#details"),
      update = () => {
        for (let [a, b] of [
          ["cap", "noCap"],
          ["freight", "noFreight"],
        ])
          f.elements[a].disabled = f.elements[b].checked;
      };
    update();
    f.onchange = update;
    f.onsubmit = (e) => {
      e.preventDefault();
      readForm();
      original = { ...lot };
      show("results");
    };
  }
  scrollTo(0, 0);
  const heading = $("h1,h2");
  if (heading) {
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
  }
}
function go(id) {
  if (screenName !== "home") {
    lot = { ...sample };
    show("home");
  }
  $("#" + id).scrollIntoView({ behavior: reduce ? "instant" : "smooth" });
}
document.addEventListener("click", (e) => {
  let b = e.target.closest("[data-do]");
  if (!b) return;
  e.preventDefault();
  let a = b.dataset.do;
  if (
    ["save", "report"].includes(a) &&
    $("#fee") &&
    !$("#fee").reportValidity()
  )
    return;
  $("#nav")?.classList.toggle(
    "expanded",
    a === "menu" && !$("#nav").classList.contains("expanded"),
  );
  if (a === "menu") return;
  if (a === "lang") {
    if (screenName === "form") readForm();
    ar = !ar;
    show(screenName);
    return;
  }
  if (a === "motion") {
    reduce = !reduce;
    $("#rock")
      ?.getAnimations()
      .forEach((t) => t.finish());
    document.body.classList.toggle("still", reduce);
    cancelAnimationFrame(anim);
    if ($("canvas")) orbit();
    document
      .querySelectorAll("[data-do=motion]")
      .forEach((el) => (el.outerHTML = motionBtn()));
    return;
  }
  if (a === "scatter") {
    scatterTime = performance.now();
    const el = $("#rock");
    el.getAnimations().forEach((a) => a.finish());
    el.animate(
      [
        { opacity: 1 },
        { opacity: 0.04, offset: 0.22 },
        { opacity: 0.03, offset: 0.44 },
        { opacity: 1 },
      ],
      { duration: 1900, easing: "ease-in-out" },
    );
    return;
  }
  if (a === "tour") return startTour();
  if (a === "close") return modal.close();
  if (["next", "prev", "again", "toggle"].includes(a)) {
    if (a === "next" && step === 5) {
      modal.close();
      lot = { ...sample, freight: 2700 };
      show("home");
      go("scan");
      return;
    }
    if (a === "toggle") {
      if (elapsed === 60) step = elapsed = 0;
      playing = !playing;
    } else {
      step = a === "again" ? 0 : Math.max(0, step + (a === "next" ? 1 : -1));
      elapsed = step * 10;
    }
    tour();
    modal.querySelector('[data-do="' + a + '"]').focus();
    return;
  }
  if (content()[a]) {
    let [t, ...ps] = content()[a];
    modal.innerHTML =
      closeButton() +
      '<div class="copy"><h3>' +
      t +
      "</h3>" +
      ps.map((p) => "<p>" + p + "</p>").join("") +
      (a === "access"
        ? motionBtn()
        : a === "guide"
          ? btn("demo", L("Open example", "افتح المثال"), "solid")
          : "") +
      "</div>";
    modal.showModal();
    return;
  }
  if (["scan", "method", "faq"].includes(a)) return go(a);
  if (a === "home") {
    lot = { ...sample };
    return show("home");
  }
  if (a === "work") return show("work");
  if (a === "new" || a === "fill") {
    lot = a === "new" ? {} : { ...sample };
    return show("form");
  }
  if (a === "edit") {
    delete lot.date;
    return show("form");
  }
  if (a === "demo" || a === "sample" || a.startsWith("open")) {
    modal.close();
    lot = a.startsWith("open")
      ? { ...historyList[+a.slice(4)] }
      : { ...sample };
    original = { ...lot };
    return show("results");
  }
  if (a === "report") {
    fromHistory = screenName !== "home";
    return show("report");
  }
  if (a === "return") {
    show(fromHistory ? "results" : "home");
    if (!fromHistory) $("#scan").scrollIntoView();
    return;
  }
  if (a === "print") return print();
  if (a === "save") {
    historyList.unshift({
      ...lot,
      date: new Date().toISOString().slice(0, 10),
    });
    return show("work");
  }
});
function orbit() {
  const cv = $("canvas"),
    ctx = cv.getContext("2d"),
    rock = $("#rock"),
    start = performance.now();
  let w = 0,
    h = 0,
    mx = 0,
    my = 0,
    x = 0,
    y = 0;
  function size() {
    w = cv.clientWidth;
    h = cv.clientHeight;
    cv.width = w * 1.5;
    cv.height = h * 1.5;
    ctx.setTransform(1.5, 0, 0, 1.5, 0, 0);
  }
  size();
  if (reduce) {
    rock.style.transform = "";
    return;
  }
  const dots = Array.from({ length: 730 }, () => [
    Math.random() * 6.28,
    Math.random(),
    Math.random(),
    Math.random() * 2 - 1,
  ]);
  $(".hero").onpointermove = (e) => {
    mx = e.clientX / innerWidth - 0.65;
    my = e.clientY / innerHeight - 0.5;
  };
  function draw(ts) {
    if (w !== cv.clientWidth) size();
    const t = (ts - start) / 1000;
    if (scrollY < h * 1.8 && !document.hidden) {
      x += (mx - x) * 0.04;
      y += (my - y) * 0.04;
      rock.style.transform =
        "translate3d(" +
        x * 22 +
        "px," +
        (y * 19 + Math.sin(t * 0.65) * 5) +
        "px,0) rotate(" +
        Math.sin(t * 0.43) * 1.2 +
        "deg)";
      ctx.clearRect(0, 0, w, h);
      const spread = Math.sin(
        Math.PI * Math.min(1, Math.max(0, (ts - scatterTime) / 1900)),
      );
      for (const [u, r, s, g] of dots) {
        if (r < 0.69 && spread < 0.001 && t > 1.9) continue;
        const p = u + t * (0.06 + r * 0.12),
          fade = Math.max(0, 1 - t / (1.1 + r)),
          k = 1 + g * 0.29 + fade * fade * 1.4 + spread * (s * 1.9 - 1),
          a = Math.cos(p) * w * 0.34 * k,
          b = Math.sin(p) * h * 0.234 * k,
          c = Math.cos(t * 1.8 + u * 24),
          l =
            ((0.65 + Math.pow(s, 5) * 5) * (1 + fade * 6 + spread * 7) * w) /
            930;
        ctx.save();
        ctx.translate(
          w * 0.51 + a * 0.89 + b * 0.46 + x * 45 * r,
          h * 0.5 - a * 0.46 + b * 0.89 + y * 35 * r,
        );
        ctx.rotate(p + g + t * 0.35 + spread * g * 4);
        ctx.fillStyle = r > 0.65 ? "#dcff78" : r > 0.4 ? "#81fff0" : "#1db286";
        ctx.globalAlpha = 0.2 + 0.58 * Math.abs(c);
        ctx.beginPath();
        ctx.moveTo(-l * 1.5, 0);
        ctx.lineTo(0.3 * l, -c * l);
        ctx.lineTo(l * 1.3, l * 0.3);
        ctx.lineTo(0, l * 0.45);
        ctx.fill();
        if (l > 5) {
          ctx.beginPath();
          ctx.moveTo(-l * 1.5, 0);
          ctx.lineTo(0.3 * l, -c * l);
          ctx.lineTo(0.4 * l, 0);
          ctx.fillStyle = "#edffbf";
          ctx.globalAlpha *= 0.65;
          ctx.fill();
        }
        ctx.restore();
      }
    }
    anim = requestAnimationFrame(draw);
  }
  anim = requestAnimationFrame(draw);
}
show("home");

/* ============================================================================
   CRR Workspace integration layer (appended; the supplied UI above is intact).
   Active only when window.CRR_SERVER_MODE is true. The landing, tour, FAQ and
   the example comparison keep using the bundled local synthetic engine. The
   Workspace screens (work/form/results/report) are bound to the authoritative
   CRR backend through same-origin cookie-authenticated endpoints. No credential
   is ever read, stored or placed in the URL by this script.
   ========================================================================== */
(function () {
  if (!window.CRR_SERVER_MODE) {
    // Public preview: the Workspace button enters the authenticated route.
    // Everything else in the preview stays self-contained and synthetic.
    document.addEventListener(
      "click",
      function (e) {
        const b = e.target.closest("[data-do='work']");
        if (!b) return;
        e.stopPropagation();
        e.preventDefault();
        window.location.href = "/workspace/value-scan";
      },
      true,
    );
    return;
  }

  const BOOT = window.CRR_BOOTSTRAP || { scans: [] };
  const ORDER = ["current", "direct", "sorted"];
  const _show = show;
  const _compare = compare;
  let serverD = null;
  let currentScan = null;
  let sensTimer = null;
  let sensSeq = 0;
  let sensActive = false;

  const api = (p, opt) =>
    fetch(p, Object.assign({ headers: { Accept: "application/json" } }, opt || {}));

  async function getJson(p) {
    try {
      const r = await api(p);
      if (!r.ok) return null;
      return await r.json();
    } catch (e) {
      return null;
    }
  }

  function notify(msg) {
    const n = document.getElementById("notice");
    if (!n) return;
    n.textContent = msg;
    n.className = "show";
    clearTimeout(n._t);
    n._t = setTimeout(() => (n.className = ""), 5000);
  }

  function codeOf(text) {
    text = String(text || "");
    if (/grade/i.test(text)) return "grade";
    if (/expired/i.test(text)) return "expired";
    if (/yield/i.test(text)) return "yield";
    if (/capacity is unknown/i.test(text)) return "unknown";
    if (/capacity/i.test(text)) return "capacity";
    if (/freight/i.test(text)) return "freight";
    return "";
  }

  function mapResult(s) {
    const opts = {};
    (s.options || []).forEach((o) => (opts[o.route] = o));
    const values = ORDER.map((r) =>
      opts[r] && opts[r].net !== null && opts[r].net !== undefined ? Number(opts[r].net) : null,
    );
    const winners = ORDER.map((r, i) => (s.winners.includes(r) ? i : -1)).filter((i) => i >= 0);
    const ex = (s.options || []).find((o) => o.status === "EXCLUDED");
    const det = (opts["sorted"] && opts["sorted"].details) || {};
    const sp = (s.switch_points && s.switch_points.freight_per_lot) || null;
    return {
      values,
      winners,
      gain: Number(s.uplift),
      best: Number(s.best_net),
      reason: ex ? codeOf(ex.reason) : "",
      excludedReason: ex ? ex.reason : "",
      threshold: sp ? Number(sp.ties_best_alternative_at) : 0,
      accepted: det.accepted_tonnes ? Number(det.accepted_tonnes) : 0,
      gross: det.gross_revenue ? Number(det.gross_revenue) : 0,
      cost: det.less_sorting ? Number(det.less_sorting) : 0,
      residue: det.less_residue ? Number(det.less_residue) : 0,
    };
  }

  function applyScan(scan) {
    currentScan = scan;
    const inp = scan.inputs || {};
    const num = (v) => (v === null || v === undefined || v === "" ? "" : Number(v));
    lot = {
      t: num(inp.monthly_tonnes),
      base: num(inp.baseline_net_per_tonne),
      direct: num(inp.direct_net_per_tonne),
      price: num(inp.sorted_price_per_accepted_tonne),
      yield: num(inp.yield_percent),
      sort: num(inp.sorting_per_input_tonne),
      freight: num(inp.freight_per_lot),
      residue: num(inp.residue_per_rejected_tonne),
      cap: num(inp.capacity_accepted_tonnes),
      noFreight: inp.freight_per_lot === null,
      noCap: inp.capacity_accepted_tonnes === null,
      rejected: inp.grade_accepted === false,
      expired: inp.sorted_quote_valid === false,
      date: (scan.created_at || "").slice(0, 10),
      _lotId: scan.lot_id || "",
    };
    original = Object.assign({}, lot);
    serverD = mapResult(scan.result);
    sensActive = false;
  }

  function toPayload(x) {
    if (!x._lotId) x._lotId = "lot-" + Date.now();
    return {
      monthly_tonnes: String(x.t),
      baseline_net_per_tonne: String(x.base),
      direct_net_per_tonne: x.direct === "" || x.direct === undefined ? null : String(x.direct),
      sorted_price_per_accepted_tonne: String(x.price),
      yield_percent: String(x.yield),
      sorting_per_input_tonne: String(x.sort || 0),
      residue_per_rejected_tonne: String(x.residue || 0),
      freight_per_lot:
        x.noFreight || x.freight === "" || x.freight === undefined ? null : String(x.freight),
      capacity_accepted_tonnes:
        x.noCap || x.cap === "" || x.cap === undefined ? null : String(x.cap),
      grade_accepted: !x.rejected,
      sorted_quote_valid: !x.expired,
      currency: "SAR",
      lot_id: x._lotId,
    };
  }

  async function createScan(src) {
    let res;
    try {
      res = await api("/workspace/value-scan/api/scans", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(toPayload(src)),
      });
    } catch (e) {
      notify(L("Network error - the comparison was not saved.", "خطأ في الشبكة - لم تُحفظ المقارنة."));
      return;
    }
    if (!res.ok) {
      const j = await res.json().catch(() => ({}));
      notify(
        (j.error && j.error.message) ||
          L("Could not save the comparison.", "تعذر حفظ المقارنة."),
      );
      return;
    }
    const scan = await res.json();
    applyScan(scan);
    serverD = mapResult(scan.result);
    historyList.unshift({
      id: scan.id,
      t: scan.t,
      winner: scan.winner,
      uplift: scan.uplift,
      stale: false,
      status: scan.status,
      created_at: scan.created_at,
    });
    show("results");
  }

  // Authoritative result for the results/report screens.
  compare = function (x) {
    if (serverD && (screenName === "results" || screenName === "report") && x === lot)
      return serverD;
    return _compare(x);
  };

  // Prefer the server's own exclusion reason when it has no short code.
  const _reason = reason;
  reason = function (code) {
    return _reason(code) || (serverD && serverD.excludedReason) || L("Excluded", "مستبعد");
  };
  const _hint = hint;
  hint = function (d) {
    if (d && d.excludedReason)
      return (
        d.excludedReason +
        " · " +
        L("Sorting excluded. Confirm terms before comparing.", "الفرز مستبعد. تحقق من الشروط أولاً.")
      );
    return _hint(d);
  };

  // Saved-scans list backed by the server.
  work = function () {
    return (
      '<div class="label">' +
      L("WORKSPACE / SAVED SCANS", "مساحة العمل / التحليلات المحفوظة") +
      "</div><h2>" +
      L("Your <em>scans.</em>", "<em>تحليلاتك.</em>") +
      "</h2><p>" +
      L(
        "Saved comparisons are persisted for your tenant and reopen after reload.",
        "تُحفظ المقارنات لمستأجرك ويمكن إعادة فتحها بعد التحديث.",
      ) +
      '</p><div class="actions">' +
      btn("new", L("New comparison", "مقارنة جديدة") + I("plus"), "dark") +
      btn("sample", L("Try the 20-tonne example", "جرّب مثال ٢٠ طنًا") + I("arrow"), "link") +
      '</div><div class="history">' +
      (historyList.length
        ? historyList
            .map((x, i) =>
              btn(
                "open" + i,
                "<b>#" +
                  (historyList.length - i) +
                  " · HDPE / " +
                  F(x.t) +
                  " t</b> <span>" +
                  (x.stale ? L("Superseded", "مستبدل") : x.winner) +
                  "</span><strong>" +
                  money(x.uplift) +
                  "</strong>" +
                  I("up"),
              ),
            )
            .join("")
        : "<p>" +
          L(
            "Your first saved comparison will appear here.",
            "ستظهر مقارنتك المحفوظة الأولى هنا.",
          ) +
          "</p>") +
      "</div>"
    );
  };

  // Post-render wiring + sensitive-screen data.
  show = function (s) {
    _show(s);
    if (s === "form") {
      const f = document.getElementById("details");
      if (f)
        f.onsubmit = function (e) {
          e.preventDefault();
          readForm();
          createScan(lot);
        };
    }
    if (s === "results") {
      if (serverD) refresh();
      wireControls();
    }
  };

  function wireControls() {
    const fee = document.getElementById("fee");
    const slider = document.getElementById("slider");
    const none = document.getElementById("none");
    if (!fee || !slider || !currentScan) return;
    function sens(freight, unknown, yieldPct) {
      clearTimeout(sensTimer);
      sensTimer = setTimeout(async function () {
        const seq = ++sensSeq;
        const q = new URLSearchParams();
        q.set("freight_per_lot", unknown || freight === "" ? "none" : String(freight));
        q.set("yield_percent", String(yieldPct));
        const j = await getJson(
          "/workspace/value-scan/api/scans/" +
            encodeURIComponent(currentScan.id) +
            "/sensitivity?" +
            q.toString(),
        );
        if (!j || seq !== sensSeq) return; // out-of-order response dropped
        serverD = mapResult(j.result);
        sensActive = true;
        refresh();
      }, 320);
    }
    slider.oninput = function () {
      fee.value = slider.value;
      lot.freight = +slider.value;
      lot.noFreight = false;
      sens(+slider.value, false, lot.yield);
    };
    fee.oninput = function () {
      const valid = fee.value !== "" && fee.validity.valid;
      lot.noFreight = !valid;
      if (valid) {
        lot.freight = +fee.value;
        slider.value = fee.value;
      }
      sens(fee.value, !valid, lot.yield);
    };
    none.onchange = function (e) {
      const unknown = e.target.checked;
      lot.noFreight = unknown;
      fee.disabled = unknown;
      slider.disabled = unknown;
      sens(lot.freight, unknown, lot.yield);
    };
  }

  // Intercept the actions that must reach the server, before the original handler.
  document.addEventListener(
    "click",
    function (e) {
      const b = e.target.closest("[data-do]");
      if (!b) return;
      const a = b.dataset.do;
      const serverAction =
        a.indexOf("open") === 0 || a === "sample" || a === "save" || a === "report";
      if (!serverAction) return;
      e.stopPropagation();
      e.preventDefault();
      if (a.indexOf("open") === 0) {
        const entry = historyList[+a.slice(4)];
        if (!entry) return;
        getJson("/workspace/value-scan/api/scans/" + encodeURIComponent(entry.id)).then(
          function (scan) {
            if (!scan) return notify(L("Could not open the scan.", "تعذر فتح التحليل."));
            applyScan(scan);
            show("results");
          },
        );
      } else if (a === "sample") {
        createScan(Object.assign({}, sample, { _lotId: "sample-" + Date.now() }));
      } else if (a === "save") {
        show("work");
      } else if (a === "report") {
        // Print only the authorized SAVED snapshot: re-apply it, discarding
        // any unsaved slider recomputation.
        if (currentScan) {
          applyScan(currentScan);
          show("report");
        }
      }
    },
    true,
  );

  // History from the server at boot.
  historyList = BOOT.scans.map(function (s) {
    return {
      id: s.id,
      t: s.t,
      winner: s.winner,
      uplift: s.uplift,
      stale: s.stale,
      status: s.status,
      created_at: s.created_at,
    };
  });
})();
