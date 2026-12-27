// Synthetic estimates only. Fixed point: at most 3 input decimals. No live quotes.
function compare(x) {
  const n = (k) => BigInt(Math.round(Number(x[k]) * 1000)),
    t = n("t"),
    a = t * n("yield"),
    r = t * 100000n - a,
    base = t * n("base") * 100000n,
    direct = t * n("direct") * 100000n,
    gross = a * n("price"),
    cost = t * n("sort") * 100000n,
    residue = r * n("residue"),
    pre = gross - cost - residue,
    freight = n("freight") * 100000000n,
    sorted = pre - freight,
    reason = x.rejected
      ? "grade"
      : x.expired
        ? "expired"
        : !a
          ? "yield"
          : x.noCap || x.cap === ""
            ? "unknown"
            : a > n("cap") * 100000n
              ? "capacity"
              : x.noFreight || x.freight === ""
                ? "freight"
                : "",
    raw = [base, direct, reason ? null : sorted],
    best = raw.reduce((m, v) => (v !== null && v > m ? v : m), base),
    cash = (v) => (v === null ? null : Number(v) / 1e11);
  return {
    values: raw.map(cash),
    winners: raw.flatMap((v, i) => (v === best ? [i] : [])),
    gain: cash(best - base),
    best: cash(best),
    reason,
    threshold: cash(pre - (base > direct ? base : direct)),
    accepted: Number(a) / 1e8,
    gross: cash(gross),
    cost: cash(cost),
    residue: cash(residue),
  };
}
if (typeof module !== "undefined") module.exports = compare;
