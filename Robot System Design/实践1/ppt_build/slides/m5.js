// m5.js — Slide 13 场景与用户 / Slide 14 系统架构 / Slide 15 流程与经济性
const { FONT_ZH, FONT_EN, header, badge, source } = require("./helpers");

function slide13(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "05 创新方案", "用户故事与试点场景");

  // 用户画像
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.08, w: 5.2, h: 0.62, fill: { color: theme.light }, rectRadius: 0.08 });
  s.addText([
    { text: "核心用户：", options: { bold: true, color: theme.secondary } },
    { text: "老周·生产主管，珠三角中小机加企业", options: { color: theme.primary } }
  ], { x: 0.78, y: 1.08, w: 4.9, h: 0.62, fontSize: 16, fontFace: FONT_ZH, valign: "middle", lineSpacingMultiple: 1.05 });

  // 用户故事
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.86, w: 5.2, h: 1.5, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
  s.addText("“机床一加工完，机器人自动开门—取件—装料—启动；只有异常才找我。”", {
    x: 0.82, y: 1.98, w: 4.8, h: 0.96, fontSize: 17, fontFace: FONT_ZH, color: theme.primary, valign: "top", lineSpacingMultiple: 1.2
  });
  s.addText("—— 用户故事：夜班少人值守、异常可控、可追溯", { x: 0.82, y: 2.96, w: 4.76, h: 0.34, fontSize: 16, fontFace: FONT_ZH, color: "8A93A3", align: "right" });

  // 试点场景
  const chips = ["3 台立式加工中心，相距 3–6 m", "单批 200–500 件，单循环 8 min", "深夜产能 = 现在的停机窗口"];
  chips.forEach((c, i) => {
    const y = 3.52 + i * 0.5;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 5.2, h: 0.42, fill: { color: "FDF1E0" }, rectRadius: 0.06 });
    s.addText(c, { x: 0.78, y, w: 4.9, h: 0.42, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, valign: "middle" });
  });

  // 右图（1.5:1）
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.05, y: 1.08, w: 3.45, h: 2.4, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
  s.addImage({ path: "imgs/image6.png", x: 6.16, y: 1.18, w: 3.23, h: 2.2 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.05, y: 3.62, w: 3.45, h: 1.32, fill: { color: theme.primary }, rectRadius: 0.1 });
  s.addText([
    { text: "痛点：", options: { bold: true, color: theme.accent } },
    { text: "夜班无人上下料而停床；熟练工被开门取件占用，无暇调机", options: { color: "FFFFFF" } }
  ], {
    x: 6.23, y: 3.74, w: 3.1, h: 1.1, fontSize: 16, fontFace: FONT_ZH, valign: "top", lineSpacingMultiple: 1.15
  });

  source(s, theme, "来源：报告第 4 章；需求证据见文末参考资料");
  badge(pres, s, theme, 13);
  s.addNotes("1 分钟：创新方案从'人'讲起——老周要的不是完全无人，而是夜班少人值守、异常可控、过程可追溯。试点只锁 3 台同类机床 + 一个工件族，是为控制首轮风险。");
}

function slide14(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "05 创新方案", "系统总体架构与安全红线");

  // 架构框图（1.56:1）
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 1.05, w: 6.55, h: 4.0, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
  s.addImage({ path: "imgs/image3.png", x: 0.62, y: 1.18, w: 6.31, h: 3.74 });

  // 右侧红线
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.25, y: 1.08, w: 2.25, h: 2.6, fill: { color: theme.primary }, rectRadius: 0.1 });
  s.addText("安全红线", { x: 7.42, y: 1.18, w: 1.9, h: 0.38, fontSize: 17, fontFace: FONT_ZH, color: theme.accent, bold: true });
  s.addText([
    { text: "机床控制权不交给上层软件", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "互锁逻辑由安全 PLC 硬件承担", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "上位系统只请求、只读状态", options: { bullet: { code: "2022" } } }
  ], { x: 7.42, y: 1.6, w: 1.95, h: 2.0, fontSize: 16, fontFace: FONT_ZH, color: "FFFFFF", lineSpacingMultiple: 1.15, bulletIndent: 6, valign: "top" });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.25, y: 3.82, w: 2.25, h: 1.22, fill: { color: "FDF1E0" }, rectRadius: 0.1 });
  s.addText("设计要点：导航精度 ≠ 装夹精度，二者必须分层实现", {
    x: 7.4, y: 3.94, w: 1.95, h: 1.0, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, valign: "top", lineSpacingMultiple: 1.15
  });

  source(s, theme, "架构为小组自绘；安全要求依据 ISO 3691-4:2023、ISO 10218:2025");
  badge(pres, s, theme, 14);
  s.addNotes("1 分钟：从上往下走一遍——MES 下发任务，决策层（调度/SLAM/规划/视觉/日志）→ 感知层（安全激光与导航激光隔离、CNC I/O 读状态）→ 执行层。重点讲红色安全互锁条：硬件红线不依赖任何软件。");
}

function slide15(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "05 创新方案", "工作流程与经济可行性");

  // 左：状态机（竖图 0.77:1）
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 1.05, w: 3.0, h: 4.0, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
  s.addImage({ path: "imgs/image4.png", x: 0.72, y: 1.12, w: 2.62, h: 3.4 });
  s.addText("任一确认不通过 → 安全停机 + 人工接管", {
    x: 0.6, y: 4.6, w: 2.85, h: 0.42, fontSize: 16, fontFace: FONT_ZH, color: "6B7686", align: "center", valign: "top"
  });

  // 右：经济性
  const rows = [
    ["产能上限", "“零等待”最多服务 4 台 CNC，推荐配 3 台"],
    ["经济临界 N* ≈ 3", "N ≥ 3 更省；N = 4 时年省约 15.7 万元"],
    ["回收期（相对人工）", "悲观 12.8 年 ｜ 基准 2.8 年 ｜ 乐观 1.2 年"],
    ["适用边界", "机台分散、多排、负荷错峰的车间"]
  ];
  rows.forEach((r, i) => {
    const y = 1.08 + i * 0.86;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.75, y, w: 5.75, h: 0.76, fill: { color: "FFFFFF" }, rectRadius: 0.08 });
    s.addShape(pres.shapes.RECTANGLE, { x: 3.75, y, w: 0.08, h: 0.76, fill: { color: i === 1 ? theme.accent : theme.secondary } });
    s.addText(r[0], { x: 3.92, y: y + 0.04, w: 1.9, h: 0.68, fontSize: 16, fontFace: FONT_ZH, color: theme.secondary, bold: true, valign: "middle" });
    s.addText(r[1], { x: 5.9, y: y + 0.04, w: 3.5, h: 0.68, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", valign: "middle", lineSpacingMultiple: 1.05 });
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.75, y: 4.56, w: 5.75, h: 0.48, fill: { color: "FDF1E0" }, rectRadius: 0.06 });
  s.addText("说明性估算：正式结论须以现场台账与报价重算", {
    x: 3.9, y: 4.56, w: 5.5, h: 0.48, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, valign: "middle"
  });

  source(s, theme, "来源：报告 §4.6 TCO / 增量 NPV 算例（估算值）");
  badge(pres, s, theme, 15);
  s.addNotes("1 分 20 秒（本页信息量大）：左边状态机强调'每步确认+异常不盲走'；右边经济性抓三个数——最多服务 4 台、经济临界 3 台、基准回收期 2.8 年。主动声明是估算并给出适用边界，体现不夸大。");
}

module.exports = [slide13, slide14, slide15];
