// An orthographic industrial drawing. All coordinates are local to the three works.
// Stationary pen strokes are drawn once, separate from vehicles and selection.
const ink = "#201f1a",
  cotton = "#faf8f0",
  brick = "#b44925",
  sea = "#225674",
  leaf = "#475a31",
  gold = "#dd9830";
const stops = [
  [368, 472],
  [937, 263],
  [910, 745],
];
const routes = [
  [
    [299, 548],
    [28, 667],
    [-163, 584],
    [-440, 706],
  ],
  [
    [493, 510],
    [624, 568],
    [815, 484],
    [717, 441],
    [956, 336],
  ],
  [
    [493, 510],
    [624, 568],
    [815, 484],
    [1073, 597],
    [947, 652],
  ],
];
const unit = (n) => Math.max(0, Math.min(1, n));
function factoryDrawing() {
  const base = document.createElement("canvas"),
    g = base.getContext("2d"),
    ratio = innerWidth <= 760 ? 1.05 : 1.55;
  base.width = 1840 * ratio;
  base.height = 1240 * ratio;
  g.scale(ratio, ratio);
  g.translate(425, 165);
  g.lineJoin = "round";
  g.lineCap = "round";
  let seed = 712;
  const ran = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const path = (pts, fill, stroke = ink, w = 0.93) => {
    g.beginPath();
    for (let [x, y] of pts) g.lineTo(x, y);
    if (fill) {
      g.closePath();
      g.fillStyle = fill;
      g.fill();
    }
    if (stroke) {
      g.strokeStyle = stroke;
      g.lineWidth = w;
      g.stroke();
    }
  };
  const pen = (from, to, c = ink, w = 0.75) => path([from, to], null, c, w);
  const oval = (x, y, rx, ry, fill, c = ink, w = 0.83) => {
    g.beginPath();
    g.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    if (fill) {
      g.fillStyle = fill;
      g.fill();
    }
    if (c) {
      g.strokeStyle = c;
      g.lineWidth = w;
      g.stroke();
    }
  };
  const repeat = (n, fn) => {
    for (let i = 0; i < n; i++) fn(i);
  };
  const group = (x, y, k, fn) => {
    g.save();
    g.translate(x, y);
    g.scale(k, k);
    fn();
    g.restore();
  };
  const P = (x, y, z = 0) => [x - y, 0.44 * (x + y) - z];
  const shape = (pts, ...rest) =>
    path(
      pts.map((v) => P(...v)),
      ...rest,
    );
  const ln = (a, b, ...rest) => pen(P(...a), P(...b), ...rest);
  function box(
    x,
    y,
    z,
    w,
    d,
    h,
    light = cotton,
    dark = "#a39982",
    roof = "#fffdf5",
    line = 0.86,
  ) {
    let R = x + w,
      B = y + d,
      T = z + h;
    shape(
      [
        [x, B, z],
        [R, B, z],
        [R, B, T],
        [x, B, T],
      ],
      light,
      ink,
      line,
    );
    shape(
      [
        [R, y, z],
        [R, B, z],
        [R, B, T],
        [R, y, T],
      ],
      dark,
      ink,
      line,
    );
    shape(
      [
        [x, y, T],
        [R, y, T],
        [R, B, T],
        [x, B, T],
      ],
      roof,
      ink,
      line,
    );
  }
  function rails(x, y, z, w, d) {
    let h = 6;
    for (let a = 0; a <= w; a += 6) ln([x + a, y, z], [x + a, y, z + h]);
    for (let a = 0; a <= d; a += 6) ln([x, y + a, z], [x, y + a, z + h]);
    for (let a of [h, h * 0.5]) {
      ln([x, y, z + a], [x + w, y, z + a]);
      ln([x, y, z + a], [x, y + d, z + a]);
    }
  }
  function bld(x, y, w, d, h, col, saw = 0) {
    const R = x + w,
      B = y + d;
    shape(
      [
        [x, y],
        [R, y],
        [R + 18, y - 7],
        [R + 40, B - 17],
        [R, B],
      ],
      "#453c2e44",
      null,
    );
    box(x, y, 0, w, d, h, cotton, col);
    for (let k = 1; k < d; k += 2.6)
      ln([R, y + k, 0], [R, y + k, h], ink, 0.48);
    for (let k = 1; k < h; k += 3) ln([x, B, k], [R, B, k], "#897e6f", 0.34);
    for (let k = 0; k < w; k += 14) ln([x + k, B, 0], [x + k, B, h], ink, 0.48);
    for (let v = h - 7; v >= 15; v -= 13) {
      for (let k = 2; k <= w - 10; k += 14) {
        box(x + k, B, v - 6, 10, 1, 6, ink, ink, cotton, 0.48);
        for (let q = 1; q < 10; q += 3)
          ln(
            [x + k + q, B + 1, v - 5],
            [x + k + q, B + 1, v - 0.4],
            cotton,
            0.5,
          );
        ln([x + k, B + 1, v - 2], [x + k + 10, B + 1, v - 2], cotton, 0.45);
      }
      for (let j = 4; j < d - 8; j += 12)
        shape(
          [
            [R, y + j, v - 7],
            [R, y + j + 8, v - 7],
            [R, y + j + 8, v],
            [R, y + j, v],
          ],
          "#23241f",
        );
    }
    for (let k = 4; k <= w - 17; k += 28) {
      box(x + k, B, 0, 13, 1, 11, ink, ink, col);
      if (k % 3)
        for (let v = 2; v <= 11; v += 1.8)
          ln([x + k, B + 1, v], [x + k + 13, B + 1, v], "#aaa397", 0.62);
      box(x + k - 1, B, 12, 15, 3, 1, cotton, ink, col, 0.55);
    }
    if (saw) {
      let s = w / saw;
      repeat(saw, (i) => {
        let X = x + s * i;
        shape(
          [
            [X, y, h],
            [X + s, y, h + 16],
            [X + s, B, h + 16],
            [X, B, h],
          ],
          "#e9e4d9",
        );
        for (let j = 2; j < d; j += 3)
          ln([X, y + j, h], [X + s, y + j, h + 16], ink, 0.38);
        shape(
          [
            [X, B, h],
            [X + s, B, h + 16],
            [X + s, B, h],
          ],
          cotton,
        );
        shape(
          [
            [X + s, y, h],
            [X + s, y, h + 16],
            [X + s, B, h + 16],
            [X + s, B, h],
          ],
          col,
        );
        for (let j = 0; j <= d; j += 4)
          ln([X + s, y + j, h], [X + s, y + j, h + 16], ink, 0.57);
        ln([X + s, y, h + 4], [X + s, B, h + 4], ink, 0.75);
      });
    } else {
      box(x - 1, y - 1, h, w + 2, d + 2, 2, cotton, ink, "#e7e1d5");
      for (let k = 2; k < w; k += 4)
        ln([x + k, y, h + 2], [x + k, B, h + 2], "#706c60", 0.33);
      repeat(Math.floor(w / 22), (i) => {
        box(x + 6 + i * 21, y + 6, h + 2, 11, 9, 4, cotton, col, ink);
        box(x + 7 + i * 21, y + 7, h + 6, 9, 7, 1, cotton, ink, cotton);
      });
      rails(x, B, h + 2, w, 0);
    }
  }
  function tower(x, y, r, h, col, flue = false) {
    const [cx, cy] = P(x, y);
    group(cx, cy, 1, () => {
      let a = flue ? r * 0.61 : r;
      oval(0, 0, r, r * 0.41, col);
      path(
        [
          [-r, 0],
          [-a, -h],
          [a, -h],
          [r, 0],
        ],
        cotton,
        null,
      );
      for (let j = 0; j < 44; j++) {
        let ang = (j / 44) * Math.PI,
          xx = Math.cos(ang),
          yy = Math.sin(ang);
        pen(
          [xx * r, yy * r * 0.41],
          [xx * a, -h + yy * a * 0.41],
          xx > 0 ? col : "#9c947d",
          xx > 0 ? 1.7 : 0.23,
        );
      }
      for (let i of [-1, 1]) pen([i * r, 0], [i * a, -h], ink, 1.1);
      for (let z = 8; z < h - 2; z += flue ? 17 : 14) {
        let v = r + ((a - r) * z) / h;
        g.beginPath();
        g.ellipse(0, -z, v, v * 0.41, 0, 0, Math.PI);
        g.lineWidth = flue ? 3.5 : 0.71;
        g.strokeStyle = flue ? col : ink;
        g.stroke();
      }
      oval(0, -h, a, a * 0.41, flue ? ink : cotton);
      if (flue) oval(0, -h + 1, a * 0.7, a * 0.22, ink, "#bbb6a7", 0.6);
      else {
        oval(0, -h - 3, a * 0.84, a * 0.35, "#e2dcd1");
        oval(0, -h - 5, a * 0.23, a * 0.12, ink);
        for (let i = 0; i < 13; i++) {
          let t = (i / 13) * 2 * Math.PI;
          pen(
            [a * Math.cos(t), -h + 0.41 * a * Math.sin(t)],
            [a * Math.cos(t), -h - 5 + 0.41 * a * Math.sin(t)],
            ink,
            0.57,
          );
        }
        oval(0, -h - 5, a, a * 0.41, null, ink, 0.63);
      }
      if (r >= 8) {
        for (let i of [-0.58, -0.32])
          pen([i * r, 3], [i * a, -h + 2], ink, 0.66);
        for (let z = 4; z < h; z += 3) {
          let v = r + ((a - r) * z) / h;
          pen([-0.58 * v, 3 - z], [-0.32 * v, 3 - z], ink, 0.47);
        }
      }
    });
  }
  function belt(start, end) {
    let [x, y] = start,
      [X, Y] = end;
    for (let i = 0; i <= 10; i++) {
      let u = i * 0.1,
        a = x + (X - x) * u,
        b = y + (Y - y) * u;
      if (i % 3 === 1) {
        pen([a, b], [a, b + 41], ink, 1.3);
        pen([a + 5, b], [a + 5, b + 39], ink, 1.1);
        for (let j = 0; j < 4; j++)
          pen([a, b + j * 10], [a + 5, b + (j + 1) * 10], ink, 0.6);
      }
    }
    path(
      [
        [x, y],
        [X, Y],
        [X, Y - 8],
        [x, y - 8],
      ],
      cotton,
    );
    for (let i = 0; i < 24; i++) {
      let u = i / 24,
        v = (i + 1) / 24;
      pen(
        [x + (X - x) * u, y + (Y - y) * u - 8 * (i % 2)],
        [x + (X - x) * v, y + (Y - y) * v - 8 * ((i + 1) % 2)],
        ink,
        0.9,
      );
    }
    pen([x, y - 10], [X, Y - 10], ink, 1.2);
  }
  function palm(x, y, k) {
    group(x, y, k, () => {
      pen([0, 0], [23, -8], "#877c5e73", 2.1);
      pen([0, 0], [-3, -31], ink, 2.6);
      for (let j = 0; j < 11; j++)
        pen(
          [-j * 0.3 - 1, -j * 2.65],
          [-j * 0.3 + 1, -j * 2.65 - 0.8],
          cotton,
          0.55,
        );
      for (let i = 0; i < 11; i++) {
        let dx = ran() * 37 - 19,
          dy = ran() * 17 - 7;
        for (let j = 0; j < 15; j++) {
          let u = j / 15,
            a = -3 + dx * u,
            b = -31 + dy * u - 7 * Math.sin(Math.PI * u);
          pen(
            [a, b],
            [a + dx * 0.11, b + ran() * 6],
            ran() < 0.23 ? ink : leaf,
            1.15,
          );
        }
      }
    });
  }
  function lot(kind, col) {
    const plots = [
      [-108, -86],
      [108, -86],
      [108, 86],
      [-108, 86],
    ];
    shape(plots, "#e2d9c7", "#6e685b", 0.94);
    repeat(1500, () => {
      let [x, y] = P(ran() * 216 - 108, ran() * 172 - 86);
      pen([x, y], [x + ran() * 3, y - 0.8], "#99876a", 0.39);
    });
    for (let i = -106; i < 108; i += 6) ln([i, -86, 0], [i, -86, 6]);
    ln([-108, -86, 6], [108, -86, 6]);
    if (!kind) {
      bld(-97, -65, 70, 49, 55, col);
      for (let k = 0; k < 3; k++)
        tower(-80 + k * 23, -47, 8, 150 - k * 21, col, true);
      bld(-17, -71, 47, 42, 81, col);
      for (let k = 0; k < 3; k++)
        tower(50 + k * 20, -53, 15, 92 - (k % 2) * 12, col);
      belt([-45, -74], [67, -107]);
      bld(-77, -4, 112, 64, 42, col, 4);
      for (let k = 0; k < 2; k++) tower(-86 + k * 21, 40, 13, 50, col);
      bld(45, 0, 43, 34, 29, col);
      for (let k = 0; k < 4; k++)
        box(
          48 + k * 11,
          49,
          0,
          10,
          24,
          9,
          k % 2 ? "#d3c7af" : col,
          ink,
          cotton,
        );
      for (let j = 0; j < 2; j++)
        for (let i = 0; i < 3; i++)
          box(-50 + i * 13, 67, j * 6, 12, 8, 6, cotton, col, "#d3b582");
    } else if (kind === 1) {
      bld(-77, -55, 86, 57, 41, col, 3);
      bld(26, -61, 50, 45, 65, col);
      for (let k = 0; k < 4; k++) tower(-74 + k * 31, 37, 18, 69 + k * 5, col);
      belt([-114, -79], [66, -100]);
      bld(37, 15, 53, 38, 24, col);
    } else {
      for (let k = 0; k < 3; k++) tower(-65 + k * 36, -50, 23, 45, col);
      tower(68, -32, 9, 115, col, true);
      bld(-84, 2, 117, 59, 49, col, 3);
      bld(48, -10, 36, 56, 34, col);
    }
    for (let i of [-102, 96]) palm(...P(i, 69), 0.92);
    for (let i = 0; i < 7; i++)
      palm(...P(-90 + i * 26, -102), 0.55 + ran() * 0.42);
  }
  function road(pts, w) {
    for (let [adj, color] of [
      [3, "#666257"],
      [1, cotton],
      [-4, "#a7a194"],
    ])
      path(pts, null, color, w + adj);
    g.setLineDash([8, 7]);
    path(pts, null, cotton, 1.4);
    g.setLineDash([]);
  }
  // Spacing of the plotted contours increases away from the wadi.
  for (let i = 0; i < 125; i++) {
    let pts = [];
    for (let j = -60; j <= 150; j++) {
      let x = j * 10;
      let y =
        -180 +
        10 * i +
        44 * Math.sin(x / 129 + i / 12) +
        18 * Math.sin(x / 70 + i / 9) +
        40 * Math.sin(x / 337 - i * 0.063);
      pts.push([x, y]);
    }
    path(pts, null, "#a0917066", 0.6);
  }
  for (let i = 0; i < 4300; i++) {
    let x = ran() * 1590 - 280,
      y = ran() * 1180 - 124;
    pen([x, y], [x + ran() * 3, y - ran() * 0.95], "#a1906acc", 0.58);
  }
  // Escarpments
  for (let i = 0; i < 3; i++)
    group(43 + 400 * i, 209 - 97 * i, 0.95, () => {
      g.save();
      let slope = g.createLinearGradient(-220, 0, 260, 0);
      slope.addColorStop(0, "#95764800");
      slope.addColorStop(0.35, "#95764899");
      slope.addColorStop(0.68, "#957648aa");
      slope.addColorStop(1, "#95764800");
      for (let j = 0; j < 49; j++) {
        let pts = [];
        for (let k = 0; k <= 120; k++) {
          let u = k / 120;
          pts.push([
            -220 + k * 4,
            34 * Math.sin(4 * u + j * 0.012) +
              j * 1.7 -
              (105 - j) *
                Math.sin(Math.PI * u) ** 3 *
                (0.82 + 0.15 * Math.cos(16 * u) - 0.09 * Math.sin(37 * u)),
          ]);
        }
        path(pts, null, slope, j % 5 === 0 ? 1.2 : 0.54);
      }
      g.restore();
    });
  // Goods railway and utility line
  for (let j = 0; j <= 180; j++) {
    let x = -340 + j * 10,
      y = 967 - 0.44 * x;
    pen([x - 9, y - 7], [x + 9, y + 7], "#898072", 2);
  }
  for (let i of [-5, 5]) pen([-340, 1116 + i], [1460, 324.6 + i], ink, 1.25);
  for (let i = 0; i < 6; i++)
    group(255 + i * 56, 855 - 0.44 * i * 56, 1, () => {
      box(-4, -26, 1, 9, 53, 9, cotton, ink, "#86857a");
      for (let v = -25; v < 26; v += 2) ln([5, v, 2], [5, v, 10], cotton, 0.48);
    });
  road(
    [
      [-90, 370],
      [206, 500],
      [333, 444],
      [466, 502],
      [607, 440],
      [437, 365],
      [253, 446],
    ],
    17,
  );
  road(
    [
      [122, 449],
      [175, 426],
      [311, 365],
      [601, 493],
      [1125, 263],
    ],
    16,
  );
  road(
    [
      [624, 568],
      [453, 643],
      [707, 754],
      [850, 691],
      [1211, 850],
    ],
    19,
  );
  road(
    [
      [165, 110],
      [560, 284],
      [1225, -8],
    ],
    15,
  );
  road(
    [
      [1126, 263],
      [918, 172],
      [738, 251],
      [960, 349],
      [1212, 238],
    ],
    16,
  );
  road(
    [
      [1085, 728],
      [928, 797],
      [771, 728],
      [912, 666],
      [1218, 801],
    ],
    16,
  );
  for (let pts of routes) road(pts, 23);
  road(
    [
      [206, 500],
      [310, 546],
      [409, 502],
      [506, 514],
    ],
    20,
  );
  for (let j = 0; j < 9; j++)
    group(14 + j * 15, 498 + j * 6.6, 0.47, () => palm(0, 0, 1.5));
  for (let i = 0; i < 5; i++)
    group(570 + i * 18, 326 - i * 8, 0.64, () => {
      box(0, 0, 0, 22, 12, 18, cotton, brick, cotton);
      rails(0, 12, 18, 22, 0);
    });
  for (let j = 0; j < 15; j++)
    palm(524 + j * 11, 705 - j * 4.84, 0.58 + ran() * 0.57);
  function pole(x, y, k) {
    group(x, y, k, () => {
      for (let d of [-1, 1]) {
        pen([d * 10, 0], [d * 2, -79], ink, 1.1);
        pen([d * 6, -51], [d * 17, -62], ink);
        pen([d * 17, -62], [d * 4, -69], ink);
        pen([d * 4, -68], [d * 12, -76], ink);
        pen([d * 12, -76], [d * 2, -81], ink);
      }
      for (let j = 0; j < 9; j++) {
        let a = 10 - j * 0.91;
        pen([-a, -j * 8], [a, -j * 8 - 8]);
        pen([a, -j * 8], [-a, -j * 8 - 8]);
      }
    });
  }
  function power(x, y, n, k) {
    for (let j = 0; j < n; j++) {
      let a = x + j * 108,
        b = y - j * 47.52;
      pole(a, b, k);
      if (j < n - 1)
        for (let v of [-17, -12, 12, 17]) {
          g.beginPath();
          let X = a + v * k,
            Y = b - (Math.abs(v) === 17 ? 62 : 76) * k;
          g.moveTo(X, Y);
          g.quadraticCurveTo(X + 54, Y - 2, X + 108, Y - 47.52);
          g.strokeStyle = ink;
          g.lineWidth = 0.57;
          g.stroke();
        }
    }
  }
  power(194, 304, 4, 0.7);
  power(573, 547, 4, 0.75);
  power(995, 920, 4, 0.73);
  stops.forEach(([x, y], i) =>
    group(x, y, i ? 0.84 : 1, () => lot(i, [brick, sea, leaf][i])),
  );
  return base;
}
