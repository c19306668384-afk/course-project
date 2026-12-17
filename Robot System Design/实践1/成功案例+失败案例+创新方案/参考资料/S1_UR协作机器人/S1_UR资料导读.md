# S1 Universal Robots 协作机器人资料导读

本目录只收集 v7 报告中 S1 Universal Robots，重点为 UR10e/e-Series 的技术和应用证据。PDF 与网页快照都保留原始来源链接。网页中嵌入的视频仍须通过原始页面播放；本地 HTML 是文字、页面结构和链接的归档，不是视频文件。

| 序号 | 本地资料 | 原始来源 | 可用于 v7 的内容 |
|---|---|---|---|
| 1 | [UR10e 2025 官方规格书](01_UR10e_2025官方规格书.pdf) | [UR 官方 PDF](https://www.universal-robots.com/manuals/EN/TechSheets/UR10e_techsheet_pdf_online/UR10e_techsheet_en.pdf) | 负载、工作半径、重复定位精度、力/扭矩传感器、I/O、通信、安全功能；“累计交付超过 10 万台”是 UR 厂商口径。 |
| 2 | [UR10e 用户手册 SW5.25](02_UR10e_用户手册_SW5_25.pdf) | [UR 官方 PDF](https://www.universal-robots.com/manuals/EN/PDF/SW5_25/user-manual-UR10e-PDF_online/711-039-00_UR10e_User_Manual_en_Global.pdf) | 安装、控制、安全配置、力控、风险评估；引用时写明软件版本。 |
| 3 | [UR 功能安全说明 2025](03_UR功能安全_2025.pdf) | [UR 官方 PDF](https://s3-eu-west-1.amazonaws.com/ur-support-site/71045/UR%20Functional%20Safety%202025%201101.pdf) | 安全功能定义、触发条件和限制；安全功能数量随文件版本与统计口径变化。 |
| 4 | [机床上下料白皮书 2023](04_UR机床上下料白皮书_2023.pdf) | [UR 官方 PDF](https://www.universal-robots.com/media/1827133/universal-robots-cobots-in-machine-tending-2023.pdf) | 应用流程、工装与集成场景；为厂商材料。 |
| 5 | [机床上下料事实表 2023](05_UR机床上下料事实表_2023.pdf) | [UR 官方 PDF](https://www.universal-robots.com/media/1826972/universal-robots-machine-tending-fact-sheet-2023.pdf) | 场景概览与应用主张；数字需看具体案例口径。 |
| 6 | [UR10e 2024 规格书](06_UR10e技术规格_2024.pdf) | [UR 官方 PDF](https://www.universal-robots.com/media/1807466/ur10e_e-series_datasheets_web.pdf) | 与 2025 版对照产品资料变更；它与第 1 条是不同版本，不作两个独立销量证据。 |
| 7 | [机床上下料白皮书 2021](07_UR机床上下料白皮书_2021.pdf) | [UR 官方 PDF](https://www.universal-robots.com/media/1818816/ur_machine-tending-white-paper-final_052021.pdf) | 更早期的应用路线与方案背景。 |
| 8 | [RCM Industries 案例及视频页面](08_RCM工厂案例与视频.html) | [UR 客户案例](https://www.universal-robots.com/case-stories/rcm-industries/) | UR10e 双主轴 CNC 上下料、力控对准与客户报告收益；视频在原页面播放。 |
| 9 | [WST Fab 案例](09_WSTFab工厂案例.html) | [UR 客户案例](https://www.universal-robots.com/case-stories/wst-fab/) | UR10e 改编程与换夹具后转产其他零件，说明柔性部署。 |
| 10 | [Endutec 案例及视频页面](10_Endutec工厂案例与视频.html) | [UR 客户案例](https://www.universal-robots.com/case-stories/endutec-gmbh/) | UR10e CNC 夜间上下料；页面明确指出锋利重型工件场景仍采用安全防护。 |
| 11 | [Temar 案例及视频页面](11_Temar工厂案例与视频.html) | [UR 客户案例](https://www.universal-robots.com/case-stories/temar-sp-z-oo/) | 4 台 UR10e 用于冲压上下料、搬运、焊接等；客户回报期为企业估计。 |
| 12 | [Teradyne 2024 年 Form 10-K](12_Teradyne_2024_10K.html) | [Teradyne 投资者关系原文](https://investors.teradyne.com/sec-filings/all-sec-filings/content/0000950170-25-023784/ter-20241231.htm) | Robotics 分部营收及 UR/MiR 业务界定；分部营收不能当 UR 单独营收。 |
| 13 | [UR 全系列对比规格书](13_UR全系列对比规格书.pdf) | [UR 官方 PDF](https://www.universal-robots.com/manuals/EN/TechSheets/comparison_ur-series_pdf_online/comparison_UR%20Series_en.pdf) | UR8/UR15/UR18/UR20/UR30 全系负载、工作半径、重复精度、安全与通信参数对比，用于跨型号描述。 |
| 14 | [UR30 技术规格书](14_UR30_技术规格书.pdf) | [UR 官方 PDF](https://www.universal-robots.com/manuals/EN/TechSheets/UR30_techsheet_pdf_online/UR30_techsheet_en.pdf) | 30kg 新旗舰参数与安全功能；与 UR10e 对照说明产品线扩展。 |
| 15 | [UR10e CNC 机床上下料案例视频](15_UR10e_CNC机床上下料案例视频.mp4) | [YouTube 视频](https://www.youtube.com/watch?v=8aoSyJUweLI) | UR10e 在 CNC 机床上下料的实拍演示，与 04/05/07 白皮书配套的直观画面（本地 MP4）。 |

**对 v7 的重要限制**：UR 是固定工位协作臂，这组资料证明的是 S1 固定协作臂的技术与商业应用。UR 本体具有安全功能，不等于每个应用都可免围栏；应以用户手册中的应用风险评估为准。
