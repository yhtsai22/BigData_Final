// Builds the G6 final video deck and the Dec 23 demo-session deck.
// Every number below comes from lgbm/results (summary.md, tables/*.csv).
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require("C:/Users/sandy/.claude/skills/synced/b0e5787a-33ae-4f22-9a71-f3363112bf7a_56c998da-493f-4570-9af1-342f61692458/pptx/scripts/apply_theme.js");

const OUT = "C:/Users/sandy/Desktop/BigData/Project/slides";
const IMG = __dirname;

const THEME = {
  name: "G6 YouBike",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2533", lt1: "FFFFFF", dk2: "12263A", lt2: "F1F4F7",
    accent1: "008F8A", accent2: "B87F00", accent3: "5B5FC7",
    accent4: "D64545", accent5: "2F7FD1", accent6: "8A94A6",
    hlink: "008F8A", folHlink: "5B6573",
  },
};
// chart colours (hex only in chart options); validated: teal / amber / indigo, gray = context
const HX = { teal: "008F8A", amber: "B87F00", indigo: "5B5FC7", gray: "8A94A6", lgray: "C3C9D3",
  t1: "9ED6D3", t2: "3FAFAA", t3: "00706C", grid: "E3E7EC", axis: "5B6573", ink: "1B2533" };
const TINT = "E6F3F2"; // light teal card

const W = 13.333, M = 0.6, CW = W - 2 * M;
const MEMBERS = [
  ["蕭至恆", "413551034"], ["陳鎮成", "314551178"], ["張斯愷", "315551063"],
  ["許顥勳", "315551053"], ["蔡依樺", "314553004"],
];
const H = ["+15 min", "+30 min", "+60 min"];

function newDeck(title) {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.title = title;
  pres.author = "Group G6";
  const C = pres.SchemeColor;
  pres.defineSlideMaster({
    title: "DARK",
    background: { color: C.text2 },
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: 0.8, y: 1.55, w: 11.7, h: 0.4, fontSize: 14, bold: true, color: "F2B300", charSpacing: 1, margin: 0, valign: "top", align: "left" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.6, fontSize: 40, bold: true, color: C.background1, margin: 0, valign: "top", align: "left" }, text: "" } },
      { placeholder: { options: { name: "sub", type: "body", x: 0.8, y: 3.6, w: 11.7, h: 0.6, fontSize: 20, italic: true, color: "C9D3E0", margin: 0, valign: "top", align: "left" }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: C.background1 },
    margin: [0.4, 0.6, 0.6, 0.6],
    objects: [
      { placeholder: { options: { name: "kicker", type: "body", x: M, y: 0.4, w: 9, h: 0.32, fontSize: 12, bold: true, color: C.accent1, charSpacing: 1, margin: 0, valign: "top", align: "left" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: M, y: 0.72, w: CW, h: 0.75, fontSize: 28, bold: true, color: C.text2, margin: 0, valign: "top", align: "left" }, text: "" } },
      { text: { text: "G6 · Predicting Taipei YouBike Station Availability", options: { x: M, y: 7.02, w: 8, h: 0.3, fontSize: 10, color: C.accent6, margin: 0 } } },
    ],
    slideNumber: { x: 12.23, y: 7.02, w: 0.5, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
  });
  return { pres, C };
}

// ---------- helpers
let objN = 0;
const on = (p) => `${p}-${++objN}`;
function txt(s, text, o) { s.addText(text, { isTextBox: true, margin: 0, fontSize: 14, valign: "top", objectName: on("text"), ...o }); }
function card(ctx, s, x, y, w, h, fill) {
  s.addShape(ctx.pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill || ctx.C.background2 }, line: { color: fill || ctx.C.background2 }, rectRadius: 0.08, objectName: on("card") });
}
function stat(ctx, s, x, y, w, big, label, o = {}) {
  txt(s, big, { x, y, w, h: 0.62, fontSize: o.size || 34, bold: true, color: o.color || ctx.C.accent1 });
  txt(s, label, { x, y: y + (o.size ? o.size / 72 + 0.12 : 0.62), w, h: o.lh || 0.7, fontSize: 13, color: ctx.C.text1 });
}
function badge(ctx, s, x, y, n) {
  s.addShape(ctx.pres.shapes.OVAL, { x, y, w: 0.42, h: 0.42, fill: { color: ctx.C.accent1 }, line: { color: ctx.C.accent1 }, objectName: on("badge") });
  txt(s, String(n), { x, y, w: 0.42, h: 0.42, fontSize: 15, bold: true, color: ctx.C.background1, align: "center", valign: "middle" });
}
function chartTitle(ctx, s, x, y, w, t, sub) {
  txt(s, t, { x, y, w, h: 0.3, fontSize: 15, bold: true, color: ctx.C.text2 });
  if (sub) txt(s, sub, { x, y: y + 0.3, w, h: 0.28, fontSize: 12, color: ctx.C.accent6 });
}
function foot(ctx, s, t, y = 6.62) { txt(s, t, { x: M, y, w: CW, h: 0.34, fontSize: 11, italic: true, color: "5B6573" }); }
const chartBase = (o = {}) => ({
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  catAxisLabelColor: HX.axis, valAxisLabelColor: HX.axis, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  valGridLine: { color: HX.grid, size: 0.75 }, catGridLine: { style: "none" },
  catAxisLineShow: true, catAxisLineColor: "B8C0CC", valAxisLineShow: false,
  showLegend: true, legendPos: "b", legendFontSize: 12, legendColor: "3A4452",
  dataLabelFontSize: 10, dataLabelColor: HX.ink, showTitle: false, ...o,
});
function slide(ctx, master, sec, kicker, title, notes) {
  const s = ctx.pres.addSlide({ masterName: master, sectionTitle: sec });
  if (kicker) s.addText(kicker, { placeholder: "kicker" });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}

// ---------- slides
function sTitle(ctx, sec, kicker, sub, notes) {
  const s = slide(ctx, "DARK", sec, kicker, "Predicting Taipei YouBike Station Availability", notes);
  s.addText(sub, { placeholder: "sub" });
  txt(s, [{ text: "Group ID  ", options: { bold: true, color: "F2B300" } }, { text: "G6", options: { color: "FFFFFF" } }],
    { x: 0.8, y: 4.75, w: 4, h: 0.35, fontSize: 16 });
  MEMBERS.forEach(([n, id], i) => txt(s, `${id}  ${n}`, { x: 0.8 + (i % 3) * 3.6, y: 5.25 + Math.floor(i / 3) * 0.42, w: 3.5, h: 0.36, fontSize: 15, color: "C9D3E0" }));
  return s;
}

function sSinceDec2(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "SINCE THE DEC 2 PROGRESS UPDATE", "The three challenges from Dec 2 are solved",
    "期中提到的三個挑戰：資料只有三週、cron 時間不準、天氣點太少，現在都解決了。期中之後做了兩個模型，各四頁：LightGBM 在第 4 到 7 頁，ST-GNN 在第 8 到 11 頁；第 12、13 頁是依照老師建議做的補車效益評估。題目本身沒有變。");
  txt(s, "Task (unchanged): forecast available bikes, free docks and empty / full risk for every Taipei YouBike 2.0 station, 15, 30 and 60 min ahead.",
    { x: M, y: 1.55, w: CW, h: 0.5, fontSize: 15, color: "5B6573" });
  const items = [
    ["Only ~3 weeks of self-collected data", "Switched to the TDX historical API: one full year, 297 M station records (Nov 30, 2025 – Nov 29, 2026)"],
    ["GitHub cron jitter gave an uneven time grid", "Every station resampled to one 5-min grid using only past records, carried forward ≤ 30 min; 96.6% of cells filled"],
    ["A 4-point weather grid misses local showers", "9 CWA CODiS stations (hourly) plus ECMWF forecasts; each bike station uses its nearest weather station"],
  ];
  const w = (CW - 0.6) / 3;
  items.forEach(([a, b], i) => {
    const x = M + i * (w + 0.3), y = 2.2;
    card(ctx, s, x, y, w, 3.4);
    badge(ctx, s, x + 0.25, y + 0.25, i + 1);
    txt(s, "DEC 2 CHALLENGE", { x: x + 0.8, y: y + 0.33, w: w - 1, h: 0.3, fontSize: 11, bold: true, color: ctx.C.accent6, charSpacing: 1 });
    txt(s, a, { x: x + 0.25, y: y + 0.85, w: w - 0.5, h: 0.75, fontSize: 16, bold: true, color: ctx.C.text2 });
    txt(s, "NOW", { x: x + 0.25, y: y + 1.65, w: 2, h: 0.3, fontSize: 11, bold: true, color: ctx.C.accent1, charSpacing: 1 });
    txt(s, b, { x: x + 0.25, y: y + 1.95, w: w - 0.5, h: 1.35, fontSize: 14, color: ctx.C.text1 });
  });
  card(ctx, s, M, 5.85, CW, 0.85, TINT);
  txt(s, [{ text: "Added since Dec 2:  ", options: { bold: true, color: ctx.C.text2 } },
    { text: "two forecasting models, four slides each: LightGBM (4–7) and an ST-GNN on a station graph (8–11), then the rebalancing value the instructor asked for (12–13)." }],
    { x: M + 0.3, y: 5.85, w: CW - 0.6, h: 0.85, fontSize: 15, valign: "middle", color: ctx.C.text1 });
  return s;
}

function sDataSplit(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "DATA, NO-LEAKAGE RULES AND SPLITS", "One year of TDX records; both models see only the past",
    "資料改成 TDX 一整年，2.97 億筆，兩個模型都用它。取樣密度分三段：12 月到 3 月中每站每天只有 20 到 48 筆；3 月中到 8 月約 2 分鐘一筆；8 月 30 日之後每分鐘一筆。兩個模型共同的規則：一筆紀錄要等它的更新時間過了才算知道，天氣和預報也只用當下已經發布的。切分不同：LightGBM 只用每分鐘記錄的三個月，3 到 8 月拿來算站點長期特性；ST-GNN 用將近一整年訓練，10 月驗證，整個 11 月測試。");
  const st = [["297 M", "station records, Nov 30, 2025 – Nov 29, 2026"], ["1,828", "stations on a 5-min grid"], ["9 + ECMWF", "CWA weather stations plus ECMWF forecasts"]];
  st.forEach(([b, l], i) => stat(ctx, s, M + i * 4.1, 1.55, 3.8, b, l, { size: 28, lh: 0.4 }));
  const D = 365, X = (d) => M + 1.55 + (CW - 1.55) * d / D, Wd = (a, b) => (CW - 1.55) * (b - a) / D;
  const lab = (t, y) => txt(s, t, { x: M, y, w: 1.5, h: 0.42, fontSize: 13, bold: true, color: ctx.C.text2, valign: "middle" });
  const seg = (a, b, y, fill, t, tc) => {
    s.addShape(ctx.pres.shapes.RECTANGLE, { x: X(a), y, w: Wd(a, b) - 0.03, h: 0.42, fill: { color: fill }, line: { color: fill }, objectName: on("seg") });
    if (t) txt(s, t, { x: X(a) + 0.08, y, w: Math.max(Wd(a, b) - 0.12, 0.3), h: 0.42, fontSize: 11.5, bold: true, color: tc || "FFFFFF", valign: "middle" });
  };
  // sampling density
  lab("Recording", 2.55);
  seg(0, 105, 2.55, "C9CED6", "Dec – mid-Mar: 20–48 rows / station / day", ctx.C.text2);
  seg(105, 273, 2.55, "9ED6D3", "mid-Mar – Aug: a row when bikes change (~2 min)", ctx.C.text2);
  seg(273, 365, 2.55, "5B6573", "Aug 30 on: every minute");
  // LightGBM
  lab("LightGBM", 3.15);
  seg(105, 273, 3.15, "E6F3F2", "station profile (layer P)", ctx.C.accent1);
  seg(275, 343, 3.15, HX.teal, "train"); seg(343, 350, 3.15, HX.amber); seg(350, 365, 3.15, "12263A");
  // ST-GNN
  lab("ST-GNN", 3.75);
  seg(7, 305, 3.75, HX.indigo, "train  Dec 7, 2025 – Sep 30, 2026"); seg(305, 336, 3.75, HX.amber, "val"); seg(336, 365, 3.75, "12263A", "test");
  txt(s, "Nov 30, 2025", { x: X(0), y: 4.2, w: 2, h: 0.28, fontSize: 11, color: ctx.C.accent6 });
  txt(s, "Nov 29, 2026", { x: X(365) - 2, y: 4.2, w: 2, h: 0.28, fontSize: 11, color: ctx.C.accent6, align: "right" });
  txt(s, [{ text: "LightGBM ", options: { bold: true, color: ctx.C.accent1 } }, { text: "train Sep 1 – Nov 7 · validation Nov 8 – 14 · test Nov 15 – 29, a decision every 15 min      " },
    { text: "ST-GNN ", options: { bold: true, color: ctx.C.accent3 } }, { text: "validation October · test Nov 1 – 29, a forecast every 10 min" }],
    { x: M, y: 4.5, w: CW, h: 0.32, fontSize: 12.5, color: ctx.C.text1 });
  const cw = (CW - 0.6) / 3;
  [["A record counts only after its update time", "Each station is put on a 5-min grid from records stamped at or before t, carried forward at most 30 min (LightGBM)."],
   ["Weather without hindsight", "Observations count from the end of their hour; an ECMWF run is used only once it would have been published."],
   ["Tuning on validation, not test", "Early stopping and decision cut-offs come from the validation period (some ST-GNN ensemble choices saw the test month; slide 9)."]].forEach(([a, b], i) => {
    const x = M + i * (cw + 0.3);
    card(ctx, s, x, 5.0, cw, 1.5);
    txt(s, a, { x: x + 0.2, y: 5.1, w: cw - 0.4, h: 0.35, fontSize: 14, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.2, y: 5.48, w: cw - 0.4, h: 0.95, fontSize: 12.5, color: ctx.C.text1 });
  });
  return s;
}

function sModel(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · METHOD", "66 features in six layers; a new one learns each station's habits",
    "期中之後新增 P 層：用 3 月 15 日到 8 月 29 日的資料，算每一站在平日或假日、每 15 分鐘時段的平均佔用率和空站、滿站頻率。這些資料都早於訓練資料，所以不會洩漏。加入 P 之後 +60 分鐘的誤差從 2.42 降到 2.31，是所有層裡最大的一步。");
  card(ctx, s, M, 1.65, 5.95, 5.05, TINT);
  txt(s, "Layer P · station profile", { x: M + 0.3, y: 1.85, w: 5.4, h: 0.4, fontSize: 20, bold: true, color: ctx.C.text2 });
  const bl = ["Built from Mar 15 – Aug 29, before every training row", "Per station × workday / off-day × 15-min slot",
    "Mean occupancy, share of time empty, share of time full", "Looked up at the target time t + h", "Covers 1,794 of 1,828 stations"];
  txt(s, bl.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < bl.length - 1 } })),
    { x: M + 0.3, y: 2.4, w: 5.4, h: 2.3, fontSize: 15, color: ctx.C.text1, paraSpaceAfter: 6 });
  txt(s, "−0.11 bikes", { x: M + 0.3, y: 4.95, w: 5.4, h: 0.62, fontSize: 34, bold: true, color: ctx.C.accent1 });
  txt(s, "MAE at +60 min when P is added (2.42 → 2.31), the largest single step in the ablation",
    { x: M + 0.3, y: 5.6, w: 5.4, h: 0.7, fontSize: 14, color: ctx.C.text1 });
  const cards = [["9 global models", "LightGBM per task (occupancy, empty, full) × horizon; one model for all stations"],
    ["L1 regression", "Predicts the change in occupancy ratio; with L2 loss, early stopping halted after 1 tree"],
    ["New linear baseline", "Ridge / Logistic on the same features, next to persistence and historical average"],
    ["Final model", "Layers A–E + P, 66 features, all 11.6 M training rows, early stopping on validation"]];
  const x0 = M + 6.25, cw = (CW - 6.25 - 0.3) / 2;
  cards.forEach(([a, b], i) => {
    const x = x0 + (i % 2) * (cw + 0.3), y = 1.65 + Math.floor(i / 2) * 2.6;
    card(ctx, s, x, y, cw, 2.45);
    txt(s, a, { x: x + 0.25, y: y + 0.25, w: cw - 0.5, h: 0.4, fontSize: 17, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.25, y: y + 0.75, w: cw - 0.5, h: 1.6, fontSize: 14, color: ctx.C.text1 });
  });
  return s;
}

function mainCharts(ctx, s, x0, wEach, y = 1.6, h = 4.75) {
  const ser = [["Persistence", [1.2655, 1.9219, 2.8392], [0.4614, 0.3424, 0.2396]],
    ["Linear", [1.3705, 2.0079, 2.8043], [0.5437, 0.4232, 0.3156]],
    ["LightGBM M0 (history only)", [1.24, 1.8204, 2.5326], [0.6034, 0.4699, 0.3497]],
    ["LightGBM final", [1.1887, 1.6934, 2.277], [0.646, 0.526, 0.4234]]];
  const cols = [HX.gray, HX.lgray, HX.amber, HX.teal];
  [[1, "Bike count error (MAE)", "bikes, lower is better", 1.0, 3.0, "0.0"], [2, "Empty-station detection (PR-AUC)", "higher is better", 0.2, 0.7, "0.0"]].forEach(([k, t, sub, mn, mx, fmt], i) => {
    const x = x0 + i * (wEach + 0.25);
    chartTitle(ctx, s, x, y, wEach, t, sub);
    s.addChart(ctx.pres.charts.LINE, ser.map(([n, a, b]) => ({ name: n, labels: H, values: k === 1 ? a : b })), {
      x, y: y + 0.6, w: wEach, h: h - 0.6, objectName: on("chart"),
      ...chartBase({ chartColors: cols, lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: mn, valAxisMaxVal: mx, valAxisLabelFormatCode: fmt, valAxisMajorUnit: k === 1 ? 0.5 : 0.1 }),
    });
  });
}

function sMain(ctx, sec, notes) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · RESULTS · TEST NOV 15 – 29", "The final model beats every baseline, and the gap grows with the horizon",
    notes || "主要結果：三個時距都贏所有 baseline。看得越遠贏越多，+60 分鐘車數誤差比 persistence 少 20%，空站 PR-AUC 從 0.24 到 0.42。線性模型在 +15 分鐘的 MAE 甚至輸給 persistence。");
  mainCharts(ctx, s, M, 4.75);
  const x = M + 2 * 4.75 + 0.6, w = CW - 2 * 4.75 - 0.6;
  [["−20%", "bike MAE at +60 min vs persistence (2.84 → 2.28)"], ["+0.18", "empty PR-AUC at every horizon (+60 min: 0.24 → 0.42)"],
   ["+0.18", "full-station PR-AUC at +15 and +30 min; +0.17 at +60 min"]].forEach(([b, l], i) => stat(ctx, s, x, 1.7 + i * 1.55, w, b, l, { lh: 0.8 }));
  foot(ctx, s, "2.4 M station × time rows per horizon. Historical average not drawn (MAE 4.26 bikes, empty PR-AUC 0.24 at every horizon).");
  return s;
}

function sLayers(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · WHAT EACH LAYER ADDS", "Calendar, location and station habits help; weather adds nothing overall",
    "左邊是一層一層加上去（M0 只用歷史，到 M5 加上站點長期特性）：+60 分鐘車數誤差上，站點長期特性 P 降最多（0.11 台），日曆和地理捷運其次，天氣是負的。右邊是從 M4 拿掉一層：拿掉日曆或地理捷運，空站 PR-AUC 掉最多，代表其他層取代不了；拿掉天氣幾乎沒差。增益會受加入順序影響。");
  const L = ["Calendar", "Geo & MRT", "Weather", "Neighbors", "Station profile"];
  chartTitle(ctx, s, M, 1.6, 5.75, "Added one at a time (M0 → M5)", "bike MAE reduction at +60 min, bikes, higher is better");
  s.addChart(ctx.pres.charts.BAR, [{ name: "MAE reduction", labels: L, values: [0.0542, 0.0621, -0.0065, 0.0053, 0.1119] }],
    { x: M, y: 2.2, w: 5.75, h: 4.2, objectName: on("chart"), ...chartBase({ barDir: "bar", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [HX.teal], showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, valAxisHidden: true, valGridLine: { style: "none" }, catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -0.045, valAxisMaxVal: 0.13 }) });
  const x2 = M + 6.1, w2 = CW - 6.1;
  const L2 = ["Calendar", "Geo & MRT", "Weather", "Neighbors"];
  chartTitle(ctx, s, x2, 1.6, w2, "Removed one at a time from M4", "empty-station PR-AUC lost, absolute points, by horizon");
  s.addChart(ctx.pres.charts.BAR, [
    { name: "+15 min", labels: L2, values: [0.0148, 0.0065, -0.0012, 0.0014] },
    { name: "+30 min", labels: L2, values: [0.0194, 0.0098, -0.0008, 0.0023] },
    { name: "+60 min", labels: L2, values: [0.0303, 0.0159, 0.0001, 0.0047] }],
    { x: x2, y: 2.2, w: w2, h: 4.2, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 70, chartColors: [HX.t1, HX.t2, HX.t3], valAxisLabelFormatCode: "0.000", valAxisMinVal: -0.005, valAxisMaxVal: 0.035, valAxisMajorUnit: 0.005 }) });
  foot(ctx, s, "Same settings and split for every variant; gains when adding depend on the order, which is why the right side removes one layer from all the others.");
  return s;
}

function sScen(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · WHERE IT IS HARD (+60 MIN)", "Weather pays off only in rain; MRT areas and rush hours are hardest",
    "情境分析：下雨時段加入天氣，空站 PR-AUC 增加 0.029，是所有層中最大；晴天反而 −0.002。右表用 ROC-AUC 比較，因為 PR-AUC 會隨空站比例改變。捷運 500 公尺內和尖峰時段比較難預測。測試期只有 3 天下雨，下雨的樣本約 12 萬筆。");
  const L = ["Calendar", "Geo & MRT", "Neighbors", "Station profile", "Weather"];
  chartTitle(ctx, s, M, 1.6, 6.3, "Empty PR-AUC gain when the layer is added", "raining (rain in the last hour) vs dry");
  s.addChart(ctx.pres.charts.BAR, [
    { name: "Raining · 117 k rows", labels: L, values: [-0.0103, 0.0030, 0.0003, 0.0163, 0.0290] },
    { name: "Dry · 2.25 M rows", labels: L, values: [0.0224, 0.0209, 0.0048, 0.0159, -0.0022] }],
    { x: M, y: 2.2, w: 6.3, h: 4.25, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 70, chartColors: [HX.indigo, HX.gray], valAxisLabelFormatCode: "0.00", valAxisMinVal: -0.02, valAxisMaxVal: 0.04, valAxisMajorUnit: 0.01 }) });
  const x2 = M + 6.65, w2 = CW - 6.65;
  chartTitle(ctx, s, x2, 1.6, w2, "Final model by scenario", "ROC-AUC compares scenarios fairly; PR-AUC moves with the empty rate");
  const hdr = ["Scenario", "Rows", "Empty ROC-AUC", "Bike MAE"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: "12263A" } } }));
  const rows = [["MRT within 500 m", "1.38 M", "0.911", "2.44"], ["No MRT within 500 m", "0.99 M", "0.929", "2.05"],
    ["Rush hour (7–10, 17–20)", "0.38 M", "0.880", "3.05"], ["Off-peak", "1.99 M", "0.925", "2.13"],
    ["Raining (last hour)", "0.12 M", "0.945", "1.77"], ["Dry", "2.25 M", "0.917", "2.30"]];
  s.addTable([hdr, ...rows.map((r, i) => r.map((t, j) => ({ text: t, options: { fill: { color: i % 2 ? "FFFFFF" : "F1F4F7" }, align: j ? "right" : "left", bold: j === 2 && (i === 0 || i === 2) } })))],
    { x: x2, y: 2.25, w: w2, colW: [2.3, 0.8, 1.45, w2 - 4.55], fontSize: 13, color: "1B2533", border: { type: "none" }, rowH: 0.48, margin: [0.04, 0.08, 0.04, 0.08], objectName: on("table") });
  foot(ctx, s, "Only 3 test days had rain (Nov 15, 24, 26), so the raining rows are few. Rain rows are easier because fewer stations empty (1.9% vs 5.5%).");
  return s;
}

function sGnnMethod(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN · METHOD", "A GRU per station, plus a graph of four relations between stations",
    "ST-GNN 由陳鎮成負責，程式在 github.com/chester71206/youbike-gnn。每一站先用 GRU 讀過去兩小時的車數，再用關係型圖注意力，讓每一站聽四種鄰居：距離近的、同一個捷運站的、作息相似的、借還有先後關係的，每種最多 10 個。站點特性和天氣用 FiLM 調整，輸出每個時距的整數車數分布，所以同時得到中位數、p10 到 p90 區間、空站和滿站機率。資料一樣是 TDX，訓練 2025 年 12 月 7 日到 2026 年 9 月 30 日，10 月驗證，11 月測試。");
  // pipeline, left to right
  const steps = [["Inputs at t", "past 2 h of bikes per station, calendar, weather observations + ECMWF forecasts, station location + learned role"],
    ["GRU encoder", "one state per station from its 5-min series"],
    ["Relational GAT", "each station attends to its neighbours in 4 graphs"],
    ["FiLM decoder", "station features and the forecast weather condition the output"],
    ["Output, 5–120 min", "a distribution over the integer change in bikes → median, p10–p90, P(empty), P(full)"]];
  const bw = 2.18, gap = (CW - 5 * bw) / 4;
  steps.forEach(([a, b], i) => {
    const x = M + i * (bw + gap);
    card(ctx, s, x, 1.65, bw, 1.95, i === 2 ? TINT : null);
    txt(s, a, { x: x + 0.15, y: 1.78, w: bw - 0.3, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.15, y: 2.18, w: bw - 0.3, h: 1.35, fontSize: 12.5, color: ctx.C.text1 });
    if (i < 4) s.addShape(ctx.pres.shapes.RIGHT_ARROW, { x: x + bw + gap / 2 - 0.12, y: 2.5, w: 0.24, h: 0.22, fill: { color: ctx.C.accent6 }, line: { color: ctx.C.accent6 }, objectName: on("arrow") });
  });
  txt(s, "Four edge types · up to 10 neighbours each", { x: M, y: 3.85, w: CW, h: 0.32, fontSize: 15, bold: true, color: ctx.C.text2 });
  const g = [["Distance", "10 nearest stations within 1.5 km"], ["Same MRT station", "stations within 500 m of the same MRT station"],
    ["Function", "10 most similar daily occupancy profiles (training period)"], ["Flow", "one station drops while another fills 10–30 min later (lagged anti-correlation, ≤ 3 km)"]];
  const gw = (CW - 0.9) / 4;
  g.forEach(([a, b], i) => {
    const x = M + i * (gw + 0.3);
    card(ctx, s, x, 4.25, gw, 1.45);
    txt(s, a, { x: x + 0.2, y: 4.37, w: gw - 0.4, h: 0.32, fontSize: 15, bold: true, color: ctx.C.accent1 });
    txt(s, b, { x: x + 0.2, y: 4.72, w: gw - 0.4, h: 0.9, fontSize: 13, color: ctx.C.text1 });
  });
  txt(s, [{ text: "Training  ", options: { bold: true, color: ctx.C.text2 } },
    { text: "the same TDX records (see the data slide); one model for all 1,828 stations and every horizon from 5 to 120 min" }],
    { x: M, y: 5.95, w: CW, h: 0.4, fontSize: 13.5, color: ctx.C.text1 });
  foot(ctx, s, "Source: github.com/chester71206/youbike-gnn (gnn/graph.py, gnn/train4.py, gnn/reports/).");
  return s;
}

function sGnnResults(ctx, sec, notes) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN · RESULTS · TEST NOV 1 – 29", "The graph model cuts error 24% at +60 min and 33% at +120 min",
    notes || "ST-GNN 的結果，測試期是整個 11 月、每 10 分鐘一次。單一模型 G4 和四個模型的集成都贏 persistence，看得越遠贏越多：+60 分鐘少 24%，+120 分鐘少 33%。它輸出整個車數分布，p10 到 p90 區間涵蓋 87 到 90% 的真實值，空站 PR-AUC 在 +15 分鐘是 0.644。和 LightGBM 的測試期不同，所以只比相對 persistence 的降幅：LightGBM 在 +60 分鐘是 20%。集成的選擇有一部分看過 11 月測試結果，可能略為樂觀。");
  const HH = ["+15 min", "+30 min", "+60 min", "+120 min"];
  chartTitle(ctx, s, M, 1.6, 9.5, "Bike count error (MAE)", "bikes, lower is better");
  s.addChart(ctx.pres.charts.LINE, [
    { name: "Persistence", labels: HH, values: [1.289, 1.952, 2.871, 4.113] },
    { name: "ST-GNN G4 (single model)", labels: HH, values: [1.206, 1.692, 2.250, 2.846] },
    { name: "ST-GNN 4-model ensemble", labels: HH, values: [1.165, 1.637, 2.173, 2.746] }],
    { x: M, y: 2.2, w: 9.5, h: 4.15, objectName: on("chart"), ...chartBase({ chartColors: [HX.gray, HX.lgray, HX.indigo], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: 1.0, valAxisMaxVal: 4.5, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: "0.0" }) });
  const x = M + 9.85, w = CW - 9.85;
  [["−24%", "MAE at +60 min vs persistence (2.87 → 2.17); LightGBM −20% on its window"], ["87–90%", "of true counts inside the p10–p90 band"], ["0.644", "empty PR-AUC at +15 min (LightGBM 0.646, other window)"]]
    .forEach(([b, l], i) => stat(ctx, s, x, 1.7 + i * 1.55, w, b, l, { color: ctx.C.accent3, lh: 0.8 }));
  foot(ctx, s, "Test windows differ from LightGBM (Nov 15–29), so compare cuts against persistence, not raw MAE. The ensemble's choices partly saw the test month (ST-GNN report).");
  return s;
}

function sGnnWhat(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN · WHAT HELPED", "New architectures stayed within ±1%; fighting overfitting cut 3.4%",
    "鎮成的實驗：換架構都在正負 1% 以內。完全不用圖的 STID 只差 0.8%，代表圖大約只貢獻 1%；全站注意力 STAE 參數是三倍也沒贏；24 小時歷史分支少 0.9%。真正的瓶頸是過度擬合：驗證誤差在訓練中途就最低。改成整數分布輸出、正則化加權重平均、再加入 10 月資料和四個模型集成，+60 分鐘一路降到 −3.4%。後面幾個是一步一步疊上去的。");
  const P = ["No graph (STID)  +0.8%", "Full attention (STAE)  +0.2%", "24-hour history branch  −0.9%", "Integer distribution output  −1.4%", "Regularisation + weight averaging  −2.0%", "+ October data, 4-model ensemble  −3.4%"];
  const v = [0.008, 0.002, -0.009, -0.014, -0.020, -0.034];
  const pick = (idx) => v.map((a, i) => (idx.includes(i) ? a : 0));
  chartTitle(ctx, s, M, 1.6, 7.6, "Change in +60 min MAE vs the G4 single model", "negative is better; seed-to-seed noise is about ±0.3%");
  s.addChart(ctx.pres.charts.BAR, [{ name: "Changing the architecture", labels: P, values: pick([0, 1, 2]) }, { name: "Fighting overfitting", labels: P, values: pick([3, 4, 5]) }],
    { x: M, y: 2.2, w: 7.6, h: 4.2, objectName: on("chart"), ...chartBase({ barDir: "bar", barGrouping: "stacked", barGapWidthPct: 45, chartColors: [HX.gray, HX.indigo], catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisLabelFormatCode: "0%", valAxisMinVal: -0.04, valAxisMaxVal: 0.01, valAxisMajorUnit: 0.01 }) });
  const x = M + 7.95, w = CW - 7.95;
  const f = [["The graph is worth about 1%", "a model with no graph at all (STID) is only 0.3–1.3% worse than G4 across horizons"],
    ["Bigger is not better", "full attention over all 1,828 stations has 3× the parameters and only ties G4"],
    ["Overfitting was the bottleneck", "validation error bottomed out mid-training; regularisation, weight averaging, newer data and ensembling each help and add up"]];
  f.forEach(([a, b], i) => {
    const y = 1.7 + i * 1.6;
    badge(ctx, s, x, y, i + 1);
    txt(s, a, { x: x + 0.55, y: y - 0.02, w: w - 0.55, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.55, y: y + 0.36, w: w - 0.55, h: 1.15, fontSize: 13.5, color: ctx.C.text1 });
  });
  foot(ctx, s, "From the ST-GNN reports (Dec 15): the last three bars build on one another; the first three are separate runs (2 seeds for STID and the 24-hour branch).");
  return s;
}

function sGnnDiag(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN · WHERE THE ERROR IS", "What is left: rush-hour surges at big stations, not operator trucks",
    "鎮成的誤差診斷（G4，11 月）：+15 分鐘有 44% 的情況車數完全沒變，照抄現況在這些情況是零誤差，所以模型只贏一點；把預測四捨五入成整數就從 1.206 降到 1.186。一次變 6 台以上的跳動只佔 2.2% 的情況，卻佔 +15 分鐘 14% 的誤差；它們跟著通勤尖峰走，早上 8 點和下午 5 點最多，多半是大站的人潮，不是補車。比較像補車的孤立跳動只佔 3.7 到 8.8% 的誤差。各站誤差和柱數的相關係數 0.76。");
  const hrs = Array.from({ length: 24 }, (_, i) => String(i));
  chartTitle(ctx, s, M, 1.6, 7.6, "Jumps of 6+ bikes in 5 min, per day, by hour", "whole city, November");
  s.addChart(ctx.pres.charts.BAR, [{ name: "jumps per day", labels: hrs, values: [89, 50, 17, 60, 63, 32, 33, 282, 379, 263, 175, 128, 166, 174, 153, 167, 279, 375, 361, 251, 183, 129, 103, 123] }],
    { x: M, y: 2.2, w: 7.6, h: 4.2, objectName: on("chart"), ...chartBase({ barDir: "col", barGapWidthPct: 30, chartColors: [HX.indigo], showLegend: false, valAxisLabelFormatCode: "0", valAxisMinVal: 0, valAxisMaxVal: 400, valAxisMajorUnit: 100, catAxisLabelFontSize: 10 }) });
  const x = M + 7.95, w = CW - 7.95;
  [["44%", "of +15 min cases do not change at all; rounding to whole bikes alone cuts MAE 1.206 → 1.186"],
   ["2% → 14%", "jumps of 6+ bikes are 2.2% of +15 min cases but 14% of the error; they peak at 8:00 and 17:00"],
   ["3.7–8.8%", "of the error comes from isolated, truck-like jumps (+15 to +120 min)"]].forEach(([b, l], i) => stat(ctx, s, x, 1.7 + i * 1.55, w, b, l, { color: ctx.C.accent3, size: 28, lh: 0.8 }));
  foot(ctx, s, "A station's error correlates 0.76 with its number of docks: the biggest errors sit at 99-dock stations by MRT exits and universities (ST-GNN diagnosis, Dec 15).");
  return s;
}

function sTopK(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "REBALANCING VALUE ① · DISPATCH LISTS", "Forecast-ranked lists find 1.7× the empty minutes of persistence",
    "補車評估一：每 30 分鐘派一組人去 K 個站，看各方法挑的站接下來 15 到 60 分鐘真的空了多久。只看現在還沒空的站，因為已經空的站不用預測也知道。K=50 時模型涵蓋 22.6% 的空站分鐘，persistence 只有 13.5%，約 1.7 倍，達到完美預知的 45%。");
  card(ctx, s, M, 1.65, 4.25, 4.85);
  txt(s, "Setup", { x: M + 0.25, y: 1.8, w: 3.8, h: 0.35, fontSize: 17, bold: true, color: ctx.C.text2 });
  const b = ["Every 30 min, 06:00–23:30, over the test fortnight (489 decisions)", "A crew can visit K stations; each policy ranks stations by its own risk score",
    "Score: minutes the chosen stations are actually empty during (t + 15, t + 60]", "Only stations not yet empty at t: the ones a forecast has to find"];
  txt(s, b.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < b.length - 1 } })), { x: M + 0.25, y: 2.25, w: 3.8, h: 4.1, fontSize: 14, color: ctx.C.text1, paraSpaceAfter: 8 });
  const x2 = M + 4.55, w2 = CW - 4.55;
  chartTitle(ctx, s, x2, 1.6, w2, "Share of all empty minutes covered by the list", "proactive: stations not yet empty at decision time");
  const K = ["K = 20", "K = 50", "K = 100"];
  s.addChart(ctx.pres.charts.BAR, [
    { name: "Persistence (fewest bikes now)", labels: K, values: [0.052, 0.135, 0.265] },
    { name: "Historical average", labels: K, values: [0.063, 0.137, 0.240] },
    { name: "LightGBM final", labels: K, values: [0.109, 0.226, 0.375] },
    { name: "Oracle (true future)", labels: K, values: [0.246, 0.498, 0.760] }],
    { x: x2, y: 2.2, w: w2, h: 4.3, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [HX.gray, HX.lgray, HX.teal, HX.indigo], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%", valAxisLabelFormatCode: "0%", valAxisMinVal: 0, valAxisMaxVal: 0.8, valAxisMajorUnit: 0.2 }) });
  foot(ctx, s, "K = 50: LightGBM covers 22.6% vs 13.5% (45% vs 27% of the oracle). Full stations, same setup: 38.0% vs 30.3% (47% vs 38% of the oracle).");
  return s;
}

function fleetChart(ctx, s, x, y, w, h) {
  // station-minutes prevented vs no trucks, 40 scenes (results/tables/fleet_summary_FINAL.csv), in thousands
  s.addChart(ctx.pres.charts.BAR, [
    { name: "Reacting to bikes now (persistence)", labels: ["Out of bikes (can't rent)", "No free dock (can't return)"], values: [2.475, 23.35] },
    { name: "LightGBM +60 forecast", labels: ["Out of bikes (can't rent)", "No free dock (can't return)"], values: [17.155, 30.65] },
    { name: "Oracle (same rule, true future)", labels: ["Out of bikes (can't rent)", "No free dock (can't return)"], values: [16.985, 29.465] }],
    { x, y, w, h, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [HX.gray, HX.teal, HX.indigo], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisLabelFormatCode: "0", valAxisMinVal: 0, valAxisMaxVal: 35, valAxisMajorUnit: 5 }) });
}

function sFleet(ctx, sec, notes) {
  const s = slide(ctx, "CONTENT", sec, "REBALANCING VALUE ② · FLEET SIMULATION", "Same 10 trucks, 6.9× the out-of-bikes time prevented",
    notes || "補車評估二：沿用組員的 Greedy 車隊模擬，10 台車重播真實站況，只有預測來源不同。老師在意的是借不到車，所以把空站和滿站分開看。沒派車時 40 場共有 82.8 萬個空站分鐘。看當下車數派車只少了 2,475，而且 40 場裡有 19 場比不派車還多；用 +60 分鐘預測派車少了 17,155，是 6.9 倍，40 場贏 32 場。空站加滿站一起看是 1.85 倍。這是重播：空站時借不到車就離開的人不在資料裡，所以效益是上限估計。Oracle 是同一個 Greedy 規則加真實未來，不是上限。");
  card(ctx, s, M, 1.65, 4.25, 4.85, TINT);
  txt(s, "Replay setup", { x: M + 0.25, y: 1.8, w: 3.8, h: 0.35, fontSize: 17, bold: true, color: ctx.C.text2 });
  const b = ["10 trucks × 20 bikes, 20 km/h, road factor 1.3", "Handling 2 min + 0.5 min per bike; trips ≤ 30 min; ≤ 150 km per scene",
    "Every 15 min: Greedy jobs by bikes moved per minute, from stations forecast > 80% full to < 20%, toward 50%",
    "40 scenes: 15 test days × 07:00 / 12:00 / 17:00 (3.5 h each), less 5 with data gaps", "Only the forecast differs between policies"];
  txt(s, b.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < b.length - 1 } })), { x: M + 0.25, y: 2.25, w: 3.8, h: 4.15, fontSize: 14, color: ctx.C.text1, paraSpaceAfter: 6 });
  const x2 = M + 4.55, w2 = CW - 4.55;
  chartTitle(ctx, s, x2, 1.6, w2, "Station-minutes prevented vs no trucks, thousands", "all 40 scenes; without trucks: 827.9 k out of bikes, 313.0 k no free dock");
  fleetChart(ctx, s, x2, 2.15, w2, 3.25);
  const sw = (w2 - 0.4) / 3;
  [["6.9×", "out-of-bikes time prevented vs reacting (17,155 vs 2,475)"], ["32 / 40", "scenes with less out-of-bikes time than reacting"], ["1.85×", "empty + full together (4.19% vs 2.26% of no-truck time)"]]
    .forEach(([bg, l], i) => stat(ctx, s, x2 + i * (sw + 0.2), 5.5, sw, bg, l, { size: 26, lh: 0.5 }));
  foot(ctx, s, "Upper estimate: riders turned away at empty stations are not in the data. Oracle = same greedy rule with the true future, a reference point, not a ceiling.");
  return s;
}

function sConclude(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "DEMO AND CONCLUSIONS", "One forecast, two users: riders and the dispatch center",
    "Demo 網頁重播測試日，同一個模型分成兩個分頁。騎乘者：輸入出發地和目的地，推薦借車站和還車站，最近的站可能空時給備援站。調度中心：預警名單、卡車任務、少掉多少空站時間、單站有無卡車的對照。三個結論和限制在下方。");
  const iw = (CW - 0.3) / 2, ih = iw * 1335 / 2760;
  [["demo_rider.png", "Rider: type From and To; the nearest station has a 44% chance of running empty, so the page suggests the next exit (Reveal: it did run empty)"],
   ["demo_ops.png", "Dispatch center: warning list (Reveal: 19 / 20 ran out vs 10 / 20 for fewest-bikes-now), truck jobs and routes on the map"]].forEach(([f, cap], i) => {
    const x = M + i * (iw + 0.3);
    s.addImage({ path: path.join(IMG, f), x, y: 1.6, w: iw, h: ih, objectName: on("demo") });
    txt(s, cap, { x, y: 1.65 + ih, w: iw, h: 0.5, fontSize: 11.5, color: "5B6573" });
  });
  const y0 = 2.3 + ih, cw = (CW - 0.6) / 3;
  const f = ["Context beyond past counts helps: calendar, location and station habits cut +60 min error from 2.53 to 2.28 bikes; weather helps only in rain",
    "A graph model lands in the same place: ST-GNN cuts +60 min error 22–24% vs persistence, the graph itself about 1%",
    "Forecasts pay off in dispatch: the same 10 trucks prevent 6.9× the out-of-bikes time of reacting to the current count"];
  f.forEach((t, i) => { const x = M + i * (cw + 0.3); badge(ctx, s, x, y0, i + 1); txt(s, t, { x: x + 0.55, y: y0 - 0.03, w: cw - 0.55, h: 1.05, fontSize: 13, color: ctx.C.text1 }); });
  foot(ctx, s, "Limits: a replay that already contains the operator's own rebalancing; riders turned away at empty stations are unseen, so benefits are in station-minutes and an upper estimate.", 6.62);
  return s;
}

function sWork(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "WORK DISTRIBUTION", "Work distribution",
    "分工頁：每位組員填自己負責的部分。");
  const hdr = ["Member", "Student ID", "Main contribution"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: "12263A" } } }));
  const work = { "陳鎮成": "ST-GNN: station graph (4 relations), GRU + relational GAT, experiments and error diagnosis" };
  s.addTable([hdr, ...MEMBERS.map(([n, id], i) => [n, id, work[n] || "[to fill]"].map((t, j) => ({ text: t, options: { fill: { color: i % 2 ? "FFFFFF" : "F1F4F7" }, color: j === 2 && !work[n] ? "8A94A6" : "1B2533", italic: j === 2 && !work[n] } })))],
    { x: M, y: 1.75, w: CW, colW: [2.2, 2.2, CW - 4.4], fontSize: 16, border: { type: "none" }, rowH: 0.72, margin: [0.06, 0.15, 0.06, 0.15], objectName: on("table") });
  txt(s, "Work areas: data collection and processing · feature engineering · LightGBM, ablation, rebalancing evaluation and demo · ST-GNN · slides and video",
    { x: M, y: 6.25, w: CW, h: 0.35, fontSize: 13, color: "5B6573" });
  return s;
}

function sRefs(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "REFERENCES", "References");
  const r = ["Ke, G., Meng, Q., Finley, T., et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. Advances in Neural Information Processing Systems 30.",
    "Ministry of Transportation and Communications. TDX Transport Data eXchange: YouBike station availability (historical API).",
    "Central Weather Administration. CODiS climate observation data service: hourly station observations.",
    "Open-Meteo. Historical forecast API (ECMWF IFS).",
    "Taipei City Government. data.taipei open data: MRT stations.",
    "OpenStreetMap contributors. Street and river base map, and Nominatim place search, used in the demo (ODbL).",
    "Cho, K., van Merriënboer, B., Gulcehre, C., et al. (2014). Learning phrase representations using RNN encoder–decoder for statistical machine translation. EMNLP.",
    "Veličković, P., Cucurull, G., Casanova, A., Romero, A., Liò, P., & Bengio, Y. (2018). Graph attention networks. ICLR.",
    "Perez, E., Strub, F., de Vries, H., Dumoulin, V., & Courville, A. (2018). FiLM: Visual reasoning with a general conditioning layer. AAAI.",
    "Shao, Z., Zhang, Z., Wang, F., Wei, W., & Xu, Y. (2022). Spatial-temporal identity: A simple yet effective baseline for multivariate time series forecasting. CIKM.",
    "ST-GNN code and experiment reports: github.com/chester71206/youbike-gnn. LightGBM, rebalancing and demo code: github.com/yhtsai22/BigData_Final."];
  txt(s, r.map((t, i) => ({ text: t, options: { bullet: { type: "number" }, breakLine: i < r.length - 1 } })), { x: M, y: 1.65, w: CW, h: 5.2, fontSize: 12, color: ctx.C.text1, paraSpaceAfter: 5 });
  return s;
}

// ---------- demo-session-only slides
function dSince(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "SINCE THE DEC 2 PROGRESS UPDATE", "Since Dec 2, in four numbers",
    "開場 30 秒：期中之後做了什麼。資料從三週變成一整年；+60 分鐘的誤差比 persistence 少 20%，ST-GNN 也到同一個水準；依老師建議做的補車模擬，同樣 10 台卡車，用預測派車少掉的借不到車時間是看當下車數派車的 6.9 倍。");
  const st = [["297 M", "station records, one full year (TDX), replacing 3 weeks of self-collected data"], ["−20%", "bike count error at +60 min vs persistence (2.84 → 2.28 bikes)"],
    ["2 models", "LightGBM and an ST-GNN on a station graph both cut +60 min error by 20–24%"], ["6.9×", "out-of-bikes time prevented vs reacting to the current count, same 10 trucks (instructor's request)"]];
  const w = (CW - 0.9) / 4;
  st.forEach(([b, l], i) => {
    const x = M + i * (w + 0.3);
    card(ctx, s, x, 1.75, w, 3.4, i === 3 ? TINT : null);
    txt(s, b, { x: x + 0.25, y: 2.0, w: w - 0.5, h: 0.8, fontSize: 34, bold: true, color: ctx.C.accent1 });
    txt(s, l, { x: x + 0.25, y: 2.95, w: w - 0.5, h: 2.0, fontSize: 15, color: ctx.C.text1 });
  });
  txt(s, "Test set Nov 15–29, 2026, 1,800+ Taipei stations; the model never saw these days.", { x: M, y: 5.55, w: CW, h: 0.4, fontSize: 15, color: "5B6573" });
  return s;
}

function dDemo(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LIVE DEMO", "One forecast, two users: riders and the dispatch center",
    "這頁切到網頁現場操作（本機 python -m http.server，網址加 ?preset=1 和 ?preset=3）。騎乘者：劍南路到大直，19:15，最近的站 44% 會空，系統改推隔壁出口，按 Reveal 真的空了；說明區講一句準確度。調度中心：週二 18:00，預警名單 Reveal 後 20 站有 19 站真的空，看當下車數只有 10 站；卡車任務和路線；17:00 到 20:30 用預測派車少了 515 個空站分鐘，看當下派車反而多 70；最後點一站看有無卡車的對照。");
  const iw = 5.0, ih = iw * 1335 / 2760;
  s.addImage({ path: path.join(IMG, "demo_rider.png"), x: M, y: 1.6, w: iw, h: ih, objectName: on("demo") });
  s.addImage({ path: path.join(IMG, "demo_ops.png"), x: M, y: 1.75 + ih, w: iw, h: ih, objectName: on("demo") });
  const x = M + iw + 0.4, w = CW - iw - 0.4;
  const st = [["Rider · Tue 19:15, MRT Jiannan Rd → Dazhi", "The nearest station has a 44% chance of running empty, so the page suggests the next exit, 26 m further. Reveal: it did run empty"],
    ["How accurate, in plain words", "+15 min: off by 1.19 bikes on average; a run-empty warning comes true 39% of the time, 17× the base rate"],
    ["Dispatch center · Tue 18:00", "Warning list: 19 / 20 stations really ran out vs 10 / 20 for fewest-bikes-now; truck jobs and routes on the map"],
    ["Did it help?", "17:00–20:30: forecast-driven trucks prevent 515 out-of-bikes station-minutes, reacting adds 70; one station with and without trucks"]];
  st.forEach(([a, b], i) => {
    const y = 1.65 + i * 1.22;
    badge(ctx, s, x, y, i + 1);
    txt(s, a, { x: x + 0.6, y: y - 0.02, w: w - 0.6, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.6, y: y + 0.35, w: w - 0.6, h: 0.85, fontSize: 13.5, color: ctx.C.text1 });
  });
  return s;
}

function dFleet(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "REBALANCING VALUE", "Same 10 trucks, 6.9× the out-of-bikes time prevented",
    "補車效益：把空站（借不到車）和滿站（還不了車）分開。看當下車數派車幾乎救不到空站，40 場裡 19 場比不派車還多；用 +60 分鐘預測派車少了 17,155 個空站分鐘，是 6.9 倍，40 場贏 32 場。派車名單 K=50 找到的空站分鐘是 persistence 的 1.7 倍。這是重播，空站時離開的人看不到，所以是上限估計。");
  chartTitle(ctx, s, M, 1.6, 7.9, "Station-minutes prevented vs no trucks, thousands", "10 trucks × 20 bikes, 40 scenes on test days; only the forecast differs");
  fleetChart(ctx, s, M, 2.2, 7.9, 4.25);
  const x = M + 8.3, w = CW - 8.3;
  [["6.9×", "out-of-bikes time prevented vs reacting (17,155 vs 2,475 station-min), 32 of 40 scenes"], ["19 / 40", "scenes where reacting to the current count leaves more out-of-bikes time than no trucks"],
   ["1.7×", "empty minutes found by a 50-station warning list vs persistence (22.6% vs 13.5%)"]].forEach(([b, l], i) => stat(ctx, s, x, 1.75 + i * 1.6, w, b, l, { lh: 0.85 }));
  foot(ctx, s, "Upper estimate: riders turned away at empty stations are not in the data. Oracle = same greedy rule with the true future, a reference point, not a ceiling.");
  return s;
}

function dTake(ctx, sec) {
  const s = slide(ctx, "DARK", sec, "TAKEAWAYS", "Context helps, a graph adds little, and forecasts pay off in dispatch",
    "收尾：三個結論。接著開放問答。");
  const t = ["Calendar, location and station habits cut +60 min bike error from 2.53 (history only) to 2.28",
    "ST-GNN lands in the same place (−22 to −24% at +60 min); the graph itself adds about 1%",
    "Dispatching on the +60 min forecast prevents 6.9× the out-of-bikes time of reacting, with the same trucks"];
  txt(s, t.map((x, i) => ({ text: x, options: { bullet: { type: "number" }, breakLine: i < t.length - 1 } })), { x: 0.8, y: 4.0, w: 11.7, h: 2.4, fontSize: 18, color: "FFFFFF", paraSpaceAfter: 12 });
  return s;
}

function dBackup(ctx, sec) {
  const s = slide(ctx, "DARK", sec, "BACKUP", "Backup slides for Q&A");
  s.addText("Data and splits · LightGBM method, layers, scenarios · ST-GNN method, what helped, error · dispatch lists", { placeholder: "sub" });
  return s;
}

// ---------- build
async function buildVideo() {
  const ctx = newDeck("Project_G6");
  const p = ctx.pres;
  p.addSection({ title: "Opening" });
  sTitle(ctx, "Opening", "FINAL PRESENTATION · BIG DATA ANALYTICS · FALL 2026", "Forecasts, ablations and rebalancing value: what we built since Dec 2",
    "第 1 頁：題目、組別、組員。");
  sSinceDec2(ctx, "Opening");
  p.addSection({ title: "Data" });
  sDataSplit(ctx, "Data");
  p.addSection({ title: "LightGBM" });
  sModel(ctx, "LightGBM"); sMain(ctx, "LightGBM"); sLayers(ctx, "LightGBM"); sScen(ctx, "LightGBM");
  p.addSection({ title: "ST-GNN" });
  sGnnMethod(ctx, "ST-GNN"); sGnnResults(ctx, "ST-GNN"); sGnnWhat(ctx, "ST-GNN"); sGnnDiag(ctx, "ST-GNN");
  p.addSection({ title: "Rebalancing" });
  sTopK(ctx, "Rebalancing"); sFleet(ctx, "Rebalancing");
  p.addSection({ title: "Closing" });
  sConclude(ctx, "Closing"); sWork(ctx, "Closing"); sRefs(ctx, "Closing");
  const f = `${OUT}/Project_G6${process.env.SUFFIX || ""}.pptx`;
  await p.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  console.log("wrote", f);
}

async function buildDemo() {
  const ctx = newDeck("G6 demo session");
  const p = ctx.pres;
  p.addSection({ title: "Talk (5 min)" });
  sTitle(ctx, "Talk (5 min)", "DEMO SESSION · DEC 23, 2026", "What we built since the Dec 2 progress update", "開場：題目、組別、組員。");
  dSince(ctx, "Talk (5 min)");
  sMain(ctx, "Talk (5 min)", "結果一分鐘：三個時距都贏 baseline，越遠贏越多。+60 分鐘誤差少 20%，空站 PR-AUC 0.24 到 0.42。");
  sGnnResults(ctx, "Talk (5 min)", "ST-GNN 一分鐘：鎮成的圖模型在自己的測試期（整個 11 月）比 persistence 少 24%（+60 分鐘）、33%（+120 分鐘），還給出預測區間。換架構都在 ±1% 內，圖本身大約 1%，真正有效的是處理過度擬合。兩邊測試期不同，所以比相對 persistence 的降幅。");
  dDemo(ctx, "Talk (5 min)");
  dFleet(ctx, "Talk (5 min)");
  dTake(ctx, "Talk (5 min)");
  p.addSection({ title: "Backup" });
  dBackup(ctx, "Backup");
  sDataSplit(ctx, "Backup"); sModel(ctx, "Backup"); sLayers(ctx, "Backup"); sScen(ctx, "Backup"); sGnnMethod(ctx, "Backup"); sGnnWhat(ctx, "Backup"); sGnnDiag(ctx, "Backup"); sTopK(ctx, "Backup");
  const f = `${OUT}/G6_demo_session${process.env.SUFFIX || ""}.pptx`;
  await p.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  console.log("wrote", f);
}

(async () => { await buildVideo(); await buildDemo(); })().catch((e) => { console.error(e); process.exit(1); });
