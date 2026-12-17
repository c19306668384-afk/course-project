// m2.js — Slide 4 三层痛点 / Slide 5 系统总览 / Slide 6 导航定位
const { FONT_ZH, FONT_EN, header, badge, source } = require("./helpers");

function slide04(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "01 行业背景", "三层痛点：为何是工业、为何是复合机器人");

  const cols = [
    ["生产端", "物流是整厂效率的“隐性瓶颈”", [
      "多品种小批量，换线频繁",
      "传统 AGV 路径僵化、错漏料",
      "人工成本上行、招工难"
    ]],
    ["技术端", "不是“AMR + 臂”那么简单", [
      "停靠精度链、振动传递",
      "手眼协同与标定",
      "两套控制系统统一集成"
    ]],
    ["产业端", "成熟度与成本仍是门槛", [
      "投资高，价格战增收不增利",
      "生态碎片化、集中度低",
      "销量仅千余台，仍处早期"
    ]]
  ];
  cols.forEach((c, i) => {
    const x = 0.6 + i * 3.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.1, w: 2.85, h: 2.98, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.18, y: 1.26, w: 1.0, h: 0.4, fill: { color: theme.secondary }, rectRadius: 0.08 });
    s.addText(c[0], { x: x + 0.18, y: 1.26, w: 1.0, h: 0.4, fontSize: 17, fontFace: FONT_ZH, color: "FFFFFF", bold: true, align: "center", valign: "middle" });
    s.addText(c[1], { x: x + 0.18, y: 1.82, w: 2.55, h: 0.62, fontSize: 16, fontFace: FONT_ZH, color: theme.accent, bold: true, valign: "top", lineSpacingMultiple: 1.08 });
    s.addText(c[2].map(t => ({ text: t, options: { bullet: { code: "2022" }, breakLine: true } })), {
      x: x + 0.18, y: 2.56, w: 2.55, h: 1.4, fontSize: 16, fontFace: FONT_ZH,
      color: "3A4658", valign: "top", lineSpacingMultiple: 1.15, bulletIndent: 8
    });
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.28, w: 8.8, h: 0.68, fill: { color: theme.primary }, rectRadius: 0.08 });
  s.addText([
    { text: "核心矛盾：", options: { bold: true, color: theme.accent } },
    { text: "底盘“会动、相对软” × 机械臂“要静、高精度”——耦合产生单机不存在的新问题。", options: { color: "FFFFFF" } }
  ], { x: 0.8, y: 4.28, w: 8.45, h: 0.68, fontSize: 17, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "来源：CMR 蓝皮书（2025）；IFR 移动机器人白皮书");
  badge(pres, s, theme, 4);
  s.addNotes("1 分钟：三层痛点层层递进——生产端有需求，技术端有难点（这正是调研价值），产业端有门槛（这是创新方案要回应的）。收在核心矛盾：'动'与'精'的耦合。");
}

function slide05(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "02 技术解构", "感知—决策—执行：复合机器人系统构成");

  // 左：三层架构图（原图 1.37:1）
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 1.05, w: 5.5, h: 3.95, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
  s.addImage({ path: "imgs/image1.png", x: 0.62, y: 1.15, w: 5.26, h: 3.75 });

  // 右：能力边界
  s.addText("三者的能力边界", { x: 6.25, y: 1.02, w: 3.2, h: 0.4, fontSize: 18, fontFace: FONT_ZH, color: theme.primary, bold: true });
  const rows = [
    ["AGV", "导线/磁条导引，路径固定，只搬运", "9AA8B8"],
    ["AMR", "自主建图避障，会移动，不操作", theme.secondary],
    ["复合机器人", "移动 + 操作一体化（Type C）", theme.accent]
  ];
  rows.forEach((r, i) => {
    const y = 1.48 + i * 1.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.25, y, w: 3.25, h: 0.95, fill: { color: "FFFFFF" }, rectRadius: 0.08 });
    s.addShape(pres.shapes.RECTANGLE, { x: 6.25, y, w: 0.08, h: 0.95, fill: { color: r[2] } });
    s.addText(r[0], { x: 6.42, y: y + 0.05, w: 2.9, h: 0.34, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, bold: true });
    s.addText(r[1], { x: 6.42, y: y + 0.4, w: 2.95, h: 0.52, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", valign: "top", lineSpacingMultiple: 1.05 });
  });
  s.addText("安全与 MES 调度为横切层，贯穿三层", {
    x: 6.25, y: 4.66, w: 3.25, h: 0.4, fontSize: 16, fontFace: FONT_ZH, color: "6B7686", valign: "top"
  });

  source(s, theme, "架构图为小组自绘；分类依据：IFR 白皮书、ANSI/RIA R15.08");
  badge(pres, s, theme, 5);
  s.addNotes("1 分钟：先给读者一张'总地图'——三层闭环 + 两个横切层。右侧一句话区分 AGV/AMR/复合机器人，引出后面所有技术细节都挂在这张图上。");
}

function slide06(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "02 技术解构", "导航定位：从 93 mm 到毫米级");

  // 左：精度阶梯
  const steps = [
    ["① 纯航迹推算", "旋转工况误差 ≈93 mm，累计 >100 mm", "E8B4A0"],
    ["② SLAM + AMCL 激光建图", "建图后横移 <2 mm，低速工况 <2.5 mm", theme.light],
    ["③ 视觉 / AR 标签二次纠偏", "50–100 mm → ≤10 mm；独立研究 0.19 mm", "BFDCC5"]
  ];
  steps.forEach((st, i) => {
    const y = 1.12 + i * 1.06, x = 0.6 + i * 0.35, w = 5.3 - i * 0.7;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.88, fill: { color: "FFFFFF" }, rectRadius: 0.08 });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.09, h: 0.88, fill: { color: st[2] } });
    s.addText(st[0], { x: x + 0.2, y: y + 0.06, w: w - 0.35, h: 0.34, fontSize: 17, fontFace: FONT_ZH, color: theme.primary, bold: true });
    s.addText(st[1], { x: x + 0.2, y: y + 0.42, w: w - 0.35, h: 0.42, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", valign: "top" });
  });

  // 右：算法分工
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 6.55, y: 1.12, w: 2.95, h: 3.1, fill: { color: theme.primary }, rectRadius: 0.1 });
  s.addText("算法分工", { x: 6.75, y: 1.24, w: 2.55, h: 0.4, fontSize: 18, fontFace: FONT_ZH, color: theme.accent, bold: true });
  s.addText([
    { text: "全局规划：A*（f=g+h）、JPS", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "局部避障：DWA / TEB，毫秒级", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "融合：激光 + IMU + 里程计", options: { bullet: { code: "2022" } } }
  ], { x: 6.75, y: 1.72, w: 2.6, h: 2.3, fontSize: 16, fontFace: FONT_ZH, color: "FFFFFF", lineSpacingMultiple: 1.25, bulletIndent: 8, valign: "top" });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.4, w: 8.9, h: 0.6, fill: { color: "FDF1E0" }, rectRadius: 0.08 });
  s.addText([
    { text: "警示：", options: { bold: true, color: theme.accent } },
    { text: "底盘自报位姿（亚毫米）比实测（3.5–5 mm）更乐观——不能只信本体回传数据。", options: { color: theme.primary } }
  ], { x: 0.8, y: 4.4, w: 8.55, h: 0.6, fontSize: 17, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "实测：KMR iiwa 部署研究（arXiv:2406.06353）；导航综述（2023）");
  badge(pres, s, theme, 6);
  s.addNotes("1 分 10 秒：讲精度阶梯——纯航迹推算 93mm 不能用，SLAM 建图后 <2.5mm，视觉纠偏再往毫米级压。右侧一句话讲算法分工即可，重点落在'底盘会高估自身精度'这个反直觉发现。");
}

module.exports = [slide04, slide05, slide06];
