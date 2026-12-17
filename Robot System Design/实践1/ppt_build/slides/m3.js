// m3.js — Slide 7 手眼协同 / Slide 8 核心论点 / Slide 9 国外产品对比
const { FONT_ZH, FONT_EN, header, badge, source } = require("./helpers");

function slide07(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "02 技术解构", "视觉感知与手眼标定：让“看”对准“抓”");

  const cols = [
    ["Eye-in-Hand（腕部相机）", ["随臂移动，近距离精细测量", "标定相机与末端执行器的变换", "缺点：视野受限、易被工件遮挡"], theme.secondary],
    ["Eye-to-Hand（固定相机）", ["固定全局视野，覆盖整个工位", "标定相机与机器人基座的变换", "缺点：距离远，近距细节不足"], theme.accent]
  ];
  cols.forEach((c, i) => {
    const x = 0.6 + i * 4.55;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.1, w: 4.25, h: 2.0, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.1, w: 0.09, h: 2.0, fill: { color: c[2] } });
    s.addText(c[0], { x: x + 0.22, y: 1.2, w: 3.9, h: 0.42, fontSize: 18, fontFace: FONT_ZH, color: theme.primary, bold: true });
    s.addText(c[1].map(t => ({ text: t, options: { bullet: { code: "2022" }, breakLine: true } })), {
      x: x + 0.22, y: 1.68, w: 3.85, h: 1.3, fontSize: 16, fontFace: FONT_ZH, color: "3A4658",
      lineSpacingMultiple: 1.18, bulletIndent: 8, valign: "top"
    });
  });

  // AX = XB
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 3.28, w: 8.8, h: 0.94, fill: { color: theme.primary }, rectRadius: 0.1 });
  s.addText("A·X = X·B", { x: 0.85, y: 3.28, w: 2.3, h: 0.94, fontSize: 24, fontFace: FONT_EN, color: theme.accent, bold: true, valign: "middle" });
  s.addText("求“相机系 → 基座系”的固定变换 X，≥3 组运动位姿即可解出——视觉测量由此统一到机器人坐标系", {
    x: 3.2, y: 3.28, w: 6.05, h: 0.94, fontSize: 16, fontFace: FONT_ZH, color: "FFFFFF", valign: "middle"
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.4, w: 8.8, h: 0.58, fill: { color: "FDF1E0" }, rectRadius: 0.08 });
  s.addText([
    { text: "视觉的价值：", options: { bold: true, color: theme.accent } },
    { text: "SLAM 偏差 50–100 mm → 加视觉 ≤10 mm；腕部视觉精调至毫米级。", options: { color: theme.primary } }
  ], { x: 0.8, y: 4.4, w: 8.5, h: 0.58, fontSize: 17, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "来源：Tsai & Lenz (1989)；KittingBot (2018)；KMR iiwa 研究");
  badge(pres, s, theme, 7);
  s.addNotes("1 分钟：两种相机布局一句话区分——腕部的管'精'、固定的管'全局'。AX=XB 不展开推导，只讲物理意义：把相机看到的换算成机械臂坐标，这是'看→抓'的数学接口。");
}

function slide08(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.primary };

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 4.1, y: 0.5, w: 1.8, h: 0.44, fill: { color: theme.accent }, rectRadius: 0.22 });
  s.addText("核心论点", { x: 4.1, y: 0.5, w: 1.8, h: 0.44, fontSize: 17, fontFace: FONT_ZH, color: "FFFFFF", bold: true, align: "center", valign: "middle" });

  s.addText("末端操作精度不是单点指标，而是一条串联的精度链；\n工程真难点不在单点算法，而在导航、识别、控制、规划的紧耦合实时集成。", {
    x: 0.7, y: 1.15, w: 8.6, h: 1.5, fontSize: 24, fontFace: FONT_ZH, color: "FFFFFF", bold: true,
    align: "center", valign: "middle", lineSpacingMultiple: 1.25
  });

  // 精度链
  const chain = [
    ["底盘停靠", "建图后 <2.5–7 mm"],
    ["臂重复定位", "约 ±0.1 mm"],
    ["视觉纠偏", "毫米 → 亚毫米"],
    ["标定偏置", "残余误差最小化"]
  ];
  chain.forEach((c, i) => {
    const x = 0.55 + i * 2.34;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.95, w: 2.0, h: 1.05, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
    s.addText(c[0], { x, y: 3.05, w: 2.0, h: 0.4, fontSize: 17, fontFace: FONT_ZH, color: theme.primary, bold: true, align: "center" });
    s.addText(c[1], { x, y: 3.46, w: 2.0, h: 0.44, fontSize: 16, fontFace: FONT_ZH, color: theme.secondary, align: "center" });
    if (i < 3) {
      s.addText("→", { x: x + 2.0, y: 3.15, w: 0.36, h: 0.6, fontSize: 22, fontFace: FONT_EN, color: theme.accent, bold: true, align: "center" });
    }
  });

  s.addShape(pres.shapes.LINE, { x: 0.55, y: 4.35, w: 8.9, h: 0, line: { color: "3D5A80", width: 1 } });
  s.addText([
    { text: "旁证：", options: { bold: true, color: theme.accent } },
    { text: "同一硬件、三支队伍、三种软件平台的对比实验表明——系统鲁棒性主要取决于视觉与集成，而非单点算法。", options: { color: "D7E3F4" } }
  ], { x: 0.7, y: 4.45, w: 8.6, h: 0.62, fontSize: 16, fontFace: FONT_ZH, valign: "top", lineSpacingMultiple: 1.15 });

  s.addText("来源：SPIE 2008；James 等, Procedia CIRP 2022", {
    x: 0.7, y: 5.14, w: 8.4, h: 0.36, fontSize: 16, fontFace: FONT_ZH, color: "7C93B5", valign: "middle"
  });
  badge(pres, s, theme, 8);
  s.addNotes("本页是全组最具价值的发现，放慢语速（1 分钟）：任一环节误差增大都会抬高末端总误差。KMR 研究结论：'底盘先到合适位置，臂做最终微调'——所以不要求底盘单独达到臂级精度。这直接支撑第 5 章方案的分层定位设计。");
}

function slide09(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "03 方案对比", "国外代表产品：四种技术路线对比");

  const hdr = { bold: true, color: "FFFFFF", fill: { color: theme.primary }, fontFace: FONT_ZH, fontSize: 16, align: "center", valign: "middle" };
  const cell = { fontFace: FONT_ZH, fontSize: 16, color: "3A4658", valign: "middle" };
  const name = { fontFace: FONT_EN, fontSize: 16, bold: true, color: theme.secondary, valign: "middle" };
  const rows = [
    [{ text: "产品", options: hdr }, { text: "导航 / 定位", options: hdr }, { text: "底盘负载", options: hdr }, { text: "机械臂配置", options: hdr }, { text: "典型场景", options: hdr }],
    [{ text: "KUKA KMR iiwa", options: name }, { text: "麦轮全向，标称 ±5 mm", options: cell }, { text: "≤200 kg", options: cell }, { text: "LBR iiwa 7 轴，14 kg，±0.1 mm", options: cell }, { text: "高价值制造、NDT 检测", options: cell }],
    [{ text: "MiR MC600", options: name }, { text: "自主移动", options: cell }, { text: "600 kg", options: cell }, { text: "UR20 / UR30", options: cell }, { text: "高负载工业自动化", options: cell }],
    [{ text: "Omron LD-250", options: name }, { text: "自主移动，1.2 m/s", options: cell }, { text: "250 kg，续航 10–13 h", options: cell }, { text: "可加装臂", options: cell }, { text: "车间物流搬运", options: cell }],
    [{ text: "Fetch", options: name }, { text: "ROS 导航栈", options: cell }, { text: "整机 113 kg", options: cell }, { text: "7 轴，6 kg", options: cell }, { text: "科研平台（ROS/MoveIt）", options: cell }]
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.12, w: 9.0, colW: [1.85, 2.1, 1.55, 2.0, 1.5],
    rowH: [0.5, 0.62, 0.62, 0.62, 0.62],
    border: { pt: 1, color: "D5DEE8" }, fill: { color: "FFFFFF" }, margin: 0.06
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.42, w: 8.8, h: 0.56, fill: { color: "FDF1E0" }, rectRadius: 0.08 });
  s.addText([
    { text: "小结：", options: { bold: true, color: theme.accent } },
    { text: "国外领先在整机集成、安全认证与长期数据积累。", options: { color: theme.primary } }
  ], { x: 0.8, y: 4.42, w: 8.5, h: 0.56, fontSize: 17, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "来源：KUKA / MiR / OMRON 官网；Fetch 研究版文档");
  badge(pres, s, theme, 9);
  s.addNotes("45 秒：不逐格念表。抓两条——KMR iiwa 是'全向底盘+7轴协作臂'的代表（我们精度链数据的来源）；MiR MC600 走高负载路线（600kg）。反差最大的是 Fetch，正好引出下一章案例。");
}

module.exports = [slide07, slide08, slide09];
