// helpers.js — 公共元素：页眉、页码、来源标注
const FONT_ZH = "Microsoft YaHei";
const FONT_EN = "Arial";

function header(pres, slide, theme, secTag, title) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 0.5, y: 0.34, w: 1.78, h: 0.36,
    fill: { color: theme.accent }, rectRadius: 0.18
  });
  slide.addText(secTag, {
    x: 0.5, y: 0.34, w: 1.78, h: 0.36,
    fontSize: 16, fontFace: FONT_ZH, color: "FFFFFF", bold: true,
    align: "center", valign: "middle"
  });
  slide.addText(title, {
    x: 2.45, y: 0.24, w: 7.05, h: 0.56,
    fontSize: 24, fontFace: FONT_ZH, color: theme.primary, bold: true,
    valign: "middle"
  });
  slide.addShape(pres.shapes.LINE, {
    x: 0.5, y: 0.88, w: 9.0, h: 0,
    line: { color: theme.light, width: 1.5 }
  });
}

function badge(pres, slide, theme, n) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 9.12, y: 5.14, w: 0.68, h: 0.36,
    fill: { color: theme.primary }, rectRadius: 0.1
  });
  slide.addText(String(n).padStart(2, "0"), {
    x: 9.12, y: 5.14, w: 0.68, h: 0.36,
    fontSize: 16, fontFace: FONT_EN, color: "FFFFFF", bold: true,
    align: "center", valign: "middle"
  });
}

function source(slide, theme, text) {
  slide.addText(text, {
    x: 0.5, y: 5.14, w: 8.45, h: 0.36,
    fontSize: 16, fontFace: FONT_ZH, color: "8A93A3", valign: "middle"
  });
}

module.exports = { FONT_ZH, FONT_EN, header, badge, source };
