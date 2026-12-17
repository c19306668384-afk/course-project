// compile.js — 合成最终 PPTX
// 画布：13.333 x 7.5 英寸（与学校 VI 模板一致）；原始设计基于 10 x 5.625，
// 因此所有几何坐标与字号统一按 4/3 缩放，视觉比例保持不变（16pt → 21.33pt）。
const pptxgen = require("pptxgenjs");
const pres = new pptxgen();
pres.defineLayout({ name: "WIDE_SCHOOL", width: 13.333, height: 7.5 });
pres.layout = "WIDE_SCHOOL";
pres.author = "工业方向调研小组";
pres.title = "智能复合机器人技术深度调研汇报";

const SC = 4 / 3;
const scv = v => (typeof v === "number" ? v * SC : v);
function scaleRect(o) {
  if (!o || typeof o !== "object") return o;
  const r = { ...o };
  for (const k of ["x", "y", "w", "h", "rectRadius"]) {
    if (typeof r[k] === "number") r[k] = Math.round(r[k] * SC * 10000) / 10000;
  }
  if (typeof r.fontSize === "number") r.fontSize = Math.round(r.fontSize * SC * 100) / 100;
  if (typeof r.margin === "number") r.margin = r.margin * SC;
  if (Array.isArray(r.rowH)) r.rowH = r.rowH.map(v => v * SC);
  if (Array.isArray(r.colW)) r.colW = r.colW.map(v => v * SC);
  if (Array.isArray(r.margin)) r.margin = r.margin.map(v => v * SC);
  return r;
}
function scaleCellFontSize(rows) {
  // addTable 的单元格级 options.fontSize 也需要缩放
  return rows.map(row =>
    row.map(cell => {
      if (cell && typeof cell === "object" && cell.options && typeof cell.options.fontSize === "number") {
        return { text: cell.text, options: { ...cell.options, fontSize: Math.round(cell.options.fontSize * SC * 100) / 100 } };
      }
      return cell;
    })
  );
}
const _addSlide = pres.addSlide.bind(pres);
pres.addSlide = function () {
  const s = _addSlide();
  const _addText = s.addText.bind(s);
  s.addText = (t, o) => _addText(t, scaleRect(o));
  const _addShape = s.addShape.bind(s);
  s.addShape = (sh, o) => _addShape(sh, scaleRect(o));
  const _addImage = s.addImage.bind(s);
  s.addImage = o => _addImage(scaleRect(o));
  const _addTable = s.addTable.bind(s);
  s.addTable = (rows, o) => _addTable(scaleCellFontSize(rows), scaleRect(o));
  return s;
};

// 3 主色以内：深藏青 + 蓝 + 工业橙
const theme = {
  primary: "0B2545",   // 深藏青：标题/深色块
  secondary: "13678A", // 蓝：次级强调
  accent: "F18F01",    // 工业橙：高亮
  light: "BFD7EA",     // 浅蓝：辅助
  bg: "F5F8FB"         // 背景
};

const modules = ["m1", "m2", "m3", "m4", "m5", "m6"];
let n = 0;
for (const m of modules) {
  const mod = require(`./${m}.js`);
  for (const fn of mod) {
    n += 1;
    fn(pres, theme);
  }
}

pres.writeFile({ fileName: "./output/智能复合机器人技术深度调研汇报_工业方向.pptx" })
  .then(f => console.log("OK, slides =", n, "->", f));
