// m6.js — Slide 16 创新点与风险 / Slide 17 总结与展望 / Slide 18 致谢
const { FONT_ZH, FONT_EN, header, badge, source } = require("./helpers");

function slide16(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "05 创新方案", "创新点与风险控制");

  // 左：创新点
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.1, w: 4.3, h: 3.3, fill: { color: theme.primary }, rectRadius: 0.1 });
  s.addText("创新点：以“机台工位模板”为复用单位", { x: 0.8, y: 1.24, w: 3.9, h: 0.72, fontSize: 18, fontFace: FONT_ZH, color: theme.accent, bold: true, lineSpacingMultiple: 1.1 });
  s.addText([
    { text: "分层定位：AMR 粗到站 → 工位基准二次配准", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "工单 / 工件 ID / 程序号三方交叉核对", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "每步操作结果确认 + 有限自主恢复", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "明确人工接管边界 + 任务事务回滚", options: { bullet: { code: "2022" }, breakLine: true } },
    { text: "换型只改“工位模板”，不重写程序", options: { bullet: { code: "2022" } } }
  ], { x: 0.8, y: 2.0, w: 3.9, h: 1.9, fontSize: 16, fontFace: FONT_ZH, color: "FFFFFF", lineSpacingMultiple: 1.22, bulletIndent: 8, valign: "top" });
  s.addText("定位：系统集成与应用模式创新，不声称新算法 / 行业首创", {
    x: 0.8, y: 3.92, w: 3.9, h: 0.44, fontSize: 16, fontFace: FONT_ZH, color: theme.light, valign: "top"
  });

  // 右：风险表
  const hdr = { bold: true, color: "FFFFFF", fill: { color: theme.secondary }, fontFace: FONT_ZH, fontSize: 16, align: "center", valign: "middle" };
  const cell = { fontFace: FONT_ZH, fontSize: 16, color: "3A4658", valign: "middle" };
  const rows = [
    [{ text: "风险", options: hdr }, { text: "控制与验证", options: hdr }],
    [{ text: "程序 / 工件错配", options: cell }, { text: "三方核对，冲突即锁定禁启动", options: cell }],
    [{ text: "标定漂移", options: cell }, { text: "每次到站复测基准，不足不动", options: cell }],
    [{ text: "油污 / 反光误识别", options: cell }, { text: "抗污染布置 + 抓放独立确认", options: cell }],
    [{ text: "人员侵入 / 互锁冲突", options: cell }, { text: "安全 PLC + 区域监控停机", options: cell }],
    [{ text: "经济性不达标", options: cell }, { text: "N < 3 或无夜间订单即止损", options: cell }]
  ];
  s.addTable(rows, {
    x: 5.1, y: 1.1, w: 4.4, colW: [1.75, 2.65],
    rowH: [0.42, 0.56, 0.56, 0.56, 0.56, 0.56],
    border: { pt: 1, color: "D5DEE8" }, fill: { color: "FFFFFF" }, margin: 0.05
  });

  source(s, theme, "来源：报告 §4.7 创新点与价值、§4.8 风险登记与应对");
  badge(pres, s, theme, 16);
  s.addNotes("50 秒：创新点先说'不是什么'——不是新算法，是把已知要素组织成可恢复的控制策略，这份诚实本身就是加分项。右边风险表挑两条讲透：程序错配怎么防、经济性不达标怎么停。");
}

function slide17(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "06 总结展望", "三点结论与四个展望方向");

  const concl = [
    ["①", "价值定位：操作能力的流动化", "UR 证明固定操作已成熟；复合机器人把操作能力带到分散工位"],
    ["②", "边界比能力更重要", "Fetch 警示：hype 顶点收购、细分过窄，规模化远难于样机"],
    ["③", "本组方案只在特定条件成立", "经济临界 N* ≈ 3、基准回收期 2.8 年；直线布局桁架更优"]
  ];
  concl.forEach((c, i) => {
    const y = 1.1 + i * 1.02;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y, w: 8.8, h: 0.9, fill: { color: "FFFFFF" }, rectRadius: 0.08 });
    s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y, w: 0.09, h: 0.9, fill: { color: theme.accent } });
    s.addText(c[0] + " " + c[1], { x: 0.85, y: y + 0.08, w: 8.3, h: 0.38, fontSize: 17, fontFace: FONT_ZH, color: theme.primary, bold: true });
    s.addText(c[2], { x: 0.85, y: y + 0.5, w: 8.3, h: 0.36, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", valign: "top" });
  });

  s.addText("展望（基于调研发现与行业证据）", { x: 0.6, y: 4.24, w: 5, h: 0.36, fontSize: 17, fontFace: FONT_ZH, color: theme.primary, bold: true });
  const outlook = ["具身智能：规划 + 人审批 + 遥操作", "5G 云化：调度上云、安全留本地", "数字孪生：工位模板预配置", "多机调度：错峰排队是关键"];
  outlook.forEach((o, i) => {
    const x = 0.6 + i * 2.24;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 4.62, w: 2.08, h: 0.62, fill: { color: theme.light }, rectRadius: 0.08 });
    s.addText(o, { x: x + 0.07, y: 4.62, w: 1.94, h: 0.62, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, valign: "middle", lineSpacingMultiple: 1.05 });
  });

  source(s, theme, "来源：报告第 5 章；Al-Hussaini 等（arXiv:2010.04899）；RSS 2022 大规模部署经验");
  badge(pres, s, theme, 17);
  s.addNotes("1 分钟：三点结论对应三个章节——原理（精度链）、案例（UR vs Fetch）、方案（条件成立）。展望四条各一句话，落点是结束语：下一程不是'更像人'，而是可靠性、可恢复性、经济性做成可现场检验的工程指标。");
}

function slide18(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.primary };

  s.addShape(pres.shapes.RECTANGLE, { x: 0.58, y: 1.55, w: 1.1, h: 0.07, fill: { color: theme.accent } });
  s.addText("谢谢聆听，敬请指正", {
    x: 0.55, y: 1.75, w: 8.9, h: 1.0, fontSize: 40, fontFace: FONT_ZH, color: "FFFFFF", bold: true, valign: "middle"
  });
  s.addText("Q & A ｜ 欢迎围绕精度链、协同控制与创新方案提问", {
    x: 0.55, y: 2.85, w: 8.9, h: 0.5, fontSize: 20, fontFace: FONT_ZH, color: theme.light, valign: "middle"
  });

  s.addShape(pres.shapes.LINE, { x: 0.55, y: 3.85, w: 8.9, h: 0, line: { color: "3D5A80", width: 1 } });
  s.addText([
    { text: "汇报小组：", options: { color: theme.light, bold: true } },
    { text: "陈丽婷 · 黄麟杰 · 邱锋", options: { color: "FFFFFF" } },
    { text: "      指导教师：", options: { color: theme.light, bold: true } },
    { text: "王慧元 · 苏伯超", options: { color: "FFFFFF" } }
  ], { x: 0.55, y: 4.05, w: 8.9, h: 0.45, fontSize: 16, fontFace: FONT_ZH, valign: "middle" });
  s.addText("《机器人系统设计》深度调研 · 工业方向（CNC 上下料与车间内部物流）· 2026 年 10 月", {
    x: 0.55, y: 4.55, w: 8.9, h: 0.45, fontSize: 16, fontFace: FONT_ZH, color: "7C93B5", valign: "middle"
  });

  s.addNotes("答辩准备：全组成员都准备回答。常见问题预案——①为什么不用桁架？（机台分散/多排/布局会变时才选移动）②视觉被油污遮挡怎么办？（独立确认+人工接管，不盲走）③为什么不做到完全无人？（半自主策略：模型规划+人审批+遥操作）。");
}

module.exports = [slide16, slide17, slide18];
