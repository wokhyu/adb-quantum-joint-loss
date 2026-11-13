// Builds deck/Pig4_solution_presentation.pptx from deck/deck_data.json.
// Run from the repository root:  node deck/build_deck.js
// (set NODE_PATH=deck/node_modules if apply_theme.js cannot find pptxgenjs)
const path = require("path");
const pptxgen = require("pptxgenjs");
const data = require("./deck_data.json");

const APPLY_THEME = process.env.APPLY_THEME_JS;
const OUT = path.join(__dirname, "Pig4_solution_presentation.pptx");

const THEME = {
  name: "Pig4 Joint Tail",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B1F24", lt1: "FFFFFF", dk2: "13293D", lt2: "EEF2F5",
    accent1: "F4A261", accent2: "2A9D8F", accent3: "E76F51",
    accent4: "264653", accent5: "8AB17D", accent6: "6B7785",
    hlink: "2A9D8F", folHlink: "264653",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Exact joint tails for disaster risk pools";
pres.author = "Pig4";
const C = pres.SchemeColor;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.15, w: 8.8, h: 1.5,
      fontSize: 38, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.8, w: 8.8, h: 0.8,
      fontSize: 16, color: C.accent1, valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  margin: [0.5, 0.5, 0.6, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75,
      fontSize: 26, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "Pig4 · ADB Quantum Innovation Challenge · Phase 1",
      options: { x: 0.5, y: 5.2, w: 6, h: 0.3, fontSize: 9, color: C.accent6, margin: 0 } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontSize: 9, color: C.accent6, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: C.text2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 8.8, h: 0.9,
      fontSize: 32, bold: true, color: C.background1, valign: "middle", margin: 0 }, text: "" } },
  ],
});

// ------------------------------------------------------------------ helpers
const txt = (slide, text, opts) => slide.addText(text, Object.assign({ isTextBox: true, margin: 0,
  fontSize: 14, color: C.text1, valign: "top" }, opts));

function circleNum(slide, n, x, y, d, name) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: C.accent1 }, line: { color: C.accent1 },
    objectName: name });
  txt(slide, String(n), { x, y, w: d, h: d, fontSize: 16, bold: true, color: C.text2, align: "center",
    valign: "middle", objectName: name + " number" });
}

function card(slide, x, y, w, h, name, fill) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08,
    fill: { color: fill || C.background2 }, line: { color: fill || C.background2 }, objectName: name });
}

function stat(slide, x, y, w, big, label, name, dark) {
  txt(slide, big, { x, y, w, h: 0.6, fontFace: THEME.headFontFace, fontSize: 30, bold: true,
    color: dark ? C.accent1 : C.accent3, objectName: name + " value" });
  txt(slide, label, { x, y: y + 0.62, w, h: 0.6, fontSize: 12, color: dark ? C.background2 : C.accent6,
    objectName: name + " label" });
}

const SUP = "⁰¹²³⁴⁵⁶⁷⁸⁹";
const sup = (n) => String(n).split("").map((d) => SUP[+d]).join("");
const fmtInt = (v) => Math.round(v).toLocaleString("en-US");

// ------------------------------------------------------------------ 1. title
pres.addSection({ title: "Introduction" });
let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
s.addText("Exact joint tails for disaster risk pools", { placeholder: "title" });
s.addText("Tensor networks and quantum amplitude estimation · Team Pig4 · ADB Quantum Innovation Challenge, Phase 1",
  { placeholder: "body" });
stat(s, 0.6, 3.85, 2.7, "≤ 1e-15", "relative error on all five targets", "Title stat 1", true);
stat(s, 3.65, 3.85, 2.7, "50 countries", "10⁵⁰ joint states in under 1 second", "Title stat 2", true);
stat(s, 6.7, 3.85, 2.7, "26–64×", "fewer queries than the best sampler on joint exhaustion", "Title stat 3", true);
s.addNotes("Pig4 proposes a two-layer method: an exact quantum-inspired tensor-network engine available today, and a quantum amplitude estimation pipeline with a linear-size oracle for the dependence regimes where tensor networks stop scaling.");

// ------------------------------------------------------------------ 2. problem
pres.addSection({ title: "Problem" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Problem" });
s.addText("The joint tail decides what a pool is worth", { placeholder: "title" });
txt(s, [
  { text: "Pooling only lowers cost if extreme losses do not move together. Parametric triggers only work if they pay when both countries are hit.", options: { bullet: true, breakLine: true } },
  { text: "History is too short to pin down the joint tail, so it comes from models and sampling.", options: { bullet: true, breakLine: true } },
  { text: "Sampling error is largest exactly on rare joint events, and the state space grows as 10ⁿ with n countries.", options: { bullet: true } },
], { x: 0.5, y: 1.3, w: 4.6, h: 3.4, fontSize: 15, paraSpaceAfter: 10, objectName: "Problem bullets" });
const probStats = [
  ["3.2 × 10⁻⁵", "probability that both bonds are exhausted in a 3-year term"],
  ["3 × 10⁸", "plain Monte Carlo paths for 1% relative error on that target"],
  ["10ⁿ", "joint annual states for n countries: 100 for two, 100,000 for five"],
];
probStats.forEach(([big, label], i) => {
  const y = 1.3 + i * 1.2;
  card(s, 5.5, y, 4.0, 1.05, `Problem stat card ${i + 1}`);
  txt(s, big, { x: 5.7, y: y + 0.15, w: 1.6, h: 0.75, fontFace: THEME.headFontFace, fontSize: 24, bold: true,
    color: C.accent3, valign: "middle", objectName: `Problem stat ${i + 1} value` });
  txt(s, label, { x: 7.35, y: y + 0.15, w: 2.0, h: 0.75, fontSize: 12, color: C.text2, valign: "middle",
    objectName: `Problem stat ${i + 1} label` });
});
s.addNotes("ADB's two-country bond: USD 80m per country over three years. The joint-exhaustion probability is about 3 in 100,000 per term; plain Monte Carlo needs roughly 3e8 paths for 1% relative error on it.");

// ------------------------------------------------------------------ 3. approach
pres.addSection({ title: "Approach" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Approach" });
s.addText("Two layers built on one structural insight", { placeholder: "title" });
card(s, 0.5, 1.35, 2.9, 3.5, "Approach structure card", C.text2);
txt(s, "Benchmark structure", { x: 0.7, y: 1.5, w: 2.5, h: 0.4, fontFace: THEME.headFontFace, fontSize: 16, bold: true,
  color: C.accent1, objectName: "Structure heading" });
txt(s, [
  { text: "Term law = exp(3G)", options: { bullet: true, breakLine: true } },
  { text: "Independent Poisson components", options: { bullet: true, breakLine: true } },
  { text: "Caps act per country and peril", options: { bullet: true } },
], { x: 0.7, y: 2.0, w: 2.55, h: 2.6, fontSize: 14, color: C.background1, paraSpaceAfter: 8,
  objectName: "Structure bullets" });
txt(s, "All three are checked numerically in the test suite", { x: 0.7, y: 4.0, w: 2.5, h: 0.7, fontSize: 12, italic: true, color: C.accent1, objectName: "Structure note" });
s.addShape(pres.shapes.RIGHT_ARROW, { x: 3.55, y: 2.85, w: 0.55, h: 0.5, fill: { color: C.accent1 },
  line: { color: C.accent1 }, objectName: "Approach arrow" });
const layers = [
  ["Layer 1 · Tensor-network engine", "Exact joint loss distribution as a matrix product state. Machine precision, linear in n, runs today on CPU or GPU."],
  ["Layer 2 · Quantum amplitude estimation", "Validated circuits with exact payoff encoding and iterative QAE. Oracle size linear in n; 1/N convergence instead of 1/√N."],
];
layers.forEach(([h, b], i) => {
  const y = 1.35 + i * 1.8;
  card(s, 4.25, y, 5.25, 1.65, `Layer card ${i + 1}`);
  txt(s, h, { x: 4.45, y: y + 0.15, w: 4.9, h: 0.4, fontFace: THEME.headFontFace, fontSize: 16, bold: true,
    color: i === 0 ? C.accent2 : C.accent3, objectName: `Layer ${i + 1} heading` });
  txt(s, b, { x: 4.45, y: y + 0.6, w: 4.9, h: 0.95, fontSize: 14, color: C.text1, objectName: `Layer ${i + 1} text` });
});
s.addNotes("The same Poisson-component structure gives an exact tensor network (layer 1) and a linear-size state-preparation oracle for amplitude estimation (layer 2).");

// ------------------------------------------------------------------ 4. structural facts
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Approach" });
s.addText("Three facts make the joint tail tractable", { placeholder: "title" });
const facts = [
  ["Three years collapse to one law", "Capped accumulation is associative, so the brief's three capped convolutions equal exp(3G): verified to 1e-16 in all five scenarios."],
  ["Dependence splits into components", "Country-only, pairwise shared and regional events are independent Poisson classes, each touching at most two countries."],
  ["Caps are local", "Caps act on each country and peril separately, so capped convolution acts site by site on a matrix product state."],
];
facts.forEach(([h, b], i) => {
  const x = 0.5 + i * 3.08;
  card(s, x, 1.35, 2.85, 3.5, `Fact card ${i + 1}`);
  circleNum(s, i + 1, x + 0.2, 1.55, 0.55, `Fact ${i + 1} badge`);
  txt(s, h, { x: x + 0.2, y: 2.25, w: 2.45, h: 0.75, fontFace: THEME.headFontFace, fontSize: 16, bold: true,
    color: C.text2, objectName: `Fact ${i + 1} heading` });
  txt(s, b, { x: x + 0.2, y: 3.05, w: 2.45, h: 1.7, fontSize: 13, color: C.text1, objectName: `Fact ${i + 1} text` });
});
s.addNotes("These three properties are proved and tested in tests/test_all.py. They turn joint-tail estimation into a low-rank tensor problem.");

// ------------------------------------------------------------------ 5. layer 1 results
pres.addSection({ title: "Results" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Layer 1: exact answers at any portfolio size", { placeholder: "title" });
const grid = [2, 3, 4, 5, 6, 7, 8, 9, 10, 12];
const pick = (st) => grid.map((n) => (data.bond[st].find((r) => r[0] === n) || [n, 0])[1]);
s.addChart(pres.charts.LINE, [
  { name: "Chain", labels: grid.map(String), values: pick("chain") },
  { name: "Regional shock", labels: grid.map(String), values: pick("regional") },
  { name: "All pairs", labels: grid.map(String), values: pick("allpairs") },
], {
  x: 0.5, y: 1.2, w: 5.4, h: 3.8, objectName: "Bond dimension chart",
  showTitle: true, title: "Exact MPS bond dimension vs countries", titleFontSize: 13, titleColor: HEX.dk2,
  titleFontFace: "+mn-lt",
  chartColors: [HEX.accent2, HEX.accent4, HEX.accent3], lineSize: 2.5, lineDataSymbolSize: 6,
  showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.dk2,
  catAxisTitle: "countries n", showCatAxisTitle: true, catAxisTitleFontSize: 11, catAxisTitleColor: HEX.accent6,
  valAxisTitle: "bond dimension", showValAxisTitle: true, valAxisTitleFontSize: 11, valAxisTitleColor: HEX.accent6,
  catAxisLabelColor: HEX.accent6, valAxisLabelColor: HEX.accent6, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  valGridLine: { color: "DDE3E8", size: 0.5 }, catGridLine: { style: "none" }, valAxisMinVal: 0,
});
const l1 = [
  ["0.56 s", "50 countries (10⁵⁰ joint states), chain dependence"],
  ["≤ 1e-15", "relative error vs the dense tensor, all five targets"],
  ["χ = 10 / ≤ 30", "bond dimension for chain / regional, flat in n"],
];
l1.forEach(([big, label], i) => stat(s, 6.3, 1.3 + i * 1.25, 3.2, big, label, `Layer 1 stat ${i + 1}`));
s.addNotes("Chain and regional dependence keep the bond dimension flat, so cost is linear in the number of countries. All-pairs dependence makes it grow (10 to 70 by n = 12): that is the regime targeted by layer 2.");

// ------------------------------------------------------------------ 6. layer 2 pipeline
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Layer 2: a validated amplitude-estimation pipeline", { placeholder: "title" });
const steps = [
  ["Load", "√p(x) over 100 term states on 7 qubits"],
  ["Encode", "payoff f(x)/f_max exactly with one controlled rotation"],
  ["Amplify", "Grover powers Qᵏ, verified on statevector"],
  ["Estimate", "iterative QAE, relative-precision stopping"],
];
steps.forEach(([h, b], i) => {
  const x = 0.5 + i * 2.3;
  card(s, x, 1.25, 2.1, 1.45, `Pipeline step ${i + 1}`);
  circleNum(s, i + 1, x + 0.15, 1.38, 0.42, `Pipeline step ${i + 1} badge`);
  txt(s, h, { x: x + 0.68, y: 1.38, w: 1.35, h: 0.42, fontFace: THEME.headFontFace, fontSize: 15, bold: true,
    color: C.text2, valign: "middle", objectName: `Pipeline step ${i + 1} heading` });
  txt(s, b, { x: x + 0.15, y: 1.9, w: 1.85, h: 0.75, fontSize: 12, color: C.text1, objectName: `Pipeline step ${i + 1} text` });
});
const aer = [
  ["Target", "Aer IQAE (real shots)", "Exact", "Error", "Queries"],
  ["E[L]", "USD 10,086,287", "USD 10,063,513", "0.23%", "22,300"],
  ["P(both pay)", "4.4261%", "4.4138%", "0.28%", "27,200"],
  ["P(L > T)", "1.1996%", "1.2047%", "0.42%", "52,900"],
  ["E[(L − T)+]", "USD 282,682", "USD 282,355", "0.12%", "40,500"],
  ["P(both exhausted)", "0.0032%", "0.0032%", "0.83%", "476,800"],
];
s.addTable(aer.map((r, ri) => r.map((c, ci) => ({ text: c, options: {
  bold: ri === 0, color: ri === 0 ? C.background1 : C.text1, fill: { color: ri === 0 ? C.text2 : (ri % 2 ? C.background2 : C.background1) },
  align: ci === 0 ? "left" : "right", fontSize: 12 } }))), {
  x: 0.5, y: 2.95, w: 9.0, colW: [2.0, 2.0, 2.0, 1.2, 1.8], rowH: 0.3, border: { type: "none" },
  objectName: "Aer results table" });
s.addNotes("Every round of IQAE ran on Qiskit Aer with real shots. Plain Monte Carlo would need about 4.5e8 paths to match the 0.83% error on the joint-exhaustion probability.");

// ------------------------------------------------------------------ 7. accuracy per query
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Fewer queries where sampling struggles most", { placeholder: "title" });
const q = data.queries_1pct_base;
s.addChart(pres.charts.BAR, [
  { name: "Best classical sampler", labels: q.map((r) => r.target), values: q.map((r) => Math.round(r.best_classical)) },
  { name: "IQAE", labels: q.map((r) => r.target), values: q.map((r) => Math.round(r.iqae)) },
], {
  x: 0.5, y: 1.2, w: 5.9, h: 3.85, barDir: "col", barGrouping: "clustered", objectName: "Queries chart",
  showTitle: true, title: "Queries for 1% relative RMSE (adb-base, log scale)", titleFontSize: 13, titleColor: HEX.dk2,
  titleFontFace: "+mn-lt",
  chartColors: [HEX.accent6, HEX.accent1], valAxisLogScaleBase: 10, valAxisMinVal: 1000,
  showLegend: true, legendPos: "b", legendFontSize: 11, legendFontFace: "+mn-lt", legendColor: HEX.dk2,
  catAxisLabelColor: HEX.accent6, valAxisLabelColor: HEX.accent6, catAxisLabelFontSize: 10, valAxisLabelFontSize: 10,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valAxisLabelFormatCode: "#,##0",
  valGridLine: { color: "DDE3E8", size: 0.5 }, catGridLine: { style: "none" },
});
const l2 = [
  ["26–64×", "fewer queries on joint exhaustion, across all five scenarios"],
  ["1.3–10×", "fewer on the other joint-tail targets"],
  ["2.5× to Sobol", "on the smooth E[L]: we report it"],
];
l2.forEach(([big, label], i) => stat(s, 6.75, 1.3 + i * 1.25, 2.75, big, label, `Query stat ${i + 1}`));
s.addNotes("Ideal IQAE converges as 1/N (fitted slopes -0.92 to -1.07) versus 1/sqrt(N) for Monte Carlo, scrambled Sobol, stratified and importance sampling. Classical budgets beyond 2^20 paths are extrapolated with the fitted slope.");

// ------------------------------------------------------------------ 8. honest limits
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("What quantum does not do yet, and where it is needed", { placeholder: "title" });
const cols = [
  ["Honest limits today", C.accent6, [
    "A logical oracle call takes milliseconds on early fault-tolerant hardware; a classical path takes ~100 ns.",
    "1% on joint exhaustion needs Grover powers near 10⁴: fault-tolerant hardware, not NISQ.",
    "For this benchmark model, the tensor network is already exact and faster.",
  ]],
  ["Where QAE becomes necessary", C.accent3, [
    "Dense dependence: all-pairs bond dimension grows from 10 to 70 by 12 countries (448 s vs 0.56 s for 50-country chain).",
    "Spatial ground-motion fields, many overlapping shocks, learned copulas.",
    "QAE cost depends on the loader, not on entanglement, so the query advantage survives.",
  ]],
];
cols.forEach(([h, col, items], i) => {
  const x = 0.5 + i * 4.6;
  card(s, x, 1.3, 4.4, 3.65, `Limits card ${i + 1}`);
  txt(s, h, { x: x + 0.25, y: 1.45, w: 3.9, h: 0.45, fontFace: THEME.headFontFace, fontSize: 17, bold: true,
    color: col, objectName: `Limits heading ${i + 1}` });
  txt(s, items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })),
    { x: x + 0.25, y: 2.0, w: 3.9, h: 2.85, fontSize: 14, paraSpaceAfter: 8, objectName: `Limits list ${i + 1}` });
});
s.addNotes("Following Chakrabarti et al. (2021), we do not claim a practical speed-up on this benchmark. Phase 2 measures the crossover where tensor networks stop scaling.");

// ------------------------------------------------------------------ 9. resources
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results" });
s.addText("Quantum resources grow linearly with portfolio size", { placeholder: "title" });
const res = [["Countries n", "Logical qubits", "CX per oracle call", "Dense loader"]].concat(
  data.loader.map((d) => {
    const qb = Math.ceil(d.n * Math.log2(10));
    return [String(d.n), fmtInt(d.qubits), fmtInt(d.cx_per_A), `~2${sup(qb)} gates`];
  }));
s.addTable(res.map((r, ri) => r.map((c, ci) => ({ text: c, options: {
  bold: ri === 0, color: ri === 0 ? C.background1 : C.text1, fill: { color: ri === 0 ? C.text2 : (ri % 2 ? C.background2 : C.background1) },
  align: ci === 0 ? "left" : "right", fontSize: 13 } }))), {
  x: 0.5, y: 1.3, w: 5.6, colW: [1.2, 1.3, 1.6, 1.5], rowH: 0.36, border: { type: "none" },
  objectName: "Resource table" });
txt(s, "Component loader: each Poisson component on its own small register, combined by reversible saturating adders. Counts come from transpiled primitive circuits.",
  { x: 0.5, y: 3.9, w: 5.6, h: 0.9, fontSize: 12, color: C.accent6, objectName: "Resource note" });
const l3 = [
  ["8 qubits", "proof-of-concept circuit for two countries"],
  ["248 CX", "per call of A; about 660 CX per Grover step"],
  ["~220×", "fewer queries than Monte Carlo on joint exhaustion at 1% error"],
];
l3.forEach(([big, label], i) => stat(s, 6.6, 1.3 + i * 1.25, 2.9, big, label, `Resource stat ${i + 1}`));
s.addNotes("Generic amplitude loading of 10^n states needs exponentially many gates. The component loader is linear in n because QAE tolerates garbage registers.");

// ------------------------------------------------------------------ 10. phase 2
pres.addSection({ title: "Plan and impact" });
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Plan and impact" });
s.addText("Phase 2: from benchmark to realistic dependence", { placeholder: "title" });
const plan = [
  ["Wk 1–2", "GPU tensor-network engine; realistic n-country portfolios with spatial dependence"],
  ["Wk 2–4", "Stress tests: map where bond dimension explodes"],
  ["Wk 3–5", "End-to-end QAE on GPU statevector (≈32 qubits); noise models, low-depth AE"],
  ["Wk 4–6", "Learned loaders: QCBM / quantum copula on the joint tail"],
  ["Wk 6–7", "Fault-tolerant resource and wall-clock estimates"],
  ["Wk 7–8", "Reproducible package, documentation, demo, business case"],
];
s.addShape(pres.shapes.LINE, { x: 0.8, y: 2.0, w: 8.4, h: 0, line: { color: C.accent6, width: 1.5 },
  objectName: "Timeline axis" });
plan.forEach(([wk, b], i) => {
  const x = 0.5 + i * 1.5;
  circleNum(s, i + 1, x + 0.47, 1.77, 0.46, `Milestone ${i + 1} badge`);
  txt(s, wk, { x, y: 2.4, w: 1.4, h: 0.35, fontSize: 13, bold: true, color: C.accent3, align: "center",
    objectName: `Milestone ${i + 1} weeks` });
  txt(s, b, { x, y: 2.8, w: 1.4, h: 1.9, fontSize: 12, color: C.text1, align: "center", objectName: `Milestone ${i + 1} text` });
});
txt(s, "Fallbacks: GPU tensor networks carry the production value if QAE depth stays infeasible; exact component loader if learned loaders are unstable.",
  { x: 0.5, y: 4.65, w: 9.0, h: 0.45, fontSize: 12, color: C.accent6, objectName: "Plan fallbacks" });
s.addNotes("30 Nov 2026 to 22 Jan 2027, using the QAI Ventures sandbox and GPU credits.");

// ------------------------------------------------------------------ 11. commercialization
s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Plan and impact" });
s.addText("Commercialization and impact", { placeholder: "title" });
const prod = [
  ["Open-core library", "exact joint-loss engine for multi-country, multi-peril pools"],
  ["Structuring workbench", "what-if on pool members, sub-limits, triggers in seconds"],
  ["Quantum module", "QAE for dependence the tensor network cannot hold"],
];
prod.forEach(([h, b], i) => {
  const y = 1.3 + i * 1.0;
  circleNum(s, i + 1, 0.5, y + 0.05, 0.45, `Product ${i + 1} badge`);
  txt(s, h, { x: 1.1, y, w: 3.9, h: 0.35, fontFace: THEME.headFontFace, fontSize: 15, bold: true, color: C.text2,
    objectName: `Product ${i + 1} heading` });
  txt(s, b, { x: 1.1, y: y + 0.38, w: 3.9, h: 0.5, fontSize: 13, color: C.text1, objectName: `Product ${i + 1} text` });
});
txt(s, "Customers: MDB treasuries, regional risk pools, ministries of finance, ILS arrangers and reinsurers, cat-model vendors.",
  { x: 0.5, y: 4.35, w: 4.6, h: 0.7, fontSize: 12, color: C.accent6, objectName: "Customers" });
card(s, 5.4, 1.3, 4.1, 3.75, "Impact card", C.text2);
txt(s, "Why exactness matters", { x: 5.65, y: 1.45, w: 3.6, h: 0.4, fontFace: THEME.headFontFace, fontSize: 16, bold: true,
  color: C.accent1, objectName: "Impact heading" });
stat(s, 5.65, 1.95, 3.6, "38%", "joint payout probability understated when cross-border dependence is ignored", "Impact stat 1", true);
stat(s, 5.65, 3.3, 3.6, "1.20% → 0.70%", "pool-loss exceedance after moving USD 10m per country to rain cover", "Impact stat 2", true);
s.addNotes("Exact joint tails shrink model-uncertainty loadings, support real diversification in pools and lower basis risk. The same engine applies to correlated credit defaults, operational loss and infrastructure outages.");

// ------------------------------------------------------------------ 12. closing
pres.addSection({ title: "Close" });
s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Close" });
s.addText("Exact today, quantum-ready for tomorrow", { placeholder: "title" });
const take = [
  "Exact joint tails for the ADB benchmark and 50-country pools, at machine precision",
  "A validated QAE pipeline with 1/N convergence and a linear-size oracle",
  "An honest map of where quantum is needed next: dense dependence",
];
take.forEach((t, i) => {
  circleNum(s, i + 1, 0.6, 1.6 + i * 0.85, 0.5, `Takeaway ${i + 1} badge`);
  txt(s, t, { x: 1.3, y: 1.6 + i * 0.85, w: 8.1, h: 0.5, fontSize: 16, color: C.background1, valign: "middle",
    objectName: `Takeaway ${i + 1}` });
});
txt(s, "Team Pig4 · Quoc-Hieu Nguyen (Viet Nam) · github.com/wokhyu/adb-quantum-joint-loss",
  { x: 0.6, y: 4.5, w: 8.8, h: 0.4, fontSize: 13, color: C.accent1, objectName: "Team line" });
s.addNotes("All numbers in this deck are produced by the code in the repository and can be regenerated with the scripts.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (APPLY_THEME) {
    const { applyTheme } = require(APPLY_THEME);
    await applyTheme(OUT, THEME);
  }
  console.log("wrote", path.relative(path.join(__dirname, ".."), OUT));
})();
