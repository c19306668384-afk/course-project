// m1.js — Slide 1 封面 / Slide 2 目录 / Slide 3 行业背景
const { FONT_ZH, FONT_EN, header, badge, source } = require("./helpers");

function slide01(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.primary };

  // 右下场景照片（2:1）
  s.addImage({ path: "imgs/image2.png", x: 5.3, y: 3.31, w: 4.7, h: 2.315 });

  // 顶部课程标签
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.55, y: 0.6, w: 4.05, h: 0.42, fill: { color: theme.accent }, rectRadius: 0.21
  });
  s.addText("《机器人系统设计》深度调研汇报", {
    x: 0.55, y: 0.6, w: 4.05, h: 0.42, fontSize: 16, fontFace: FONT_ZH,
    color: "FFFFFF", bold: true, align: "center", valign: "middle"
  });

  // 主标题
  s.addText("智能复合机器人技术深度调研", {
    x: 0.55, y: 1.25, w: 8.9, h: 0.95, fontSize: 40, fontFace: FONT_ZH,
    color: "FFFFFF", bold: true, valign: "middle"
  });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.58, y: 2.32, w: 1.1, h: 0.07, fill: { color: theme.accent } });
  s.addText("底盘 + 机械臂 ｜ 工业方向：CNC 上下料与车间内部物流", {
    x: 0.55, y: 2.5, w: 8.9, h: 0.5, fontSize: 22, fontFace: FONT_ZH,
    color: theme.light, valign: "middle"
  });

  // 信息行
  s.addText([
    { text: "汇报小组：", options: { color: theme.light, bold: true, breakLine: false } },
    { text: "陈丽婷 · 黄麟杰 · 邱锋", options: { color: "FFFFFF", breakLine: true } },
    { text: "指导教师：", options: { color: theme.light, bold: true, breakLine: false } },
    { text: "王慧元 · 苏伯超", options: { color: "FFFFFF" } }
  ], { x: 0.55, y: 3.55, w: 4.6, h: 0.9, fontSize: 16, fontFace: FONT_ZH, valign: "top", lineSpacingMultiple: 1.45 });
  s.addText("2026 年 10 月", {
    x: 0.55, y: 4.6, w: 3, h: 0.4, fontSize: 16, fontFace: FONT_ZH, color: theme.light
  });

  s.addNotes("开场（30 秒）：我们是工业方向小组，聚焦 CNC 上下料与车间内部物流。一句话点题：复合机器人 = AMR 底盘 + 机械臂，解决'固定臂够不到、纯 AGV 没有手'的问题。");
}

function slide02(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "汇报主线", "目录：从问题到方案");

  const items = [
    ["01", "行业背景与痛点"], ["02", "技术原理深度解构"], ["03", "主流方案多维对比"],
    ["04", "典型应用案例剖析"], ["05", "创新方案设计"], ["06", "总结与展望"]
  ];
  items.forEach((it, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 4.6, y = 1.25 + row * 1.18;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y, w: 4.2, h: 0.92, fill: { color: "FFFFFF" }, rectRadius: 0.1,
      shadow: { type: "outer", blur: 6, offset: 2, angle: 90, color: "D8E0EA", opacity: 0.6 }
    });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.18, y: y + 0.2, w: 0.62, h: 0.52, fill: { color: i === 4 ? theme.accent : theme.secondary }, rectRadius: 0.1 });
    s.addText(it[0], { x: x + 0.18, y: y + 0.2, w: 0.62, h: 0.52, fontSize: 20, fontFace: FONT_EN, color: "FFFFFF", bold: true, align: "center", valign: "middle" });
    s.addText(it[1], { x: x + 0.95, y, w: 3.1, h: 0.92, fontSize: 19, fontFace: FONT_ZH, color: theme.primary, bold: true, valign: "middle" });
  });

  source(s, theme, "主线遵循任务书：背景 → 原理 → 对比 → 案例 → 创新 → 展望（12 分钟）");
  s.addNotes("15 秒带过：按任务书建议的主线，重点在 02 技术解构、04 案例剖析、05 创新方案。05 用橙色标出，是本组工作的落点。");
}

function slide03(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "01 行业背景", "全球大盘扩张，复合机器人逆势高增长");

  const cards = [
    ["54.2 万台", "全球新装工业机器人（2024）", "连续 4 年超 50 万台"],
    ["54%", "中国占全球新装量比重", "约 29.5 万台；在役超 200 万"],
    ["+24.8%", "复合机器人销量增速（2024）", "约 1560 台，逆势最高增长"]
  ];
  cards.forEach((c, i) => {
    const x = 0.6 + i * 3.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.12, w: 2.85, h: 1.72, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.12, w: 0.09, h: 1.72, fill: { color: theme.accent } });
    s.addText(c[0], { x: x + 0.2, y: 1.2, w: 2.5, h: 0.62, fontSize: 34, fontFace: FONT_EN, color: theme.secondary, bold: true, valign: "middle" });
    s.addText(c[1], { x: x + 0.2, y: 1.88, w: 2.5, h: 0.36, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, bold: true, valign: "top" });
    s.addText(c[2], { x: x + 0.2, y: 2.26, w: 2.5, h: 0.52, fontSize: 16, fontFace: FONT_ZH, color: "6B7686", valign: "top" });
  });

  const chips = [
    ["1500+ 台", "2025H1 销量·含出口"],
    ["≈10 亿元", "2025H1 销售金额"],
    ["30%", "海外订单占比"],
    ["51%", "半导体第一大应用"]
  ];
  chips.forEach((c, i) => {
    const x = 0.6 + i * 2.28;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.08, w: 2.12, h: 1.06, fill: { color: theme.primary }, rectRadius: 0.08 });
    s.addText(c[0], { x, y: 3.16, w: 2.12, h: 0.42, fontSize: 22, fontFace: FONT_EN, color: theme.accent, bold: true, align: "center", valign: "middle" });
    s.addText(c[1], { x: x + 0.06, y: 3.58, w: 2.0, h: 0.52, fontSize: 16, fontFace: FONT_ZH, color: "FFFFFF", align: "center", valign: "top" });
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.36, w: 8.8, h: 0.6, fill: { color: "FDF1E0" }, rectRadius: 0.08 });
  s.addText([
    { text: "结论：", options: { bold: true, color: theme.accent } },
    { text: "工业制造是当前唯一规模化部署方向，复合机器人正处于放量起点。", options: { color: theme.primary } }
  ], { x: 0.8, y: 4.36, w: 8.5, h: 0.6, fontSize: 17, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "数据来源：IFR《World Robotics 2025》；CMR 蓝皮书（2025 版）");
  badge(pres, s, theme, 3);
  s.addNotes("1 分钟：先用 IFR 大盘数据建立'全球扩张'的背景，再聚焦到复合机器人这个小而快的细分——增速 24.8%、2025H1 就卖了 1500 多台，半导体占一半以上。强调数字都有一手来源。");
}

module.exports = [slide01, slide02, slide03];
