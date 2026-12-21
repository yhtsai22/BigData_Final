// Builds the aligned G6 decks (LightGBM and ST-GNN on one protocol). The earlier decks: build.js.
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
  if (notes) s.addNotes((kicker && kicker.includes("PROVISIONAL") ? "【暫存數字：舊切分（測試 11/15–29）的 LightGBM 結果，新切分跑完後會替換】\n" : "") + notes);
  return s;
}


// =====================================================================================================
// Aligned deck: LightGBM (ours) and ST-GNN (陳鎮成) scored on the same protocol (the ST-GNN's test rows).
// LightGBM numbers are read at build time from lgbm_aligned/results (train_B.py, analyze_B.py, fleet_sim_B.py);
// ST-GNN numbers come from the team's reports (github.com/chester71206/youbike-gnn, gnn/reports, Dec 15).
// =====================================================================================================
const fs = require("fs");
const AL = process.env.AL_DIR || "C:/Users/sandy/Desktop/BigData/Project/lgbm_aligned/results";
const PV = process.env.PROVISIONAL ? " · PROVISIONAL NUMBERS" : "";
function csv(f) {
  const p = path.join(AL, f);
  if (!fs.existsSync(p)) return null;
  const [h, ...rows] = fs.readFileSync(p, "utf8").trim().split(/\r?\n/);
  const k = h.split(",");
  return rows.map((r) => { const v = r.split(","); return Object.fromEntries(k.map((c, i) => [c, v[i] === "" || isNaN(+v[i]) ? v[i] : +v[i]])); });
}
const MET = (csv("metrics_FINAL.csv") || []).concat(csv("metrics_ablation.csv") || []);
const met = (model, h, task, col) => { const r = MET.find((x) => x.model === model && x.h === h && x.task === task); return r && r[col] !== "" ? r[col] : null; };
const ABL = csv("tables/ablation_steps.csv"), LOO = csv("tables/leave_one_out.csv"), SCEN = csv("tables/scenarios_h60.csv");
const DISP = csv("tables/dispatch_all.csv"), DSET = csv("tables/dispatch_setup.csv"), FLEET = csv("tables/fleet_summary_FINAL.csv");
const SCENES = csv("fleet_scenes_FINAL.csv"), RIDER = csv("tables/rider_proactive.csv");
const ok = (x) => x !== null && x !== undefined && !Number.isNaN(x);
const f2 = (x, d = 2) => (ok(x) ? x.toFixed(d) : "–");
const pct = (x, d = 1) => (ok(x) ? (100 * x).toFixed(d) + "%" : "–");
const sgn = (x, d = 2) => (ok(x) ? (x >= 0 ? "+" : "−") + Math.abs(x).toFixed(d) : "–");
const fmtK = (x) => (ok(x) ? Math.round(x).toLocaleString("en-US") : "–");
const H4 = [15, 30, 60, 120], H4L = ["+15 min", "+30 min", "+60 min", "+120 min"];
const GNN = { persist: [1.289, 1.952, 2.871, 4.113], g4: [1.206, 1.692, 2.250, 2.846], ens: [1.165, 1.637, 2.173, 2.746], emptyAP15: 0.644 };
const LG = { fin: H4.map((h) => met("lgbm_FINAL", h, "reg", "mae_bikes")), finR: H4.map((h) => met("lgbm_FINAL", h, "reg", "mae_bikes_round")),
  per: H4.map((h) => met("persistence", h, "reg", "mae_bikes")), m0: H4.map((h) => met("lgbm_M0", h, "reg", "mae_bikes")) };
const cut = (a, b) => (ok(a) && ok(b) ? 1 - a / b : null);
const CONTRIB = { "陳鎮成": "ST-GNN: station graph, model, experiments, error diagnosis" };
const hdr = (cols) => cols.map((t) => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: "12263A" } } }));
function tbl(s, head, rows, o) {
  s.addTable([hdr(head), ...rows.map((r, i) => r.map((t, j) => ({ text: String(t), options: { fill: { color: i % 2 ? "FFFFFF" : "F1F4F7" }, align: j ? "right" : "left", ...(o.cell ? o.cell(i, j) : {}) } })))],
    { fontSize: o.fontSize || 13, color: "1B2533", border: { type: "none" }, rowH: o.rowH || 0.42, margin: [0.04, 0.08, 0.04, 0.08], objectName: on("table"), x: o.x, y: o.y, w: o.w, colW: o.colW });
}

// ---------- 1 title with the work distribution under each name
function aTitle(ctx, sec, kicker, sub, notes) {
  const s = slide(ctx, "DARK", sec, kicker, "Predicting Taipei YouBike Station Availability", notes);
  s.addText(sub, { placeholder: "sub" });
  txt(s, [{ text: "Group ID  ", options: { bold: true, color: "F2B300" } }, { text: "G6", options: { color: "FFFFFF" } }], { x: 0.8, y: 4.45, w: 4, h: 0.35, fontSize: 16 });
  const w = 3.85;
  MEMBERS.forEach(([n, id], i) => {
    const x = 0.8 + (i % 3) * (w + 0.1), y = 4.95 + Math.floor(i / 3) * 0.95;
    txt(s, `${id}  ${n}`, { x, y, w, h: 0.34, fontSize: 15, bold: true, color: "FFFFFF" });
    txt(s, CONTRIB[n] || "[contribution to fill]", { x, y: y + 0.34, w, h: 0.5, fontSize: 11.5, color: CONTRIB[n] ? "C9D3E0" : "8A94A6", italic: !CONTRIB[n] });
  });
  return s;
}

// ---------- 2 since Dec 2
function aSince(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "SINCE THE DEC 2 PROGRESS UPDATE", "The three challenges from Dec 2 are solved",
    "期中提到的三個挑戰：資料只有三週、cron 時間不準、天氣點太少，現在都解決了。期中之後做了兩個模型，用同一套評估方式比較：LightGBM 在第 4 到 6 頁，ST-GNN 在第 7 到 9 頁，第 10 到 12 頁正面比較；第 13、14 頁是依照老師建議做的補車效益評估。");
  txt(s, "Task (unchanged): forecast available bikes, free docks and empty / full risk for every Taipei YouBike 2.0 station, 15 to 120 min ahead.",
    { x: M, y: 1.55, w: CW, h: 0.5, fontSize: 15, color: "5B6573" });
  const items = [["Only ~3 weeks of self-collected data", "Switched to the TDX historical API: one full year, 297 M station records (Nov 30, 2025 – Nov 29, 2026)"],
    ["GitHub cron jitter gave an uneven time grid", "Every station resampled to one 5-min grid using only past records; a record counts only after its update time"],
    ["A 4-point weather grid misses local showers", "9 CWA CODiS stations (hourly) plus ECMWF forecasts; each bike station uses its nearest weather station"]];
  const w = (CW - 0.6) / 3;
  items.forEach(([a, b], i) => {
    const x = M + i * (w + 0.3), y = 2.2;
    card(ctx, s, x, y, w, 3.4); badge(ctx, s, x + 0.25, y + 0.25, i + 1);
    txt(s, "DEC 2 CHALLENGE", { x: x + 0.8, y: y + 0.33, w: w - 1, h: 0.3, fontSize: 11, bold: true, color: ctx.C.accent6, charSpacing: 1 });
    txt(s, a, { x: x + 0.25, y: y + 0.85, w: w - 0.5, h: 0.75, fontSize: 16, bold: true, color: ctx.C.text2 });
    txt(s, "NOW", { x: x + 0.25, y: y + 1.65, w: 2, h: 0.3, fontSize: 11, bold: true, color: ctx.C.accent1, charSpacing: 1 });
    txt(s, b, { x: x + 0.25, y: y + 1.95, w: w - 0.5, h: 1.35, fontSize: 14, color: ctx.C.text1 });
  });
  card(ctx, s, M, 5.85, CW, 0.85, TINT);
  txt(s, [{ text: "Added since Dec 2:  ", options: { bold: true, color: ctx.C.text2 } },
    { text: "two models on one evaluation protocol: LightGBM (4–6) and an ST-GNN (7–9), compared head to head (10–12), then the rebalancing value the instructor asked for (13–14)." }],
    { x: M + 0.3, y: 5.85, w: CW - 0.6, h: 0.85, fontSize: 15, valign: "middle", color: ctx.C.text1 });
  return s;
}

// ---------- 3 shared protocol
function aProtocol(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "DATA AND ONE EVALUATION PROTOCOL" + PV, "Both models are scored on the same 7.1 M test rows per horizon",
    "兩個模型用同一套評估方式。測試期是 11 月 1 日凌晨 2 點到 11 月 29 日晚上 9 點 50 分，每 10 分鐘一次，只算正常營運、現在的資料不超過 30 分鐘舊、目標時間的資料不超過 15 分鐘舊的站，這是鎮成 ST-GNN 的規則，LightGBM 照著對齊。驗證是 10 月。空站是車數等於 0，滿站是空位等於 0。檢查方式：照抄現況的誤差，我們算出來和鎮成的報告一致。LightGBM 用 6 到 9 月訓練，3 月中到 5 月算站點長期特性；ST-GNN 用去年 12 月到 9 月訓練。");
  const D = 365, X = (d) => M + 1.55 + (CW - 1.55) * d / D, Wd = (a, b) => (CW - 1.55) * (b - a) / D;
  const lab = (t, y) => txt(s, t, { x: M, y, w: 1.5, h: 0.42, fontSize: 13, bold: true, color: ctx.C.text2, valign: "middle" });
  const seg = (a, b, y, fill, t, tc) => {
    s.addShape(ctx.pres.shapes.RECTANGLE, { x: X(a), y, w: Wd(a, b) - 0.03, h: 0.42, fill: { color: fill }, line: { color: fill }, objectName: on("seg") });
    if (t) txt(s, t, { x: X(a) + 0.08, y, w: Math.max(Wd(a, b) - 0.12, 0.3), h: 0.42, fontSize: 11.5, bold: true, color: tc || "FFFFFF", valign: "middle" });
  };
  lab("Recording", 1.6);
  seg(0, 105, 1.6, "C9CED6", "Dec – mid-Mar: 20–48 rows / station / day", ctx.C.text2);
  seg(105, 273, 1.6, "9ED6D3", "mid-Mar – Aug: a row when bikes change", ctx.C.text2);
  seg(273, 365, 1.6, "5B6573", "Aug 30 on: every minute");
  lab("LightGBM", 2.2);
  seg(105, 183, 2.2, "E6F3F2", "station profile", ctx.C.accent1); seg(183, 305, 2.2, HX.teal, "train  Jun 1 – Sep 30");
  seg(305, 336, 2.2, HX.amber, "val"); seg(336, 365, 2.2, "12263A", "test");
  lab("ST-GNN", 2.8);
  seg(7, 305, 2.8, HX.indigo, "train  Dec 7, 2025 – Sep 30, 2026"); seg(305, 336, 2.8, HX.amber, "val"); seg(336, 365, 2.8, "12263A", "test");
  txt(s, "Nov 30, 2025", { x: X(0), y: 3.25, w: 2, h: 0.28, fontSize: 11, color: ctx.C.accent6 });
  txt(s, "Nov 29, 2026", { x: X(365) - 2, y: 3.25, w: 2, h: 0.28, fontSize: 11, color: ctx.C.accent6, align: "right" });
  const cw = (CW - 0.6) / 3;
  const cards = [["Same test rows", "Nov 1 02:00 – Nov 29 21:50, a forecast every 10 min; station in service at t and t + h; record at t ≤ 30 min old, target record ≤ 15 min old. Validation: October."],
    ["Same definitions", "Empty: bikes at t + h = 0. Full: free docks at t + h = 0. MAE in bikes; PR-AUC = average precision for empty / full."],
    ["Check: persistence matches", `Persistence MAE on our rows ${LG.per.map((x) => f2(x, 3)).join(" / ")} vs ${GNN.persist.join(" / ")} in the ST-GNN report (15 / 30 / 60 / 120 min).`]];
  cards.forEach(([a, b], i) => {
    const x = M + i * (cw + 0.3);
    card(ctx, s, x, 3.75, cw, 2.15, i === 2 ? TINT : null);
    txt(s, a, { x: x + 0.22, y: 3.88, w: cw - 0.44, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.22, y: 4.28, w: cw - 0.44, h: 1.55, fontSize: 13, color: ctx.C.text1 });
  });
  foot(ctx, s, "Both models only use data known at decision time: a record counts after its update time, weather after its hour, ECMWF runs once published. Test rows follow gnn/train4.py.", 6.15);
  return s;
}

// ---------- 4 LightGBM method
function aLgbMethod(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · METHOD", "66 features in six layers, one global model per horizon and task",
    "LightGBM：每個時距、每個任務（佔用率變化、空站、滿站）各一個全站共用的模型，共 12 個。66 個特徵分六層：歷史、日曆、地理與捷運、天氣、鄰近站、站點長期特性。站點長期特性 P 用 3 月 15 日到 5 月 31 日算，早於所有訓練資料。訓練抽 600 萬列，驗證集決定停止和門檻。");
  const L = [["A · History (20)", "bikes, docks and occupancy now; changes over 5–60 min; 60-min window stats; same time yesterday and last week"],
    ["B · Calendar (10)", "time of day, day of week, holidays, rush hours, whether the target time is an off-day"],
    ["C · Geo & MRT (11)", "capacity, position, distance to MRT exits and schools"],
    ["D · Weather (10)", "last-hour observations (rain, temperature, humidity, wind) and the published ECMWF forecast for t + h"],
    ["E · Neighbors (5)", "occupancy, recent change and empty / full share of the 5 nearest stations"],
    ["P · Station profile (10)", "each station's typical occupancy, empty and full share by workday / off-day × 15-min slot (Mar 15 – May 31)"]];
  const cw = (CW - 0.6) / 3;
  L.forEach(([a, b], i) => {
    const x = M + (i % 3) * (cw + 0.3), y = 1.65 + Math.floor(i / 3) * 1.75;
    card(ctx, s, x, y, cw, 1.55, i === 5 ? TINT : null);
    txt(s, a, { x: x + 0.22, y: y + 0.13, w: cw - 0.44, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.22, y: y + 0.52, w: cw - 0.44, h: 0.98, fontSize: 13, color: ctx.C.text1 });
  });
  txt(s, [{ text: "Training  ", options: { bold: true, color: ctx.C.text2 } },
    { text: "12 models (occupancy change with L1 loss, empty and full with binary loss) × 15 / 30 / 60 / 120 min; 6 M rows sampled from Jun 1 – Sep 30; early stopping and empty / full thresholds on October." }],
    { x: M, y: 5.25, w: CW, h: 0.6, fontSize: 14, color: ctx.C.text1 });
  foot(ctx, s, "Learning the change in occupancy (not the level) with L1 loss keeps the model honest when most 15-min changes are zero.", 6.2);
  return s;
}

// ---------- 5 LightGBM results
function aLgbResults(ctx, sec, notes) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · RESULTS · TEST NOV 1 – 29" + PV,
    `LightGBM cuts bike error ${pct(cut(LG.fin[2], LG.per[2]), 0)} at +60 min` + (ok(LG.fin[3]) ? ` and ${pct(cut(LG.fin[3], LG.per[3]), 0)} at +120 min` : ""),
    notes || "LightGBM 在共同測試期的結果：每個時距都贏照抄現況，看得越遠贏越多。右邊是空站偵測的 PR-AUC。");
  const per = H4.map((h) => met("persistence", h, "empty", "pr_auc")), fin = H4.map((h) => met("lgbm_FINAL", h, "empty", "pr_auc"));
  const m0e = H4.map((h) => met("lgbm_M0", h, "empty", "pr_auc"));
  const ser = [["Persistence", LG.per, per], ...(LG.m0.some(ok) ? [["LightGBM M0 (history only)", LG.m0, m0e]] : []), ["LightGBM final", LG.fin, fin]];
  const cols = ser.length === 3 ? [HX.gray, HX.amber, HX.teal] : [HX.gray, HX.teal];
  const lab = (a) => H4L.filter((_, i) => ok(a[i]));
  if (!LG.fin.some(ok)) { foot(ctx, s, "Results pending."); return s; }
  [[1, "Bike count error (MAE)", "bikes, lower is better", 1.0, 4.5, 0.5, "0.0"], [2, "Empty-station detection (PR-AUC)", "higher is better", 0.0, 0.8, 0.1, "0.0"]].forEach(([k, t, sub, mn, mx, mu, fm], i) => {
    const x = M + i * 5.0, w = 4.75;
    chartTitle(ctx, s, x, 1.6, w, t, sub);
    s.addChart(ctx.pres.charts.LINE, ser.map(([n, a, b]) => ({ name: n, labels: lab(k === 1 ? a : b), values: (k === 1 ? a : b).filter(ok) })), {
      x, y: 2.2, w, h: 4.15, objectName: on("chart"),
      ...chartBase({ chartColors: cols, lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: mn, valAxisMaxVal: mx, valAxisMajorUnit: mu, valAxisLabelFormatCode: fm }) });
  });
  const x = M + 10.15, w = CW - 10.15;
  [[pct(cut(LG.fin[2], LG.per[2]), 0).replace(/^/, "−"), `MAE at +60 min vs persistence (${f2(LG.per[2])} → ${f2(LG.fin[2])})`],
   [f2(fin[2], 2), `empty PR-AUC at +60 min (persistence ${f2(per[2], 2)})`],
   [f2(LG.finR[0], 3), "MAE at +15 min, rounded to whole bikes as the ST-GNN does"]].forEach(([b, l], i) => stat(ctx, s, x, 1.7 + i * 1.55, w, b, l, { lh: 0.8 }));
  foot(ctx, s, "Historical average (station × slot × day type) is far behind at every horizon (MAE ≈ 4.6 bikes at +15 min) and is not drawn.");
  return s;
}

// ---------- 6 LightGBM ablation table
function aLgbAblation(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "LIGHTGBM · ABLATION" + PV, "Station habits, calendar and neighbours help most; weather does not",
    "LightGBM 消融表。左邊是一層一層加上去（M0 只用歷史，到 M5 加上站點長期特性），右邊是從 M4 拿掉一層。消融用 200 萬列訓練，和主模型的 600 萬列不同，所以 M5 和 final 數字略有差異。");
  const vs = [["M0", "History"], ["M1", "+ Calendar"], ["M2", "+ Geo & MRT"], ["M3", "+ Weather"], ["M4", "+ Neighbors"], ["M5", "+ Station profile"]];
  const rows = vs.map(([m, n]) => [`${m}  ${n}`, f2(met(`lgbm_${m}`, 15, "reg", "mae_bikes"), 3), f2(met(`lgbm_${m}`, 30, "reg", "mae_bikes"), 3),
    f2(met(`lgbm_${m}`, 60, "reg", "mae_bikes"), 3), f2(met(`lgbm_${m}`, 60, "empty", "pr_auc"), 3), f2(met(`lgbm_${m}`, 60, "full", "pr_auc"), 3)]);
  chartTitle(ctx, s, M, 1.6, 7.3, "Adding one layer at a time", "bike MAE (lower is better) and PR-AUC at +60 min");
  tbl(s, ["Variant", "MAE +15", "MAE +30", "MAE +60", "Empty AP +60", "Full AP +60"], rows, { x: M, y: 2.2, w: 7.3, colW: [2.3, 0.95, 0.95, 0.95, 1.1, 1.05], fontSize: 13 });
  const x2 = M + 7.6, w2 = CW - 7.6;
  const lo = [["M4 (all of A–E)", "M4"], ["− Calendar", "M4-B"], ["− Geo & MRT", "M4-C"], ["− Weather", "M4-D"], ["− Neighbors", "M3"]];
  const base60 = met("lgbm_M4", 60, "reg", "mae_bikes"), baseE = met("lgbm_M4", 60, "empty", "pr_auc");
  const rows2 = lo.map(([n, m], i) => {
    const a = met(`lgbm_${m}`, 60, "reg", "mae_bikes"), e = met(`lgbm_${m}`, 60, "empty", "pr_auc");
    return [n, f2(a, 3), i ? sgn(ok(a) && ok(base60) ? a - base60 : null, 3) : "", f2(e, 3), i ? sgn(ok(e) && ok(baseE) ? e - baseE : null, 3) : ""];
  });
  chartTitle(ctx, s, x2, 1.6, w2, "Removing one layer from M4", "at +60 min; Δ vs M4");
  tbl(s, ["", "MAE", "Δ", "Empty AP", "Δ"], rows2, { x: x2, y: 2.2, w: w2, colW: [1.55, 0.85, 0.75, 0.85, 0.72], fontSize: 13 });
  foot(ctx, s, MET.some((r) => r.model === "lgbm_M0") ? "Ablation models use 2 M sampled training rows (final: 6 M); same split, test rows and settings otherwise."
    : "Ablation runs are still in progress; this table fills in when they finish.");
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
    { text: "the same TDX records and test rows as LightGBM (slide 3); one model for all 1,828 stations and every horizon from 5 to 120 min" }],
    { x: M, y: 5.95, w: CW, h: 0.4, fontSize: 13.5, color: ctx.C.text1 });
  foot(ctx, s, "Source: github.com/chester71206/youbike-gnn (gnn/graph.py, gnn/train4.py, gnn/reports/).");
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


// ---------- 8 ST-GNN results (same protocol)
function aGnnResults(ctx, sec, notes) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN · RESULTS · TEST NOV 1 – 29", "The graph model cuts error 24% at +60 min and 33% at +120 min",
    notes || "ST-GNN 的結果，和 LightGBM 同一批測試資料。單一模型 G4 和四個模型的集成都贏照抄現況，看得越遠贏越多：+60 分鐘少 24%，+120 分鐘少 33%。它輸出整個車數分布，p10 到 p90 區間涵蓋 87 到 90% 的真實值，空站 PR-AUC 在 +15 分鐘是 0.644。集成的選擇有一部分看過 11 月測試結果，可能略為樂觀。");
  chartTitle(ctx, s, M, 1.6, 9.5, "Bike count error (MAE)", "bikes, lower is better");
  s.addChart(ctx.pres.charts.LINE, [
    { name: "Persistence", labels: H4L, values: GNN.persist }, { name: "ST-GNN G4 (single model)", labels: H4L, values: GNN.g4 },
    { name: "ST-GNN 4-model ensemble", labels: H4L, values: GNN.ens }],
    { x: M, y: 2.2, w: 9.5, h: 4.15, objectName: on("chart"), ...chartBase({ chartColors: [HX.gray, HX.lgray, HX.indigo], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 7, valAxisMinVal: 1.0, valAxisMaxVal: 4.5, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: "0.0" }) });
  const x = M + 9.85, w = CW - 9.85;
  [["−24%", "MAE at +60 min vs persistence (2.87 → 2.17), ensemble"], ["87–90%", "of true counts inside the p10–p90 band"], ["0.644", "empty PR-AUC at +15 min (ensemble; 5% sample of test rows)"]]
    .forEach(([b, l], i) => stat(ctx, s, x, 1.7 + i * 1.55, w, b, l, { color: ctx.C.accent3, lh: 0.8 }));
  foot(ctx, s, "Source: ST-GNN reports (Dec 15). The ensemble's choices partly looked at the test month, so its gain may be slightly optimistic; G4 did not.");
  return s;
}

// ---------- 9 ST-GNN ablation table (from the reports)
function aGnnAblation(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "ST-GNN · ABLATION", "Architecture changes stay within ±1%; fighting overfitting cuts 3.4%",
    "ST-GNN 的消融表，數字取自鎮成 12 月 15 日的報告。換架構：不用圖的 STID、全站注意力 STAE、24 小時歷史分支，都在 ±1% 內。新的輸入（近 14 天平均、全市異常度）和前 2 到 6 天同時刻值各有小幅幫助。處理過度擬合：整數分布輸出、正則化加權重平均、加入 10 月資料和四個模型集成，累計到 −3.4%。特徵群組的消融（拿掉捷運、作息、流向、天氣）鎮成有跑，但結果不在 repo 裡，還沒放進來。");
  const R = [["G4 (baseline)", [1.206, 1.692, 2.250, 2.846], "architecture"],
    ["No graph (STID, 2 seeds)", [1.222, 1.711, 2.267, 2.855], "architecture"],
    ["Full attention (STAE)", [1.215, 1.700, 2.254, 2.841], "architecture"],
    ["24-hour history branch (2 seeds)", [1.202, 1.681, 2.229, 2.815], "architecture"],
    ["New inputs: 14-day mean, city anomaly", [1.204, 1.684, 2.237, 2.825], "inputs"],
    ["+ values 2–6 days ago", [1.198, 1.676, 2.222, 2.809], "inputs"],
    ["Integer distribution output", [1.179, 1.664, 2.218, 2.808], "training"],
    ["+ regularisation, weight averaging", [1.175, 1.656, 2.204, 2.789], "training"],
    ["+ October data, 4-model ensemble", [1.165, 1.637, 2.173, 2.746], "training"]];
  const g60 = 2.250;
  const rows = R.map(([n, v]) => [n, ...v.map((x) => x.toFixed(3)), sgn(100 * (v[2] / g60 - 1), 1) + "%"]);
  tbl(s, ["Variant (MAE in bikes)", "+15", "+30", "+60", "+120", "+60 vs G4"], rows,
    { x: M, y: 1.65, w: 8.6, colW: [3.5, 0.95, 0.95, 0.95, 0.95, 1.3], fontSize: 13, rowH: 0.44,
      cell: (i, j) => (i === 0 ? { bold: true } : {}) });
  const x = M + 8.95, w = CW - 8.95;
  const f = [["Graph worth about 1%", "without any graph (STID) the error is only 0.3–1.3% higher"],
    ["Inputs help a little", "14-day means, city anomaly and earlier days: up to −1.3% at +120 min"],
    ["Overfitting is the bottleneck", "validation error bottomed out mid-training; regularisation, newer data and ensembling add up"]];
  f.forEach(([a, b], i) => { const y = 1.7 + i * 1.5; badge(ctx, s, x, y, i + 1);
    txt(s, a, { x: x + 0.55, y: y - 0.02, w: w - 0.55, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.55, y: y + 0.36, w: w - 0.55, h: 1.05, fontSize: 13, color: ctx.C.text1 }); });
  foot(ctx, s, "Source: ST-GNN reports (Dec 15); rows below G4 are separate runs, the last three build on one another. Feature-group runs (no MRT / function / flow edges, no weather) are not in the repo yet.", 6.3);
  return s;
}

// ---------- 10 head to head
function aHeadToHead(ctx, sec, notes) {
  const d60 = LG.fin[2] - GNN.ens[2];
  const title = ok(d60) ? `Same test rows: LightGBM ${f2(LG.fin[2])} vs ST-GNN ${f2(GNN.ens[2])} bikes at +60 min` : "Same test rows, same metrics";
  const s = slide(ctx, "CONTENT", sec, "HEAD TO HEAD · SAME TEST ROWS" + PV, title,
    notes || "同一批測試資料、同樣的指標，直接比 MAE。照抄現況兩邊幾乎一樣，代表測試資料對齊了。ST-GNN 的數字來自鎮成的報告。注意 ST-GNN 輸出整數，LightGBM 輸出連續值，所以另外列出 LightGBM 四捨五入後的 MAE。");
  chartTitle(ctx, s, M, 1.6, 7.4, "Bike count error (MAE)", "bikes, lower is better · test Nov 1–29, every 10 min");
  s.addChart(ctx.pres.charts.BAR, [
    { name: "Persistence", labels: H4L, values: LG.per.map((x, i) => (ok(x) ? x : GNN.persist[i])) },
    { name: "LightGBM final", labels: H4L, values: LG.fin.map((x) => (ok(x) ? x : 0)) },
    { name: "ST-GNN G4", labels: H4L, values: GNN.g4 }, { name: "ST-GNN ensemble", labels: H4L, values: GNN.ens }],
    { x: M, y: 2.2, w: 7.4, h: 4.2, objectName: on("chart"), ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: [HX.gray, HX.teal, HX.lgray, HX.indigo], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 9, valAxisMinVal: 0, valAxisMaxVal: 4.5, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: "0.0" }) });
  const x = M + 7.75, w = CW - 7.75;
  const rows = [["Persistence", ...LG.per.map((v) => f2(v, 3))], ["LightGBM final", ...LG.fin.map((v) => f2(v, 3))],
    ["LightGBM, rounded", ...LG.finR.map((v) => f2(v, 3))], ["ST-GNN G4", ...GNN.g4.map((v) => v.toFixed(3))], ["ST-GNN ensemble", ...GNN.ens.map((v) => v.toFixed(3))]];
  chartTitle(ctx, s, x, 1.6, w, "MAE by horizon", "bikes; persistence computed on our rows");
  tbl(s, ["", "+15", "+30", "+60", "+120"], rows, { x, y: 2.2, w, colW: [1.6, 0.7, 0.7, 0.7, w - 3.7], fontSize: 12.5, rowH: 0.42,
    cell: (i) => (i === 1 ? { bold: true, color: "006B67" } : i === 4 ? { bold: true, color: "3F43A8" } : {}) });
  const eF = met("lgbm_FINAL", 15, "empty", "pr_auc");
  txt(s, [{ text: "Empty PR-AUC at +15 min  ", options: { bold: true, color: ctx.C.text2 } }, { text: `LightGBM ${f2(eF, 3)} · ST-GNN ensemble 0.644 (5% sample)` }],
    { x, y: 4.85, w, h: 0.6, fontSize: 13, color: ctx.C.text1 });
  foot(ctx, s, "ST-GNN outputs whole bikes; LightGBM a continuous count (rounded row shown). The ST-GNN ensemble's choices partly saw the test month; G4's did not.");
  return s;
}

// ---------- 11 feature analysis across the two models
function aFeatures(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "WHAT HELPS IN EACH MODEL" + PV, "Both models live on recent history; context adds a few percent",
    "兩個模型的特徵分析。LightGBM 的數字是消融表 +60 分鐘：加上這一層時誤差少多少、拿掉時空站 PR-AUC 掉多少。ST-GNN 的證據來自鎮成的報告。");
  const st = (lay) => (ABL ? ABL.find((r) => r.h === 60 && r.layer === lay) : null);
  const lo = (lay) => (LOO ? LOO.find((r) => r.h === 60 && r.layer_removed === lay) : null);
  const lg = (lay) => { const a = st(lay), b = lo(lay);
    return a ? `added: ${sgn(-a.mae_reduction, 3)} bikes` + (b ? `; removed: ${sgn(-b.empty_pr_auc_lost, 3)} AP` : "") : "pending"; };
  const rows = [
    ["Recent history", "the base model (M0); largest share of split gain", "GRU over the last 2 h is the core of every variant", "Both: essential"],
    ["Calendar", lg("Calendar"), "in every variant (not ablated in the reports)", "LightGBM: strong"],
    ["Location & MRT", lg("Geo & MRT"), "MRT edges in the graph; their ablation is not in the repo yet", "LightGBM: moderate"],
    ["Weather", lg("Weather"), "observations + forecasts via FiLM; ablation not in the repo yet", "LightGBM: no gain"],
    ["Neighbours / graph", lg("Neighbors"), "graph worth about 1%: STID without a graph is 0.3–1.3% worse", "LightGBM: moderate; ST-GNN: ~1%"],
    ["Station habits", lg("Station profile"), "14-day mean, city anomaly, values 2–6 days ago: up to −1.3% at +120", "Both: helps"]];
  tbl(s, ["Feature group", "LightGBM (+60 min, ablation)", "ST-GNN (reports)", "Verdict"], rows,
    { x: M, y: 1.65, w: CW, colW: [2.0, 3.75, 4.6, CW - 10.35], fontSize: 12.5, rowH: 0.62, cell: (i, j) => (j ? { align: "left" } : { bold: true }) });
  foot(ctx, s, "LightGBM: change in bike MAE when the layer is added (negative is better) and empty PR-AUC lost when it is removed from M4. ST-GNN: gnn/reports (Dec 15).", 6.3);
  return s;
}

// ---------- 12 where the error is (both)
function aErrors(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "WHERE THE ERROR IS" + PV, "Both models struggle at rush hour and at big stations near MRT",
    "誤差在哪：左邊是 LightGBM 在 +60 分鐘的情境分析，右邊是鎮成對 ST-GNN 的誤差診斷。兩邊結論一致：尖峰時段、捷運旁和大站最難。");
  chartTitle(ctx, s, M, 1.6, 6.5, "LightGBM at +60 min by scenario", "bike MAE vs persistence; empty ROC-AUC");
  const pick = ["MRT within 500 m", "no MRT within 500 m", "rush hour 7-10 & 17-20", "off-peak", "raining (last hour)"];
  const rows = (SCEN || []).filter((r) => pick.includes(r.scenario)).map((r) => [r.scenario, (r.rows / 1e6).toFixed(2) + " M", f2(r.mae_final), f2(r.mae_persistence), pct(r.mae_vs_persistence, 0), f2(r.empty_roc_final, 3)]);
  tbl(s, ["Scenario", "Rows", "MAE", "Persist.", "Δ", "ROC"], rows.length ? rows : [["pending", "", "", "", "", ""]],
    { x: M, y: 2.2, w: 6.5, colW: [2.2, 0.85, 0.75, 0.85, 0.8, 1.05], fontSize: 12.5, rowH: 0.44 });
  const x = M + 6.85, w = CW - 6.85;
  chartTitle(ctx, s, x, 1.6, w, "ST-GNN error diagnosis (G4, November)", "from the ST-GNN reports");
  [["44%", "of +15 min cases do not change; rounding to whole bikes cuts MAE 1.206 → 1.186"],
   ["2% → 14%", "jumps of 6+ bikes are 2.2% of +15 min cases but 14% of the error; peaks at 8:00 and 17:00"],
   ["3.7–8.8%", "of the error from isolated, truck-like jumps"]].forEach(([b, l], i) => stat(ctx, s, x, 2.2 + i * 1.4, w, b, l, { color: ctx.C.accent3, size: 26, lh: 0.75 }));
  foot(ctx, s, "Error grows with station size (ST-GNN: correlation 0.76 with docks); rain rows are easier because fewer stations run empty.");
  return s;
}

// ---------- 13-14 rebalancing: the team's simulator (github.com/SkyUwU/youbike_rebalancing)
const TEAMR = "C:/Users/sandy/Desktop/BigData/repos/youbike_rebalancing/results";
const RLF = process.env.RL_FILE || "C:/Users/sandy/Desktop/BigData/Project/rebalancing_lgbm/work/lgbm_windows.csv";
function csvAbs(p) {
  if (!fs.existsSync(p)) return null;
  const [h, ...rows] = fs.readFileSync(p, "utf8").trim().split(/\r?\n/);
  const k = h.split(",");
  return rows.map((r) => { const v = r.split(","); return Object.fromEntries(k.map((c, i) => [c, v[i] === "" || isNaN(+v[i]) ? v[i] : +v[i]])); });
}
function rebal() {
  const team = csvAbs(TEAMR + "/main.csv"), paired = csvAbs(TEAMR + "/paired.csv"), L = csvAbs(RLF);
  const T = Object.fromEntries((team || []).map((r) => [r.policy, r]));
  const cur = T.current ? T.current.total : null;
  const out = { T, cur, n: T.current ? T.current.n : 81, L: {} };
  if (L && paired) {
    const pc = Object.fromEntries(paired.map((r) => [r.window, r.current]));
    for (const pol of ["L15", "L30", "L60", "L120"]) {
      const rs = L.filter((r) => r.policy === pol);
      if (!rs.length) continue;
      const tot = rs.reduce((a, r) => a + r.total, 0);
      out.L[pol] = { total: tot, empty: rs.reduce((a, r) => a + r.empty_minutes, 0), full: rs.reduce((a, r) => a + r.full_minutes, 0),
        km: rs.reduce((a, r) => a + r.km, 0), gain: 1 - tot / cur, wins: rs.filter((r) => r.total < pc[r.window]).length, n: rs.length };
    }
    const chk = L.filter((r) => r.policy === "current");
    out.check = chk.length ? chk.every((r) => r.total === pc[r.window]) : null;
  }
  return out;
}

function aRebalMethod(ctx, sec) {
  const s = slide(ctx, "CONTENT", sec, "REBALANCING · HOW THE SIMULATION WORKS", "Same history, same trucks: only the forecast that plans the jobs differs",
    "補車模擬用組員（SkyUwU/youbike_rebalancing）的模擬器。11 月 1 到 29 日，每天 7 點、12 點、17 點各重播 210 分鐘的真實站況，扣掉資料不完整的場次共 81 場。10 台卡車、每台 20 輛、每場總里程 150 公里。每 10 分鐘派車一次：用預測算出一小時後每站的車數，低於容量 20% 的站要補、高於 80% 的站可以載走，挑每分鐘能消除最多庫存偏差的取送任務。各方法只有預測不同：不派車、照抄現況（預測不變）、ST-GNN、LightGBM。最後算每分鐘有多少站是空的或滿的。");
  const steps = [["Replay", "real minute-by-minute station states; Nov 1–29 at 07:00, 12:00 and 17:00, 210 min each; 81 windows"],
    ["Forecast", "expected bikes in 60 min = simulated stock + (forecast − bikes now); persistence uses no change"],
    ["Greedy dispatch", "every 10 min: pick up where the forecast is above 80% of capacity, drop where below 20%; best gain per minute"],
    ["Score", "station-minutes empty or full over the 210 min, summed over all windows; lower is better"]];
  const bw = 2.75, gap = (CW - 4 * bw) / 3;
  steps.forEach(([a, b], i) => {
    const x = M + i * (bw + gap);
    card(ctx, s, x, 1.65, bw, 2.05, i === 2 ? TINT : null);
    badge(ctx, s, x + 0.18, 1.8, i + 1);
    txt(s, a, { x: x + 0.7, y: 1.84, w: bw - 0.85, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
    txt(s, b, { x: x + 0.2, y: 2.35, w: bw - 0.4, h: 1.3, fontSize: 13, color: ctx.C.text1 });
    if (i < 3) s.addShape(ctx.pres.shapes.RIGHT_ARROW, { x: x + bw + gap / 2 - 0.14, y: 2.55, w: 0.28, h: 0.24, fill: { color: ctx.C.accent6 }, line: { color: ctx.C.accent6 }, objectName: on("arrow") });
  });
  chartTitle(ctx, s, M, 3.95, 6.6, "One job, worked out", "two stations of 30 docks; the safe band is 6–24 bikes");
  tbl(s, ["Station", "Now", "Change", "Expected", "Move 5", "Off band"],
    [["A · pick up", "20", "+9", "29", "24", "5 → 0"], ["B · drop", "12", "−11", "1", "6", "5 → 0"]],
    { x: M, y: 4.55, w: 6.6, colW: [1.3, 0.7, 1.35, 1.0, 1.2, 1.05], fontSize: 13 });
  txt(s, "Gain 10 over 15 min of driving and handling: score 0.67. Moving 6 bikes gains nothing more but takes 16 min.",
    { x: M, y: 5.72, w: 6.6, h: 0.6, fontSize: 13, color: ctx.C.text1 });
  const x2 = M + 6.95, w2 = CW - 6.95;
  card(ctx, s, x2, 3.95, w2, 2.3);
  txt(s, "Fixed for every policy", { x: x2 + 0.25, y: 4.07, w: w2 - 0.5, h: 0.35, fontSize: 15, bold: true, color: ctx.C.text2 });
  const b = ["10 trucks × 20 bikes, starting at K-means centres; 150 km per window", "3 min per km on straight line × 1.3, 2 min per stop, 0.5 min per bike; trips ≤ 30 min",
    "A pick-up takes only what is really there; undelivered bikes are redirected"];
  txt(s, b.map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < b.length - 1 } })), { x: x2 + 0.25, y: 4.5, w: w2 - 0.5, h: 1.7, fontSize: 13, color: ctx.C.text1, paraSpaceAfter: 5 });
  foot(ctx, s, "Simulator, rules and windows: github.com/SkyUwU/youbike_rebalancing (dispatch.py, replay.py). Turned-away riders are not in the data, so results are station-minutes, not trips.", 6.45);
  return s;
}

function aRebalResults(ctx, sec, notes) {
  const R = rebal(), T = R.T, Lr = R.L;
  const l60 = Lr.L60;
  const title = l60 ? `Forecasts cut empty-or-full time ${pct(T.E60 ? 1 - T.E60.total / R.cur : null, 2)} (ST-GNN) and ${pct(l60.gain, 2)} (LightGBM)`
    : `ST-GNN forecasts cut empty-or-full time ${pct(T.E60 ? 1 - T.E60.total / R.cur : null, 2)} vs persistence`;
  const s = slide(ctx, "CONTENT", sec, "REBALANCING · RESULTS · 81 WINDOWS" + (l60 ? "" : PV), title,
    notes || "結果：同樣的 81 場、同樣的車隊。不派車時空或滿的站點分鐘最多；照抄現況派車是基準；用 60 分鐘預測派車，ST-GNN 和 LightGBM 都比照抄現況少，勝場數是 81 場裡有幾場比照抄現況好。改善只有 1 到 2%，因為 10 台車對 1,800 站本來就少，但幾乎每天都贏。ST-GNN 的數字來自組員的結果表，LightGBM 是同一個模擬器、同樣的場次加跑的。");
  const row = (name, tot, gain, wins, km) => [name, fmtK(tot), gain === null ? "–" : (gain === 0 ? "baseline" : (gain > 0 ? "−" : "+") + Math.abs(100 * gain).toFixed(2) + "%"), wins, km === null ? "–" : fmtK(km)];
  const g = (p) => (T[p] ? 1 - T[p].total / R.cur : null);
  const rows = [row("No trucks", T.history?.total, g("history"), "–", 0), row("Persistence (forecast = now)", R.cur, 0, "–", T.current?.km),
    row("ST-GNN +60 min", T.S60?.total, g("S60"), T.S60 ? `${T.S60.wins} / ${R.n}` : "–", T.S60?.km),
    row("ST-GNN ensemble +60 min", T.E60?.total, g("E60"), T.E60 ? `${T.E60.wins} / ${R.n}` : "–", T.E60?.km),
    row("LightGBM +60 min", l60 ? l60.total : null, l60 ? l60.gain : null, l60 ? `${l60.wins} / ${l60.n}` : "pending", l60 ? l60.km : null)];
  chartTitle(ctx, s, M, 1.6, 6.9, "Station-minutes empty or full, all 81 windows", "change vs persistence (negative is better); windows better than persistence");
  tbl(s, ["Policy", "Empty or full", "vs persistence", "Better windows", "Truck km"], rows,
    { x: M, y: 2.2, w: 6.9, colW: [2.45, 1.25, 1.2, 1.1, 0.9], fontSize: 13, rowH: 0.5,
      cell: (i) => (i === 3 ? { bold: true, color: "3F43A8" } : i === 4 ? { bold: true, color: "006B67" } : {}) });
  const x2 = M + 7.25, w2 = CW - 7.25, HL = ["+15", "+30", "+60", "+120"];
  chartTitle(ctx, s, x2, 1.6, w2, "Cut vs persistence by forecast horizon", "percent of empty-or-full station-minutes");
  const ser = [{ name: "ST-GNN", labels: HL, values: [15, 30, 60, 120].map((h) => g("S" + h) || 0) },
    { name: "ST-GNN ensemble", labels: HL, values: [15, 30, 60, 120].map((h) => g("E" + h) || 0) }];
  if (Object.keys(Lr).length) ser.push({ name: "LightGBM", labels: HL, values: [15, 30, 60, 120].map((h) => (Lr["L" + h] ? Lr["L" + h].gain : 0)) });
  s.addChart(ctx.pres.charts.BAR, ser, { x: x2, y: 2.2, w: w2, h: 4.0, objectName: on("chart"),
    ...chartBase({ barDir: "col", barGrouping: "clustered", barGapWidthPct: 55, chartColors: ser.length === 3 ? [HX.lgray, HX.indigo, HX.teal] : [HX.lgray, HX.indigo], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%", dataLabelFontSize: 9, valAxisLabelFormatCode: "0.0%", valAxisMinVal: 0, valAxisMajorUnit: 0.005 }) });
  foot(ctx, s, `ST-GNN rows: the team's results/main.csv. LightGBM: same simulator and windows` +
    (R.check === true ? " (our persistence replay matches theirs in all 81)" : R.check === false ? " (CHECK FAILED: persistence differs)" : "") +
    "; 3.3% of LightGBM's forecasts did not match the simulator's station state at t and were used as no change.", 6.45);
  return s;
}

// ---------- 15 demo and conclusions
function aConclude(ctx, sec) {
  const R = rebal();
  const s = slide(ctx, "CONTENT", sec, "DEMO AND CONCLUSIONS" + PV, "One forecast, two users: riders and the dispatch center",
    "Demo 有兩個分頁。騎乘者：輸入出發地和目的地，推薦最可能有車的借車站和有空位的還車站。調度中心：組員的調車重播頁面（SkyUwU/youbike_rebalancing），11 月 2 日同一個時段，三組車隊並排：照抄現況、ST-GNN、LightGBM。下方是三個結論和限制。");
  const iw = (CW - 0.3) / 2, ih = iw * 1335 / 2760;
  [["demo_rider.png", "Rider: type From and To; the page suggests where to pick up and return, with the LightGBM and ST-GNN forecasts side by side"],
   ["demo_cmp.png", "Dispatch center: the team's rebalancing replay with three fleets, persistence | ST-GNN | LightGBM, Nov 2 at 09:30"]].forEach(([f, c], i) => {
    const x = M + i * (iw + 0.3);
    s.addImage({ path: path.join(IMG, f), x, y: 1.6, w: iw, h: ih, objectName: on("demo") });
    txt(s, c, { x, y: 1.65 + ih, w: iw, h: 0.45, fontSize: 11.5, color: "5B6573" });
  });
  const y0 = 2.25 + ih, cw = (CW - 0.6) / 3;
  const f = [`Same test rows, two model families: at +60 min LightGBM ${f2(LG.fin[2])} and ST-GNN ${f2(GNN.ens[2])} bikes vs persistence ${f2(LG.per[2])}`,
    "Recent history does most of the work in both; calendar, station habits and neighbours add a few percent, weather nothing; the ST-GNN graph about 1%",
    `Forecasts pay off in dispatch: with the same 10 trucks, the +60 min forecast cuts empty-or-full time ${pct(R.T.E60 ? 1 - R.T.E60.total / R.cur : null, 2)} (ST-GNN)` + (R.L.L60 ? ` and ${pct(R.L.L60.gain, 2)} (LightGBM) vs persistence` : " vs persistence")];
  f.forEach((t, i) => { const x = M + i * (cw + 0.3); badge(ctx, s, x, y0, i + 1); txt(s, t, { x: x + 0.55, y: y0 - 0.03, w: cw - 0.55, h: 1.05, fontSize: 13, color: ctx.C.text1 }); });
  foot(ctx, s, "Limits: a replay that already contains the operator's own rebalancing; riders turned away at empty stations are unseen, so benefits are in station-minutes and an upper estimate.", 6.62);
  return s;
}

// ---------- build
async function buildVideo2() {
  const ctx = newDeck("Project_G6");
  const p = ctx.pres;
  p.addSection({ title: "Opening" });
  aTitle(ctx, "Opening", "FINAL PRESENTATION · BIG DATA ANALYTICS · FALL 2026", "LightGBM and an ST-GNN on one protocol, and what better forecasts do for rebalancing",
    "第 1 頁：題目、組別、組員，每個人名字下方是分工。");
  aSince(ctx, "Opening"); aProtocol(ctx, "Opening");
  p.addSection({ title: "LightGBM" });
  aLgbMethod(ctx, "LightGBM"); aLgbResults(ctx, "LightGBM"); aLgbAblation(ctx, "LightGBM");
  p.addSection({ title: "ST-GNN" });
  sGnnMethod(ctx, "ST-GNN"); aGnnResults(ctx, "ST-GNN"); aGnnAblation(ctx, "ST-GNN");
  p.addSection({ title: "Comparison" });
  aHeadToHead(ctx, "Comparison"); aFeatures(ctx, "Comparison"); aErrors(ctx, "Comparison");
  p.addSection({ title: "Rebalancing" });
  aRebalMethod(ctx, "Rebalancing"); aRebalResults(ctx, "Rebalancing");
  p.addSection({ title: "Closing" });
  aConclude(ctx, "Closing"); sRefs(ctx, "Closing");
  const f = `${OUT}/Project_G6${process.env.SUFFIX || ""}.pptx`;
  await p.writeFile({ fileName: f }); await applyTheme(f, THEME); console.log("wrote", f);
}

async function buildDemo2() {
  const ctx = newDeck("G6 demo session");
  const p = ctx.pres;
  p.addSection({ title: "Talk (5 min)" });
  aTitle(ctx, "Talk (5 min)", "DEMO SESSION · DEC 23, 2026", "What we built since the Dec 2 progress update", "開場：題目、組別、組員與分工。");
  aProtocol(ctx, "Talk (5 min)");
  aHeadToHead(ctx, "Talk (5 min)", "一分鐘：同一批測試資料，兩個模型都比照抄現況好很多，看得越遠贏越多。");
  const d = slide(ctx, "CONTENT", "Talk (5 min)", "LIVE DEMO", "One forecast, two users: riders and the dispatch center",
    "這頁切到網頁現場操作（lgbm/demo/ 下跑 python -m http.server，開 index.html）。騎乘者分頁：選場景、輸入起訖點。調度中心分頁：組員的重播頁面，選早上、中午或傍晚，按播放，點車號看派車，點站看兩邊車數。");
  const iw = (CW - 0.3) / 2, ih = iw * 1335 / 2760;
  ["demo_rider.png", "demo_cmp.png"].forEach((f, i) => d.addImage({ path: path.join(IMG, f), x: M + i * (iw + 0.3), y: 1.7, w: iw, h: ih, objectName: on("demo") }));
  txt(d, "Rider: From → To, both models' forecasts side by side · Dispatch center: the team's replay with three fleets, persistence | ST-GNN | LightGBM",
    { x: M, y: 1.9 + ih, w: CW, h: 0.5, fontSize: 14, color: ctx.C.text1 });
  aRebalResults(ctx, "Talk (5 min)");
  const t = slide(ctx, "DARK", "Talk (5 min)", "TAKEAWAYS", "Recent history does most of the work; forecasts pay off in dispatch", "收尾：三個結論，接著開放問答。");
  const R = rebal();
  const tk = [`Same test rows: at +60 min LightGBM ${f2(LG.fin[2])}, ST-GNN ${f2(GNN.ens[2])}, persistence ${f2(LG.per[2])} bikes`,
    "Calendar, station habits and neighbours add a few percent, weather nothing; the ST-GNN graph about 1%",
    `Same 10 trucks: the +60 min forecast cuts empty-or-full time ${pct(R.T.E60 ? 1 - R.T.E60.total / R.cur : null, 2)} (ST-GNN)` + (R.L.L60 ? `, ${pct(R.L.L60.gain, 2)} (LightGBM)` : "") + " vs persistence"];
  txt(t, tk.map((x, i) => ({ text: x, options: { bullet: { type: "number" }, breakLine: i < tk.length - 1 } })), { x: 0.8, y: 4.0, w: 11.7, h: 2.4, fontSize: 18, color: "FFFFFF", paraSpaceAfter: 12 });
  p.addSection({ title: "Backup" });
  const bk = slide(ctx, "DARK", "Backup", "BACKUP", "Backup slides for Q&A");
  bk.addText("Methods · results · ablation tables · features · errors · dispatch lists", { placeholder: "sub" });
  aLgbMethod(ctx, "Backup"); aLgbResults(ctx, "Backup"); aLgbAblation(ctx, "Backup");
  sGnnMethod(ctx, "Backup"); aGnnResults(ctx, "Backup"); aGnnAblation(ctx, "Backup");
  aFeatures(ctx, "Backup"); aErrors(ctx, "Backup"); aRebalMethod(ctx, "Backup");
  const f = `${OUT}/G6_demo_session${process.env.SUFFIX || ""}.pptx`;
  await p.writeFile({ fileName: f }); await applyTheme(f, THEME); console.log("wrote", f);
}

(async () => { await buildVideo2(); await buildDemo2(); })().catch((e) => { console.error(e); process.exit(1); });
