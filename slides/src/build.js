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
    "期中提到的三個挑戰：資料只有三週、cron 時間不準、天氣點太少，現在都解決了。另外依照老師的建議，新增了補車效益評估，在第 12、13 頁。題目本身沒有變。");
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
  txt(s, [{ text: "Added after the instructor's feedback:  ", options: { bold: true, color: ctx.C.text2 } },
    { text: "does a better forecast make rebalancing better? → Top-K dispatch lists and a 10-truck fleet simulation (slides 12–13)." }],
    { x: M + 0.3, y: 5.85, w: CW - 0.6, h: 0.85, fontSize: 15, valign: "middle", color: ctx.C.text1 });
  return s;
}

function sData(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "DATA AT SCALE", "A full year of records, but only the last 3 months are dense",
    "資料改成 TDX 一整年，總共 2.97 億筆。但取樣密度分三段：12 月到 3 月中每站每天只有 20 到 48 筆，中間間隔約 10 分鐘，不夠預測 15 分鐘後；3 月中到 8 月約 2 分鐘一筆，我們拿來算站點長期特性；8 月 30 日之後每分鐘一筆，用來訓練和測試。");
  const st = [["297 M", "station records, Nov 30, 2025 – Nov 29, 2026 (TDX)"], ["1,828", "stations on the 5-min grid (Aug 30 – Nov 29)"], ["15.2 M", "model rows: station × decision time every 15 min, Sep – Nov"]];
  st.forEach(([b, l], i) => stat(ctx, s, M + i * 4.1, 1.6, 3.8, b, l));
  txt(s, "Records per station per day", { x: M, y: 3.15, w: 6, h: 0.3, fontSize: 15, bold: true, color: ctx.C.text2 });
  txt(s, "Nov 30, 2025", { x: M, y: 3.5, w: 2, h: 0.28, fontSize: 12, color: ctx.C.accent6 });
  txt(s, "Nov 29, 2026", { x: W - M - 2, y: 3.5, w: 2, h: 0.28, fontSize: 12, color: ctx.C.accent6, align: "right" });
  const segs = [
    [105, "C9CED6", "Dec – mid-Mar", ctx.C.text2, "~20–48 records / station / day", "median gap 10 min", "→ too coarse for +15 min targets; not used"],
    [168, "9ED6D3", "mid-Mar – Aug", ctx.C.text2, "~150–245 records / station / day", "median gap 2 min", "→ station profiles (layer P), Mar 15 – Aug 29"],
    [91, "008F8A", "Aug 30 – Nov 29", "FFFFFF", "every minute (~1,500 / day)", "", "→ modeling: train · validation · test"],
  ];
  let x = M;
  segs.forEach(([d, fill, lab, lc, a, b, c]) => {
    const w = CW * d / 364;
    s.addShape(ctx.pres.shapes.RECTANGLE, { x, y: 3.85, w: w - 0.04, h: 0.55, fill: { color: fill }, line: { color: fill }, objectName: on("seg") });
    txt(s, lab, { x: x + 0.12, y: 3.85, w: w - 0.2, h: 0.55, fontSize: 14, bold: true, color: lc, valign: "middle" });
    txt(s, [{ text: a, options: { breakLine: true } }, ...(b ? [{ text: b, options: { breakLine: true } }] : []), { text: c, options: { bold: true, color: ctx.C.text2 } }],
      { x: x + 0.12, y: 4.55, w: w - 0.25, h: 1.4, fontSize: 14, color: ctx.C.text1, paraSpaceAfter: 4 });
    x += w;
  });
  foot(ctx, s, "Sampling density from the processed TDX parquet files; the grid keeps a record from the next 5-min mark and carries it forward at most 30 min.");
  return s;
}

function sLeakage(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "NO-LEAKAGE RULES", "Every feature uses only what was known at decision time",
    "所有特徵都只用決策當下已經知道的資料。格點用無條件進位，天氣觀測用整點結束時間，ECMWF 預報在發布後 6 小時 12 分鐘才能用。切分是時間序：訓練 9/1 到 11/7，驗證 11/8 到 14，測試 11/15 到 29。");
  const boxes = [["Raw records", "irregular TDX timestamps per station"], ["5-min grid", "a record counts from the next 5-min mark; carried ≤ 30 min"],
    ["Features at t", "a decision every 15 min, using only data stamped ≤ t"], ["Targets at t + h", "bikes, occupancy, empty, full at h = 15 / 30 / 60 min"]];
  const bw = 2.68, gap = (CW - 4 * bw) / 3;
  boxes.forEach(([a, b], i) => {
    const x = M + i * (bw + gap);
    card(ctx, s, x, 1.65, bw, 1.45, i === 3 ? TINT : null);
    txt(s, a, { x: x + 0.2, y: 1.8, w: bw - 0.4, h: 0.35, fontSize: 16, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.2, y: 2.2, w: bw - 0.4, h: 0.85, fontSize: 14, color: ctx.C.text1 });
    if (i < 3) s.addShape(ctx.pres.shapes.RIGHT_ARROW, { x: x + bw + gap / 2 - 0.16, y: 2.25, w: 0.32, h: 0.26, fill: { color: ctx.C.accent6 }, line: { color: ctx.C.accent6 }, objectName: on("arrow") });
  });
  const cw = (CW - 0.3) / 2;
  [["Weather without hindsight", "Observations are stamped at the end of their hour. ECMWF forecasts become usable only 6 h 12 min after each model run, so the model sees forecasts issued 8–13 h earlier."],
   ["Tuning without the test set", "Early stopping and the F1 thresholds use the validation week only. A row is kept only if its target time falls in the same split."]].forEach(([a, b], i) => {
    const x = M + i * (cw + 0.3);
    card(ctx, s, x, 3.35, cw, 1.6);
    txt(s, a, { x: x + 0.25, y: 3.5, w: cw - 0.5, h: 0.35, fontSize: 16, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.25, y: 3.9, w: cw - 0.5, h: 1.0, fontSize: 14, color: ctx.C.text1 });
  });
  txt(s, "Chronological split", { x: M, y: 5.2, w: 4, h: 0.3, fontSize: 15, bold: true, color: ctx.C.text2 });
  const sp = [[68, ctx.C.accent1, "Train", "FFFFFF"], [7, ctx.C.accent2, "Val", "FFFFFF"], [15, ctx.C.text2, "Test", "FFFFFF"]];
  let x = M;
  sp.forEach(([d, col, lab, lc], i) => {
    const w = CW * d / 90;
    s.addShape(ctx.pres.shapes.RECTANGLE, { x, y: 5.6, w: w - 0.04, h: 0.5, fill: { color: col }, line: { color: col }, objectName: on("split") });
    if (lab) txt(s, lab, { x: x + 0.12, y: 5.6, w: w - 0.2, h: 0.5, fontSize: 14, bold: true, color: lc, valign: "middle" });
    x += w;
  });
  txt(s, [{ text: "Train ", options: { bold: true, color: ctx.C.accent1 } }, { text: "Sep 1 – Nov 7 · 11.6 M rows      " },
    { text: "Validation ", options: { bold: true, color: ctx.C.accent2 } }, { text: "Nov 8 – 14 · 1.2 M rows      " },
    { text: "Test ", options: { bold: true, color: ctx.C.text2 } }, { text: "Nov 15 – 29 · 2.4 M rows" }],
    { x: M, y: 6.2, w: CW, h: 0.32, fontSize: 14, color: ctx.C.text1 });
  return s;
}

function sModel(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "WHAT IS NEW IN THE MODEL", "A new layer learns each station's habits from earlier months",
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
  const s = slide(ctx, "CONTENT", sec, "MAIN RESULTS · TEST SET NOV 15 – 29", "The final model beats every baseline, and the gap grows with the horizon",
    notes || "主要結果：三個時距都贏所有 baseline。看得越遠贏越多，+60 分鐘車數誤差比 persistence 少 20%，空站 PR-AUC 從 0.24 到 0.42。線性模型在 +15 分鐘的 MAE 甚至輸給 persistence。");
  mainCharts(ctx, s, M, 4.75);
  const x = M + 2 * 4.75 + 0.6, w = CW - 2 * 4.75 - 0.6;
  [["−20%", "bike MAE at +60 min vs persistence (2.84 → 2.28)"], ["+0.18", "empty PR-AUC at every horizon (+60 min: 0.24 → 0.42)"],
   ["+0.18", "full-station PR-AUC at +15 and +30 min; +0.17 at +60 min"]].forEach(([b, l], i) => stat(ctx, s, x, 1.7 + i * 1.55, w, b, l, { lh: 0.8 }));
  foot(ctx, s, "2.4 M station × time rows per horizon. Historical average not drawn (MAE 4.26 bikes, empty PR-AUC 0.24 at every horizon).");
  return s;
}

function sAblation(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "ABLATION RESULTS · M0 → M5", "Calendar, location and station habits help; weather adds nothing overall",
    "消融實驗結果（期中只有設計）：每次加一層。分類任務上日曆和地理捷運貢獻最大；車數誤差上站點長期特性 P 最大；天氣整體是負的，鄰近站在 +60 分鐘有一點幫助。注意增益會受加入順序影響。");
  const L = ["Calendar", "Geo & MRT", "Weather", "Neighbors", "Station profile"];
  chartTitle(ctx, s, M, 1.6, 7.3, "Empty-station PR-AUC gain when the layer is added", "absolute points, by horizon");
  s.addChart(ctx.pres.charts.BAR, [
    { name: "+15 min", labels: L, values: [0.0156, 0.0088, -0.0010, 0.0014, 0.0112] },
    { name: "+30 min", labels: L, values: [0.0193, 0.0129, -0.0014, 0.0023, 0.0153] },
    { name: "+60 min", labels: L, values: [0.0219, 0.0206, -0.0017, 0.0047, 0.0159] }],
    { x: M, y: 2.2, w: 7.3, h: 4.25, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 70, chartColors: [HX.t1, HX.t2, HX.t3], valAxisLabelFormatCode: "0.000", valAxisMinVal: -0.005, valAxisMaxVal: 0.025, valAxisMajorUnit: 0.005 }) });
  const x2 = M + 7.65, w2 = CW - 7.65;
  chartTitle(ctx, s, x2, 1.6, w2, "Bike MAE reduction at +60 min", "bikes, higher is better");
  s.addChart(ctx.pres.charts.BAR, [{ name: "MAE reduction", labels: L, values: [0.0542, 0.0621, -0.0065, 0.0053, 0.1119] }],
    { x: x2, y: 2.2, w: w2, h: 4.25, objectName: on("chart"), ...chartBase({ barDir: "bar", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [HX.teal], showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 11, valAxisHidden: true, valGridLine: { style: "none" }, catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -0.045, valAxisMaxVal: 0.13 }) });
  foot(ctx, s, "Each layer is added on top of the previous ones (M0 history → M1 → … → M5), same settings and split, so gains depend on the order.");
  return s;
}

function sLoo(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LEAVE-ONE-OUT AND FEATURE IMPORTANCE", "Calendar and location are irreplaceable; neighbors matter most at +60 min",
    "Leave-one-out：從 M4 拿掉一層。拿掉日曆或地理捷運損失最大，代表其他層取代不了；拿掉天氣幾乎沒差。右邊是最終模型 +60 分鐘的特徵重要度：回歸以站點長期特性為主，空站和滿站分類則以歷史為主，鄰近站在滿站模型佔 27%。");
  const L = ["Calendar", "Geo & MRT", "Weather", "Neighbors"];
  chartTitle(ctx, s, M, 1.6, 6.0, "Empty PR-AUC lost when one layer is removed from M4", "absolute points, by horizon");
  s.addChart(ctx.pres.charts.BAR, [
    { name: "+15 min", labels: L, values: [0.0148, 0.0065, -0.0012, 0.0014] },
    { name: "+30 min", labels: L, values: [0.0194, 0.0098, -0.0008, 0.0023] },
    { name: "+60 min", labels: L, values: [0.0303, 0.0159, 0.0001, 0.0047] }],
    { x: M, y: 2.2, w: 6.0, h: 4.25, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 70, chartColors: [HX.t1, HX.t2, HX.t3], valAxisLabelFormatCode: "0.000", valAxisMinVal: -0.005, valAxisMaxVal: 0.035, valAxisMajorUnit: 0.005 }) });
  const x2 = M + 6.35, w2 = CW - 6.35;
  chartTitle(ctx, s, x2, 1.6, w2, "Share of split gain by layer, final model at +60 min", "Other = calendar + geo/MRT + weather");
  const T = ["Occupancy (regression)", "Empty", "Full"];
  s.addChart(ctx.pres.charts.BAR, [
    { name: "History", labels: T, values: [0.284, 0.621, 0.589] },
    { name: "Station profile", labels: T, values: [0.336, 0.122, 0.084] },
    { name: "Neighbors", labels: T, values: [0.040, 0.181, 0.268] },
    { name: "Other", labels: T, values: [0.340, 0.076, 0.060] }],
    { x: x2, y: 2.2, w: w2, h: 4.25, objectName: on("chart"), ...chartBase({ barDir: "bar", barGrouping: "percentStacked", barGapWidthPct: 50, chartColors: [HX.gray, HX.teal, HX.amber, HX.indigo], showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: "0%", dataLabelColor: "FFFFFF", dataLabelFontSize: 11, catAxisOrientation: "maxMin", valAxisLabelFormatCode: "0%" }) });
  foot(ctx, s, "Leave-one-out uses M4 (layers A–E) so each layer is tested against all the others; importance = share of total LightGBM split gain.");
  return s;
}

function sScen(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "SCENARIO ANALYSIS · +60 MIN", "Weather pays off only in rain; MRT areas and rush hours are hardest",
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
  const s = slide(ctx, "CONTENT", sec, "ST-GNN", "[陳鎮成] ST-GNN: one-line finding goes here",
    "這一頁由鎮成填寫。只寫跟期中計畫不同、或實際做出來的部分。");
  s.addShape(ctx.pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 1.65, w: CW, h: 4.95, fill: { color: "FAFBFC" }, line: { color: "B8C0CC", dashType: "dash", width: 1.25 }, rectRadius: 0.08, objectName: on("placeholder") });
  const t = ["To be filled by 陳鎮成 (only what is new since Dec 2):", "Graph: how edges are defined (distance kNN, shared MRT, or correlation)",
    "Temporal encoder and spatial layer actually used", "Inputs and windows: train ≤ Nov 7, validation Nov 8–14, test Nov 15–29 (same as LightGBM)",
    "Graph ablation: GRU only (no graph) vs with graph", "Where the graph helps: new stations, dense areas, +60 min"];
  txt(s, t.map((x, i) => ({ text: x, options: { bullet: i > 0, bold: i === 0, breakLine: i < t.length - 1 } })),
    { x: M + 0.5, y: 2.0, w: CW - 1, h: 4.2, fontSize: 16, color: "5B6573", paraSpaceAfter: 8 });
  return s;
}

function sGnnCompare(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN VS LIGHTGBM", "ST-GNN vs LightGBM on the same test fortnight",
    "鎮成用同一個測試期（11/15 到 29）、同樣的指標，把 ST-GNN 欄位填上。車隊模擬用 fleet_sim.py 跑同一套設定。");
  const hdr = ["Metric (test Nov 15–29)", "Persistence", "LightGBM final", "ST-GNN"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: "12263A" } } }));
  const rows = [["Bike MAE +15 / +30 / +60 min", "1.27 / 1.92 / 2.84", "1.19 / 1.69 / 2.28"], ["Empty PR-AUC +15 / +30 / +60 min", "0.461 / 0.342 / 0.240", "0.646 / 0.526 / 0.423"],
    ["Full PR-AUC +15 / +30 / +60 min", "0.426 / 0.293 / 0.178", "0.606 / 0.474 / 0.352"], ["Fleet sim: fewer stockout minutes vs no trucks (+60 forecast)", "2.26%", "4.19%"]];
  s.addTable([hdr, ...rows.map((r, i) => [...r, "[to fill]"].map((t, j) => ({ text: t, options: { fill: { color: i % 2 ? "FFFFFF" : "F1F4F7" }, align: j ? "center" : "left", color: j === 3 ? "8A94A6" : "1B2533", italic: j === 3, bold: j === 2 } })))],
    { x: M, y: 1.75, w: CW, colW: [4.6, 2.4, 2.6, CW - 9.6], fontSize: 15, border: { type: "none" }, rowH: 0.62, margin: [0.06, 0.12, 0.06, 0.12], objectName: on("table") });
  s.addShape(ctx.pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 5.15, w: CW, h: 1.3, fill: { color: "FAFBFC" }, line: { color: "B8C0CC", dashType: "dash", width: 1.25 }, rectRadius: 0.08, objectName: on("placeholder") });
  txt(s, "[陳鎮成] Takeaway: where ST-GNN wins or ties, and why (fill after running the same test period and fleet_sim.py)",
    { x: M + 0.3, y: 5.15, w: CW - 0.6, h: 1.3, fontSize: 16, italic: true, color: "5B6573", valign: "middle" });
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
  const P = ["Persistence", "LightGBM +15", "LightGBM +30", "LightGBM +60", "Oracle +15", "Oracle +30", "Oracle +60"];
  const v = [0.0226, 0.0293, 0.0360, 0.0419, 0.0334, 0.0391, 0.0407];
  const pick = (idx) => v.map((a, i) => (idx.includes(i) ? a : 0));
  s.addChart(ctx.pres.charts.BAR, [
    { name: "Persistence", labels: P, values: pick([0]) }, { name: "LightGBM final", labels: P, values: pick([1, 2, 3]) },
    { name: "Oracle (same rule, true future)", labels: P, values: pick([4, 5, 6]) }],
    { x, y, w, h, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "stacked", barGapWidthPct: 45, chartColors: [HX.gray, HX.teal, HX.indigo], showValue: true, dataLabelPosition: "inEnd", dataLabelFormatCode: "0.00%;-0.00%;;", dataLabelColor: "FFFFFF", dataLabelFontSize: 11, valAxisLabelFormatCode: "0%", valAxisMaxVal: 0.05, valAxisMajorUnit: 0.01, catAxisLabelFontSize: 11 }) });
}

function sFleet(ctx, sec, notes) {
  const s = slide(ctx, "CONTENT", sec, "REBALANCING VALUE ② · FLEET SIMULATION", "Same 10 trucks, 1.85× the benefit when dispatch follows the forecast",
    notes || "補車評估二：沿用組員的 Greedy 車隊模擬，10 台車重播真實站況，只有預測來源不同。用 +60 分鐘預測派車，空站加滿站的時間比不派車少 4.19%，persistence 只少 2.26%，是 1.85 倍，40 場贏 33 場。Oracle 是同一個 Greedy 規則加上真實未來，但 Greedy 不是最佳解，所以 Oracle 不是上限。");
  card(ctx, s, M, 1.65, 4.25, 4.85, TINT);
  txt(s, "Replay setup", { x: M + 0.25, y: 1.8, w: 3.8, h: 0.35, fontSize: 17, bold: true, color: ctx.C.text2 });
  const b = ["10 trucks × 20 bikes, 20 km/h, road factor 1.3", "Handling 2 min + 0.5 min per bike; trips ≤ 30 min; ≤ 150 km per scene",
    "Every 15 min: Greedy jobs by bikes moved per minute, from stations forecast > 80% full to < 20%, toward 50%",
    "40 scenes: 15 test days × 07:00 / 12:00 / 17:00 (3.5 h each), less 5 with data gaps", "Only the forecast differs between policies"];
  txt(s, b.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < b.length - 1 } })), { x: M + 0.25, y: 2.25, w: 3.8, h: 4.15, fontSize: 14, color: ctx.C.text1, paraSpaceAfter: 6 });
  const x2 = M + 4.55, w2 = CW - 4.55;
  chartTitle(ctx, s, x2, 1.6, w2, "Fewer station-minutes empty or full than with no trucks", "all 40 scenes");
  fleetChart(ctx, s, x2, 2.15, w2, 3.25);
  const sw = (w2 - 0.4) / 3;
  [["1.85×", "persistence's benefit: 4.19% vs 2.26%"], ["33 / 40", "scenes where LightGBM +60 beats persistence"], ["4.6% vs 1.5%", "07:00 peak: LightGBM +60 vs persistence"]]
    .forEach(([bg, l], i) => stat(ctx, s, x2 + i * (sw + 0.2), 5.5, sw, bg, l, { size: 26, lh: 0.5 }));
  foot(ctx, s, "Oracle = the same greedy rule fed the true future. Greedy is a heuristic, so the oracle is a reference point, not a ceiling.");
  return s;
}

function sConclude(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "DEMO AND CONCLUSIONS", "Forecasts that riders and rebalancing crews can act on",
    "Demo 是測試日的重播網頁：先看預測，再揭曉實際結果，還有 A 到 B 行程檢查、派車名單和調度車動畫。結論三點，限制兩點。");
  s.addImage({ path: path.join(IMG, "demo_main.png"), x: M, y: 1.65, w: 6.55, h: 6.55 * 1696 / 2680, objectName: on("demo") });
  txt(s, "Replay web page on held-out test days: the forecast is shown first, then “Reveal actual”; trip check A → B, dispatch list, fleet animation.",
    { x: M, y: 5.88, w: 6.55, h: 0.7, fontSize: 12, color: "5B6573" });
  const x = M + 6.9, w = CW - 6.9;
  txt(s, "What we found", { x, y: 1.65, w, h: 0.35, fontSize: 18, bold: true, color: ctx.C.text2 });
  const f = ["Context beyond past counts helps: calendar, location and station habits cut +60 min bike error from 2.53 (history only) to 2.28",
    "Weather is not a general signal: it helps only when it rains (+0.029 empty PR-AUC)",
    "Better forecasts give better dispatch: the same 10 trucks reach 1.85× persistence's benefit, and looking further ahead helps most"];
  f.forEach((t, i) => { badge(ctx, s, x, 2.15 + i * 1.05, i + 1); txt(s, t, { x: x + 0.6, y: 2.12 + i * 1.05, w: w - 0.6, h: 0.95, fontSize: 14, color: ctx.C.text1 }); });
  txt(s, "Limits", { x, y: 5.4, w, h: 0.35, fontSize: 18, bold: true, color: ctx.C.text2 });
  const l = ["Replayed history already contains the operator's own rebalancing", "Demand lost at empty stations is not observed: effects are in station-minutes, not riders"];
  txt(s, l.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < l.length - 1 } })), { x, y: 5.8, w, h: 0.9, fontSize: 14, color: ctx.C.text1, paraSpaceAfter: 4 });
  return s;
}

function sWork(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "WORK DISTRIBUTION", "Work distribution",
    "分工頁：每位組員填自己負責的部分。");
  const hdr = ["Member", "Student ID", "Main contribution"].map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: "12263A" } } }));
  const work = { "陳鎮成": "ST-GNN model [details to fill]" };
  s.addTable([hdr, ...MEMBERS.map(([n, id], i) => [n, id, work[n] || "[to fill]"].map((t, j) => ({ text: t, options: { fill: { color: i % 2 ? "FFFFFF" : "F1F4F7" }, color: j === 2 && !work[n] ? "8A94A6" : "1B2533", italic: j === 2 && !work[n] } })))],
    { x: M, y: 1.75, w: CW, colW: [2.2, 2.2, CW - 4.4], fontSize: 16, border: { type: "none" }, rowH: 0.72, margin: [0.06, 0.15, 0.06, 0.15], objectName: on("table") });
  txt(s, "Work areas: data collection and processing · feature engineering · LightGBM, ablation and demo · ST-GNN · rebalancing evaluation · slides and video",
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
    "OpenStreetMap contributors. Street and river base map used in the demo (ODbL)."];
  txt(s, r.map((t, i) => ({ text: t, options: { bullet: { type: "number" }, breakLine: i < r.length - 1 } })), { x: M, y: 1.7, w: CW, h: 4.8, fontSize: 14, color: ctx.C.text1, paraSpaceAfter: 10 });
  return s;
}

// ---------- demo-session-only slides
function dSince(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "SINCE THE DEC 2 PROGRESS UPDATE", "Since Dec 2, in four numbers",
    "開場 30 秒：期中之後做了什麼。資料從三週變成一整年；+60 分鐘的誤差比 persistence 少 20%；空站偵測 PR-AUC 從 0.24 到 0.42；依老師建議做的補車模擬，效益是 persistence 的 1.85 倍。");
  const st = [["297 M", "station records, one full year (TDX), replacing 3 weeks of self-collected data"], ["−20%", "bike count error at +60 min vs persistence (2.84 → 2.28 bikes)"],
    ["0.42", "empty-station PR-AUC at +60 min (persistence: 0.24)"], ["1.85×", "rebalancing benefit vs persistence with the same 10 trucks (instructor's request)"]];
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
  const s = slide(ctx, "CONTENT", sec, "LIVE DEMO", "Replaying held-out test days: forecast first, then the truth",
    "這頁切到網頁現場操作。順序：選 11/24、拖到早上 8 點、看 +60 分鐘紅點；按 Reveal 揭曉；行程檢查 臺北車站到中正紀念堂；最後切換 Persistence 和 LightGBM 的車隊動畫。網頁要事先在本機開好，不依賴網路。");
  s.addImage({ path: path.join(IMG, "demo_main.png"), x: M, y: 1.65, w: 7.6, h: 7.6 * 1696 / 2680, objectName: on("demo") });
  const x = M + 7.95, w = CW - 7.95;
  const st = [["Pick a day and time", "Nov 24 (workday, rain) at 08:00, look ahead +60 min: red = likely empty, blue = likely full"],
    ["Reveal actual", "See which stations really ran out, and score the dispatch list against the fewest-bikes baseline"],
    ["Trip check A → B", "Taipei Main Station → CKS Memorial Hall: bikes at A and docks at B at arrival"],
    ["Fleet simulation", "Switch Persistence ↔ LightGBM +60 and watch the trucks' routes and the stockout curve"]];
  st.forEach(([a, b], i) => {
    const y = 1.65 + i * 1.22;
    badge(ctx, s, x, y, i + 1);
    txt(s, a, { x: x + 0.6, y: y - 0.02, w: w - 0.6, h: 0.35, fontSize: 16, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.6, y: y + 0.35, w: w - 0.6, h: 0.85, fontSize: 14, color: ctx.C.text1 });
  });
  return s;
}

function dFleet(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "REBALANCING VALUE", "Same 10 trucks, 1.85× the benefit when dispatch follows the forecast",
    "補車效益：派車名單 K=50 時找到的空站分鐘是 persistence 的 1.7 倍；車隊模擬效益是 1.85 倍，40 場贏 33 場。Oracle 不是上限，因為 Greedy 規則本身不是最佳解。");
  chartTitle(ctx, s, M, 1.6, 7.9, "Fleet replay: fewer station-minutes empty or full than with no trucks", "10 trucks × 20 bikes, 40 scenes on test days; only the forecast differs");
  fleetChart(ctx, s, M, 2.2, 7.9, 4.25);
  const x = M + 8.3, w = CW - 8.3;
  [["1.85×", "persistence's benefit (4.19% vs 2.26%), winning 33 of 40 scenes"], ["1.7×", "empty minutes found by a 50-station dispatch list vs persistence (22.6% vs 13.5%)"],
   ["≈ oracle", "LightGBM +60 matches the same greedy rule fed the true future (4.07%)"]].forEach(([b, l], i) => stat(ctx, s, x, 1.75 + i * 1.6, w, b, l, { lh: 0.85 }));
  foot(ctx, s, "Oracle = the same greedy rule with the true future; greedy is a heuristic, so the oracle is a reference point, not a ceiling.");
  return s;
}

function dTake(ctx, sec) {
  const s = slide(ctx, "DARK", sec, "TAKEAWAYS", "Context helps, weather only in rain, and forecasts pay off in dispatch",
    "收尾：三個結論。接著開放問答。");
  const t = ["Calendar, location and station habits cut +60 min bike error from 2.53 (history only) to 2.28",
    "Weather helps only when it rains (+0.029 empty PR-AUC); on dry days it adds nothing",
    "Dispatching on the +60 min forecast gives 1.85× persistence's benefit with the same trucks"];
  txt(s, t.map((x, i) => ({ text: x, options: { bullet: { type: "number" }, breakLine: i < t.length - 1 } })), { x: 0.8, y: 4.0, w: 11.7, h: 2.4, fontSize: 18, color: "FFFFFF", paraSpaceAfter: 12 });
  return s;
}

function dBackup(ctx, sec) {
  const s = slide(ctx, "DARK", sec, "BACKUP", "Backup slides for Q&A");
  s.addText("No-leakage rules · ablation · scenarios · dispatch lists", { placeholder: "sub" });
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
  p.addSection({ title: "Data and model" });
  sData(ctx, "Data and model"); sLeakage(ctx, "Data and model"); sModel(ctx, "Data and model");
  p.addSection({ title: "LightGBM results" });
  sMain(ctx, "LightGBM results"); sAblation(ctx, "LightGBM results"); sLoo(ctx, "LightGBM results"); sScen(ctx, "LightGBM results");
  p.addSection({ title: "ST-GNN" });
  sGnnMethod(ctx, "ST-GNN"); sGnnCompare(ctx, "ST-GNN");
  p.addSection({ title: "Rebalancing" });
  sTopK(ctx, "Rebalancing"); sFleet(ctx, "Rebalancing");
  p.addSection({ title: "Closing" });
  sConclude(ctx, "Closing"); sWork(ctx, "Closing"); sRefs(ctx, "Closing");
  const f = `${OUT}/Project_G6.pptx`;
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
  dDemo(ctx, "Talk (5 min)");
  dFleet(ctx, "Talk (5 min)");
  dTake(ctx, "Talk (5 min)");
  p.addSection({ title: "Backup" });
  dBackup(ctx, "Backup");
  sLeakage(ctx, "Backup"); sAblation(ctx, "Backup"); sLoo(ctx, "Backup"); sScen(ctx, "Backup"); sTopK(ctx, "Backup");
  const f = `${OUT}/G6_demo_session.pptx`;
  await p.writeFile({ fileName: f });
  await applyTheme(f, THEME);
  console.log("wrote", f);
}

(async () => { await buildVideo(); await buildDemo(); })().catch((e) => { console.error(e); process.exit(1); });
