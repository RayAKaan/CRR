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
