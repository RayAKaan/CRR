// All terms below are invented for this private design prototype.
// source, material, acceptance condition, two demands [organization, transformation, result, price per input t, prep per input t, accepted capacity t, freight per lot], current net/t
const catalog = [
  [
    "Metal workshop|ورشة معادن",
    "Aluminium shavings|رايش الألومنيوم",
    "Separated alloy, dry and free of cutting fluids|سبيكة مفروزة وجافة وخالية من سوائل القطع",
    [
      [
        "Secondary smelter|مصهر تدوير",
        "Sort by alloy and compact|الفرز حسب السبيكة والكبس",
        "Recycled ingots|سبائك معاد تدويرها",
        4800,
        350,
        18,
        1500,
      ],
      [
        "Casting foundry|مسبك",
        "Verify alloy and prepare furnace feed|تأكيد السبيكة وتجهيز شحنة الصهر",
        "Cast components|قطع مصبوبة",
        4900,
        550,
        25,
        900,
      ],
    ],
    3900,
  ],
  [
    "Glass processor|مصنع زجاج",
    "Glass cullet|كسر الزجاج",
    "Colour-sorted glass without ceramics or metal|زجاج مفروز حسب اللون وخالٍ من الخزف والمعادن",
    [
      [
        "Bottle manufacturer|مصنع عبوات",
        "Sort by colour and remelt|الفرز حسب اللون وإعادة الصهر",
        "New bottles|عبوات زجاجية",
        510,
        90,
        14,
        700,
      ],
      [
        "Aggregate producer|مصنع ركام",
        "Crush and grade|التكسير والتصنيف",
        "Glass aggregate|ركام زجاجي",
        370,
        40,
        40,
        350,
      ],
    ],
    180,
  ],
  [
    "Timber mill|منشرة أخشاب",
    "Wood shavings|نشارة الخشب",
    "Dry untreated wood without coatings or glue|خشب جاف غير معالج بلا طلاء أو غراء",
    [
      [
        "Panel manufacturer|مصنع ألواح",
        "Screen and press|الغربلة والكبس",
        "Particleboard|خشب حبيبي",
        680,
        120,
        15,
        1100,
      ],
      [
        "Pellet producer|مصنع حبيبات",
        "Dry and compress|التجفيف والضغط",
        "Wood pellets|حبيبات خشبية",
        540,
        60,
        24,
        650,
      ],
    ],
    210,
  ],
  [
    "Cable factory|مصنع كابلات",
    "Copper offcuts|قصاصات النحاس",
    "Bare copper with verified purity and no insulation|نحاس مكشوف بنقاوة مؤكدة وبدون عازل",
    [
      [
        "Wire producer|مصنع أسلاك",
        "Assay, refine and draw|التحليل والتنقية والسحب",
        "Copper wire|أسلاك نحاسية",
        31000,
        1200,
        10,
        2200,
      ],
      [
        "Brass foundry|مسبك نحاس أصفر",
        "Sort and alloy|الفرز والسبك",
        "Brass fittings|وصلات نحاسية",
        29700,
        480,
        20,
        850,
      ],
    ],
    26400,
  ],
  [
    "Date processor|مصنع تمور",
    "Date seeds|نوى التمر",
    "Separated, traceable seeds with controlled moisture|نوى مفروزة معلومة المصدر وبرطوبة مضبوطة",
    [
      [
        "Date-seed roaster|محمصة نوى التمر",
        "Food suitability review, cleaning and roasting|تقييم الصلاحية الغذائية والتنظيف والتحميص",
        "Coffee alternative|بديل القهوة",
        1200,
        320,
        12,
        1300,
      ],
      [
        "Charcoal producer|مصنع فحم",
        "Dry and carbonize|التجفيف والتفحيم",
        "Date-seed charcoal|فحم نوى التمر",
        840,
        135,
        32,
        600,
      ],
    ],
    420,
  ],
  [
    "Packaging factory|مصنع تغليف",
    "HDPE offcuts|قصاصات البولي إيثيلين",
    "Clean, single-grade HDPE with known additives|بولي إيثيلين عالي الكثافة نظيف من درجة واحدة بإضافات معلومة",
    [
      [
        "Reprocessor|مصنع إعادة معالجة",
        "Grind and pelletize|الطحن والتحبيب",
        "Recycled pellets|حبيبات معاد تدويرها",
        1150,
        200,
        30,
        1400,
      ],
      [
        "Sheet producer|مصنع صفائح",
        "Sort, regrind and extrude|الفرز والطحن والبثق",
        "Plastic sheet|صفائح بلاستيكية",
        1210,
        300,
        25,
        820,
      ],
    ],
    700,
  ],
];
function evaluate(input) {
  const { t, baseline, routes } = input;
  let c = t * baseline;
  const values = routes.map(({ p, f, k, cap, ok }) =>
    !ok
      ? "spec"
      : cap < t
        ? "capacity"
        : f === null
          ? "quote"
          : t * (p - k) - f,
  );
  const best = Math.max(c, ...values.filter((n) => typeof n === "number"));
  return {
    values,
    best,
    c,
    winners: [c, ...values].flatMap((v, i) => (v === best ? [i] : [])),
  };
}
if (typeof module !== "undefined") module.exports = { catalog, evaluate };
