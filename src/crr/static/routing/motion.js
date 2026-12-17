let stop = null,
  painting,
  keyplate;
function motion() {
  let land = $("#land"),
    art = $("#district"),
    mono = $("#mono"),
    lines = $("#roads"),
    story = $("#story"),
    stage = $(".sticky"),
    copy = $("#chap"),
    intro = $("#intro"),
    pins = $(".pins");
  // Retain two plates across view changes. Below the fold there is no animation loop.
  if (!painting) {
    painting = factoryDrawing();
    painting.id = "district";
    painting.setAttribute("aria-hidden", "true");
    keyplate = mono;
    keyplate.width = painting.width;
    keyplate.height = painting.height;
    keyplate.getContext("2d").drawImage(painting, 0, 0);
  } else {
    mono.replaceWith(keyplate);
    mono = keyplate;
  }
  art.replaceWith(painting);
  art = painting;
  const hues = [ink, sea, leaf],
    ease = (v) => unit(v) ** 2 * (3 - 2 * unit(v));
  // A vehicle follows the actual selected line. Geometry is shared by the routes and animation.
  lines.innerHTML =
    routes
      .map(
        (pts, i) =>
          `<polyline points="${pts.join(" ")}" fill="none" stroke="${hues[i]}" stroke-width="6.8" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1 1"/>`,
      )
      .join("") +
    `<g id="truck" stroke="#1d1c18" stroke-width="1.1"><path d="M-18 2l21-9 15 6-21 10z" stroke="none" fill="#261b1344"/><g transform="translate(0,-4)"><path d="M-18 -2l8 4 23 -10 -8 -4z" fill="#fff"/><path d="M-10 2v7l23-10v-7Z" fill="#45453c"/><path d="M5 -6l8 3 7 -3 -8 -3z" fill="#fff"/><path d="M13 -3v8l7-4v-7z" fill="#403a2f"/><path d="M5 -6v7l8 4v-8z" fill="#fff"/><path d="M6 -5v3l6 3v-3z" fill="#383935"/><path d="M-18 -2v7l8 4v-7z" fill="#eee6d6"/><g fill="#1b1b17"><ellipse cx="-7" cy="8" rx="2" ry="2.6"/><ellipse cx="-2" cy="6" rx="2" ry="2.6"/><ellipse cx="16" cy="4" rx="2" ry="2.6"/></g></g></g>`;
  const paths = [...lines.querySelectorAll("polyline")],
    lens = paths.map((path) => path.getTotalLength()),
    truck = lines.lastElementChild;
  let live = true,
    shown = true,
    last = -100,
    travel = 0,
    previous = -1,
    w = 0,
    h = 0,
    best = 0,
    cam,
    dirty = true;
  function updateData() {
    let m = sample(),
      r = evaluate(m),
      d = catalog[stream];
    best = active === 3 ? r.winners[0] : 0;
    let labels = names();
    pins.innerHTML = [T(d[0]), ...labels]
      .map((label, i) => {
        let hidden = i > 1 && active < 2;
        let sub =
          i === 0
            ? T(d[1])
            : i === 1
              ? T("Current route|المسار الحالي")
              : T(d[3][i - 2][2]);
        let limit = i > 1 && r.values[i - 2] === "capacity";
        if (active === 3 && i !== 0)
          sub = limit
            ? T("Over capacity|فوق السعة")
            : sar(i === 1 ? r.c : r.values[i - 2]);
        if (i === 1 && active === 1) sub = sar(r.c);
        let text =
          i === 0 && active === 0 ? T("Factory surplus|فائض المصنع") : label;
        const tag = i >= 2 ? "button" : "div";
        return (
          "<" +
          tag +
          (i >= 2 ? ' data-k="via' + i + '"' : "") +
          ' class="pin pin' +
          i +
          (active === 3 && r.winners.includes(i - 1) ? " winner" : "") +
          (active === 3 && limit ? " lost" : "") +
          '" ' +
          (hidden ? "hidden" : "") +
          "><strong>" +
          text +
          (i >= 2 ? icon("out") : "") +
          "</strong>" +
          (active === 0 ? "" : "<span>" + sub + "</span>") +
          "</" +
          tag +
          ">"
        );
      })
      .join("");
    paths.forEach((path, i) => {
      let excluded = active === 3 && i > 0 && r.values[i - 1] === "capacity";
      path.setAttribute("stroke", excluded ? "#8a7f70" : hues[i]);
      path.setAttribute(
        "stroke-width",
        active === 3 && r.winners.includes(i) ? 10 : 6.5,
      );
      path.style.opacity = excluded
        ? 0.16
        : active === 3 && !r.winners.includes(i)
          ? 0.45
          : 1;
    });
    if (cam) place();
  }
  function place() {
    let { scale: s, x, y } = cam;
    let points = [
      [368, 260],
      active < 2 ? [183, 599] : [197, 594],
      [938, 133],
      [915, 831],
    ];
    Array.from(pins.children).forEach((pin, i) => {
      if (pin.hidden) return;
      let [u, v] = points[i],
        px = w / 2 + s * (u - x),
        py = h / 2 + s * (v - y);
      let pad = pin.offsetWidth / 2 + 8;
      if (h < 244 && i >= 2) {
        px = ar ? pad + 6 : w - pad - 6;
      }
      if (h < 244 && i === 0 && active >= 2) {
        px = ar ? w - pad - 6 : pad + 6;
      }
      let top = i === 3 ? py + 12 : py - pin.offsetHeight - 30;
      if (i === 1) {
        top = py + 23;
      }
      if (w < 575 && i === 0 && active > 1) top = py - pin.offsetHeight - 10;
      pin.style.left =
        Math.min(w - pad, Math.max(pad, ar ? w - px : px)) + "px";
      pin.style.top =
        Math.min(h - pin.offsetHeight - 7, Math.max(7, top)) + "px";
    });
  }
  function display(next) {
    previous = active = next;
    copy.inert = active === 0;
    intro.inert = active !== 0;
    stage.dataset.beat = active;
    document
      .querySelectorAll(".steps button")
      .forEach((b, i) =>
        b.setAttribute("aria-current", i === active ? "step" : "false"),
      );
    $(".discover").innerHTML =
      T(
        active === 3
          ? "Explore all materials|كل المواد"
          : active === 0
            ? "Scroll to follow the story|مرّر لمتابعة القصة"
            : "Continue|متابعة",
      ) + icon("down");
    if (active !== 0) $(".narrative").innerHTML = chapters(active);
    if (active === 3) {
      $("#tons").oninput = (e) => {
        tonnes = +e.target.value;
        $("#amount").innerHTML = quantities();
        $("#returns").innerHTML = valueRows();
        updateData();
        travel = 0;
        scroll();
      };
    }
    updateData();
  }
  $("#stream").onchange = (ev) => {
    stream = +ev.target.value;
    display(active);
    scroll();
  };
  function resize() {
    w = land.clientWidth;
    h = land.clientHeight;
    dirty = true;
    wake();
  }
  function project() {
    const p =
      unit(
        -story.getBoundingClientRect().top /
          (story.offsetHeight - stage.offsetHeight),
      ) * 3;
    let next = Math.round(p);
    if (previous !== next) {
      display(next);
      travel = 0.36;
    }
    if (
      window.matchMedia("(max-width:760px) and (min-height:501px)").matches ||
      innerWidth <= 580
    ) {
      const avail =
        stage.clientHeight -
        $(".landingFoot").offsetHeight -
        (active ? copy : intro).offsetHeight -
        $("header").offsetHeight;
      land.style.height = Math.max(38, avail - 6) + "px";
    } else land.style.height = "";
    w = land.clientWidth;
    h = land.clientHeight;
    land.classList.toggle("tiny", h < 220);
    let q = reduced ? next : p,
      z = ease((q - 0.18) / 1.49),
      spread = ease((q - 1.07) / 0.86);
    let s0 = Math.min(w / 592, h / 526),
      s1 = Math.min(w / 1080, h / 895);
    let s = s0 + (s1 - s0) * z,
      x = 346 + 269 * z,
      y = 421 + 33 * z;
    if (w < 575) {
      x += 35 * (1 - z);
      if (h < 230 && active > 1) s *= 1.04;
    }
    cam = { scale: s, x, y };
    const tx = w / 2 - (x + 425) * s,
      ty = h / 2 - (y + 165) * s;
    mono.style.transform = art.style.transform =
      "translate(" + tx + "px," + ty + "px) scale(" + s + ")";
    lines.setAttribute(
      "viewBox",
      [x - w / (2 * s), y - h / (2 * s), w / s, h / s].join(" "),
    );
    // Colour spreads from the supplier along the two potential routes.
    art.style.clipPath =
      spread === 1 ? "none" : "circle(" + 980 * spread + "px at 793px 637px)";
    art.style.visibility = spread === 0 ? "hidden" : "visible";
    mono.style.visibility = spread === 1 ? "hidden" : "visible";
    land.style.setProperty("--tone", spread);
    document.querySelector("#story").style.setProperty("--tone", spread);
    let d = Math.abs(q - next);
    let v = 1 - 0.34 * ease((d - 0.36) / 0.14);
    for (const item of [intro, copy]) {
      item.style.opacity = item.inert ? 0 : v;
      item.style.transform = "translateY(" + (next - q) * 19 + "px)";
    }
    pins.style.opacity = 0.37 + 0.63 * v;
    if (active === 2) {
      pins.children[2].style.opacity = unit((q - 1.42) * 4);
      pins.children[3].style.opacity = unit((q - 1.55) * 4);
    } else if (active === 3) {
      pins.children[2].style.opacity = 1;
      pins.children[3].style.opacity = 1;
    }
    paths.forEach((a, i) =>
      a.setAttribute(
        "stroke-dashoffset",
        1 - (i ? ease((q - 1.11 - (i - 1) * 0.21) / 0.57) : 1),
      ),
    );
    place();
  }
  function drive() {
    let idx = active === 2 ? 1 + (Math.floor(travel / 4) % 2) : best;
    const path = paths[idx],
      len = lens[idx],
      progress = reduced ? 0.4 : (travel / (idx === 0 ? 7 : 4)) % 1;
    const part = idx === 0 ? 0.38 : 1,
      dist = len * part * progress;
    const a = path.getPointAtLength(dist),
      z = path.getPointAtLength(dist + 0.4);
    let direction = z.x > a.x ? 1 : -1;
    let reverse = (z.y - a.y) * direction > 0;
    truck.setAttribute(
      "transform",
      "translate(" +
        a.x +
        " " +
        a.y +
        ") scale(" +
        direction * 1.35 +
        " 1.35) rotate(" +
        (reverse ? 44 : 0) +
        ")",
    );
    truck.style.opacity =
      unit(Math.min(progress, 1 - progress) * 13) *
      (idx === 0 ? 1 : 1 - Number(path.getAttribute("stroke-dashoffset")));
  }
  function loop(t) {
    frame = 0;
    if (!live || !shown) return;
    if (dirty || t - last > 31) {
      if (!reduced) travel += Math.min(85, t - last) * 0.001;
      last = t;
      if (dirty) {
        project();
        dirty = false;
      }
      drive();
    }
    if (!reduced) wake();
  }
  function wake() {
    if (!frame && shown && live) frame = requestAnimationFrame(loop);
  }
  function scroll() {
    dirty = true;
    wake();
  }
  const io = new IntersectionObserver(([s]) => {
    shown = s.isIntersecting;
    if (shown) scroll();
  });
  io.observe(stage);
  frame = 0;
  travel = 1.7;
  resize();
  project();
  travel = 1.85;
  drive();
  window.addEventListener("scroll", scroll, { passive: true });
  window.addEventListener("resize", resize);
  stop = () => {
    live = false;
    io.disconnect();
    window.removeEventListener("scroll", scroll);
    window.removeEventListener("resize", resize);
    cancelAnimationFrame(frame);
    frame = 0;
  };
}
