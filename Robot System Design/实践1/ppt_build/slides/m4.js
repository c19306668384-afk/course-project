// m4.js — Slide 10 国内格局 / Slide 11 UR 成功案例 / Slide 12 Fetch 失败案例
const { FONT_ZH, FONT_EN, header, badge, source } = require("./helpers");

function slide10(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "03 方案对比", "国内竞争格局：三类玩家向“融合”汇聚");

  const chips = ["AMR 系：新松·海康·仙工", "机械臂系：节卡·越疆等", "大模型 / 人形系入场"];
  chips.forEach((c, i) => {
    const x = 0.6 + i * 3.05;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.06, w: 2.85, h: 0.5, fill: { color: theme.light }, rectRadius: 0.1 });
    s.addText(c, { x, y: 1.06, w: 2.85, h: 0.5, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, bold: true, align: "center", valign: "middle" });
  });

  const hdr = { bold: true, color: "FFFFFF", fill: { color: theme.primary }, fontFace: FONT_ZH, fontSize: 16, align: "center", valign: "middle" };
  const cell = { fontFace: FONT_ZH, fontSize: 16, color: "3A4658", valign: "middle" };
  const name = { fontFace: FONT_ZH, fontSize: 16, bold: true, color: theme.secondary, valign: "middle" };
  const rows = [
    [{ text: "厂商", options: hdr }, { text: "形态定位", options: hdr }, { text: "精度（厂商口径）", options: hdr }, { text: "特点", options: hdr }],
    [{ text: "新松多可", options: name }, { text: "AMR 系 + 机械臂复合", options: cell }, { text: "最高 ±0.05 mm", options: cell }, { text: "半导体封测出口·负载 3–20 kg", options: cell }],
    [{ text: "斯坦德", options: name }, { text: "平台化复合方案", options: cell }, { text: "到站视觉二次纠偏", options: cell }, { text: "“1+N+X”，洁净车间批量交付", options: cell }],
    [{ text: "节卡", options: name }, { text: "协作臂向移动复合延伸", options: cell }, { text: "±0.02 mm（Zu7）", options: cell }, { text: "臂负载 3–30 kg", options: cell }],
    [{ text: "遨博 AUBO", options: name }, { text: "与底盘厂商组合成方案", options: cell }, { text: "±0.02 mm（i 系列）", options: cell }, { text: "臂负载 3–20 kg", options: cell }]
  ];
  s.addTable(rows, {
    x: 0.5, y: 1.72, w: 9.0, colW: [1.6, 2.5, 2.0, 2.9],
    rowH: [0.42, 0.54, 0.54, 0.54, 0.54],
    border: { pt: 1, color: "D5DEE8" }, fill: { color: "FFFFFF" }, margin: 0.05
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.56, w: 8.8, h: 0.48, fill: { color: "FDF1E0" }, rectRadius: 0.08 });
  s.addText([
    { text: "国内优势：", options: { bold: true, color: theme.accent } },
    { text: "场景适配 + 成本 + 快速响应；海外订单约 30%，集中于半导体。", options: { color: theme.primary } }
  ], { x: 0.8, y: 4.56, w: 8.5, h: 0.48, fontSize: 17, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "来源：CMR 蓝皮书（2025 版）；各厂商官网产品页");
  badge(pres, s, theme, 10);
  s.addNotes("45 秒：国内是'三类玩家汇聚'的格局。点名两家代表：新松（复合本体先行者）、斯坦德（平台化，半导体批量交付）。收尾强调国产三重优势，呼应思政目标里的产业自信。");
}

function slide11(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "04 案例剖析", "成功案例：UR 协作臂 CNC 上下料");

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 1.06, w: 8.8, h: 0.5, fill: { color: theme.light }, rectRadius: 0.08 });
  s.addText("UR10e：负载 12.5 kg · ±0.05 mm · 17 项 TÜV 认证安全 · 累计交付 10 万台", {
    x: 0.8, y: 1.06, w: 8.45, h: 0.5, fontSize: 16, fontFace: FONT_ZH, color: theme.primary, valign: "middle"
  });

  const cards = [
    ["RCM Industries（美国·压铸）", "吞吐 +15%，单单元减 6 名操作工\n机器人不到 1 年收回成本"],
    ["WST Fab（合同机加工）", "重部署“以小时计”；成本约为\n固定专机 1/3，12 种零件快速切换"],
    ["Endutec GmbH（欧洲机床厂）", "接管夜班无人化生产\n白天解放熟练工去做编程"],
    ["Temar（波兰·灯具）", "4 台部署于焊装/冲压/激光工位\n投资回收期 ≤2 年"]
  ];
  cards.forEach((c, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 4.55, y = 1.74 + row * 1.28;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.25, h: 1.14, fill: { color: "FFFFFF" }, rectRadius: 0.1 });
    s.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.09, h: 1.14, fill: { color: theme.accent } });
    s.addText(c[0], { x: x + 0.22, y: y + 0.08, w: 3.9, h: 0.36, fontSize: 16, fontFace: FONT_ZH, color: theme.secondary, bold: true });
    s.addText(c[1], { x: x + 0.22, y: y + 0.46, w: 3.9, h: 0.62, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", valign: "top", lineSpacingMultiple: 1.12 });
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.4, w: 8.8, h: 0.6, fill: { color: theme.primary }, rectRadius: 0.08 });
  s.addText([
    { text: "成功要素：", options: { bold: true, color: theme.accent } },
    { text: "拖拽示教 · 内置安全 · UR+ 生态 500+ ｜ 边界：免围栏须逐应用风险评估", options: { color: "FFFFFF" } }
  ], { x: 0.8, y: 4.4, w: 8.5, h: 0.6, fontSize: 16, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "来源：UR 官方案例库（RCM/WST/Endutec/Temar）；UR10e 规格书");
  badge(pres, s, theme, 11);
  s.addNotes("1 分 10 秒：先讲清定位——UR 是'固定工位的一只臂'，选它是因为把'臂做上下料'跑通了商业闭环，是我们讨论'移动化'时的对照基准。四个具名客户数据都是厂商一手案例。Endutec 案例特意保留围栏边界，说明不夸大。");
}

function slide12(pres, theme) {
  const s = pres.addSlide();
  s.background = { color: theme.bg };
  header(pres, s, theme, "04 案例剖析", "受限案例：Fetch——从 3 亿美元到 2000 万");

  // 时间线
  const tl = [
    ["2014–2017", "创立并发布带臂\n移动操作机器人"],
    ["2021.08", "Zebra 收购\n总对价 3.01 亿美元"],
    ["2025.12", "决定退出机器人业务\n费用约 5500 万美元"],
    ["2026.03", "出售给 Skild AI\n对价约 2000 万美元"]
  ];
  s.addShape(pres.shapes.LINE, { x: 0.9, y: 1.72, w: 8.2, h: 0, line: { color: theme.light, width: 2 } });
  tl.forEach((t, i) => {
    const x = 0.7 + i * 2.24;
    s.addShape(pres.shapes.OVAL, { x: x + 0.9, y: 1.63, w: 0.18, h: 0.18, fill: { color: i === 3 ? theme.accent : theme.secondary } });
    s.addText(t[0], { x, y: 1.16, w: 2.0, h: 0.36, fontSize: 16, fontFace: FONT_EN, color: theme.secondary, bold: true, align: "center" });
    s.addText(t[1], { x, y: 1.9, w: 2.0, h: 0.62, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", align: "center", valign: "top", lineSpacingMultiple: 1.1 });
  });

  // 原因分层
  s.addText("原因分层（Interact Analysis 分析口径）", { x: 0.6, y: 2.66, w: 5, h: 0.36, fontSize: 17, fontFace: FONT_ZH, color: theme.primary, bold: true });
  const reasons = [
    ["估值顶部收购", "≈30 倍年收入\n收购时或仍亏损"],
    ["细分错配", "总盘 40 亿美元\n该细分仅数亿"],
    ["地域格局", "中国占全球一半\n以上 AMR 安装"],
    ["规模化之难", "早期只卖几台\n缺分销难上量"]
  ];
  reasons.forEach((r, i) => {
    const x = 0.6 + i * 2.28;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.06, w: 2.12, h: 1.08, fill: { color: "FFFFFF" }, rectRadius: 0.08 });
    s.addText(r[0], { x: x + 0.1, y: 3.12, w: 1.92, h: 0.32, fontSize: 16, fontFace: FONT_ZH, color: theme.accent, bold: true, align: "center" });
    s.addText(r[1], { x: x + 0.1, y: 3.46, w: 1.92, h: 0.62, fontSize: 16, fontFace: FONT_ZH, color: "3A4658", align: "center", valign: "top", lineSpacingMultiple: 1.08 });
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.32, w: 8.8, h: 0.66, fill: { color: theme.primary }, rectRadius: 0.08 });
  s.addText([
    { text: "批判性边界：", options: { bold: true, color: theme.accent } },
    { text: "经营路线退出 ≠ 技术失败；教训转为方案输入：分层定位 + 工位模板 + 事务恢复。", options: { color: "FFFFFF" } }
  ], { x: 0.8, y: 4.32, w: 8.5, h: 0.66, fontSize: 16, fontFace: FONT_ZH, valign: "middle" });

  source(s, theme, "来源：Zebra 10-K/8-K（SEC）；Interact Analysis 分析");
  badge(pres, s, theme, 12);
  s.addNotes("1 分 10 秒：时间线先走一遍（3.01亿→2000万，数字冲击）。原因分四层讲，但必须给出批判性边界——公开文件没有带臂产品独立损益，不能说'抓取失败'；它至今仍是 OpenAI 强化学习研究的标准平台。落点：教训如何变成我们方案的设计输入。");
}

module.exports = [slide10, slide11, slide12];
