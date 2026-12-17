# -*- coding: utf-8 -*-
"""把第7页右上『人群标签实证』卡从文字列表改为迷你条形图"""
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE

SRC = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
ORANGE = RGBColor(0xFF, 0x69, 0x00)
DARK = RGBColor(0x40, 0x40, 0x40)
GRAY = RGBColor(0x7F, 0x7F, 0x7F)
NOTE = RGBColor(0x59, 0x59, 0x59)

# 数据：标签, 百分比, 注释, 条形颜色
rows = [
    ('年龄', 76, '26–35 岁（29/38）', 'FF8C3A'),
    ('部位', 87, '颈部酸痛（33/38）', 'FF6900'),
    ('预算', 84, '100–600 元',       'FF8C3A'),
    ('形态', 68, '首选便携穿戴款',   'FFB06B'),
    ('决策', 55, '最看重效果口碑',   'FFC998'),
]

p = Presentation(SRC)
s = p.slides[6]

# --- 1. 删除旧的五行文字框（▪ 开头）和旧结论框 ---
to_del = []
for sh in s.shapes:
    if sh.has_text_frame:
        t = sh.text_frame.text
        if t.startswith('▪ 年龄') or '交叉验证：38 人久坐族细分即主画像本体' in t:
            to_del.append(sh)
for sh in to_del:
    sh._element.getparent().remove(sh._element)
print('removed old textboxes:', len(to_del))

# --- 2. 画条形图行 ---
BAR_X, BAR_MAX = 6930000, 1640000  # 条形起点 / 100% 宽度
Y0, PITCH, BAR_H = 1960000, 335000, 165000
for i, (label, pct, note, color) in enumerate(rows):
    y = Y0 + i * PITCH
    # 标签
    tb = s.shapes.add_textbox(Emu(6446520), Emu(y - 25000), Emu(440000), Emu(240000))
    tf = tb.text_frame; tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    r = tf.paragraphs[0].add_run(); r.text = label
    r.font.name = '微软雅黑'; r.font.size = Pt(10.5); r.font.bold = True
    r.font.color.rgb = ORANGE
    # 条形
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(BAR_X), Emu(y),
                             Emu(int(BAR_MAX * pct / 100)), Emu(BAR_H))
    bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor.from_string(color)
    bar.line.fill.background()
    bar.shadow.inherit = False
    # 百分比
    tv = s.shapes.add_textbox(Emu(BAR_X + BAR_MAX + 90000), Emu(y - 30000),
                              Emu(560000), Emu(240000))
    tvf = tv.text_frame; tvf.word_wrap = False
    tvf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    rv = tvf.paragraphs[0].add_run(); rv.text = f'{pct}%'
    rv.font.name = '微软雅黑'; rv.font.size = Pt(11); rv.font.bold = True
    rv.font.color.rgb = DARK
    # 注释
    tn = s.shapes.add_textbox(Emu(9250000), Emu(y - 20000), Emu(2350000), Emu(220000))
    tnf = tn.text_frame; tnf.word_wrap = False
    tnf.margin_left = tnf.margin_right = tnf.margin_top = tnf.margin_bottom = 0
    rn = tnf.paragraphs[0].add_run(); rn.text = note
    rn.font.name = '微软雅黑'; rn.font.size = Pt(10)
    rn.font.color.rgb = NOTE

# --- 3. 结论行 ---
tc = s.shapes.add_textbox(Emu(6446520), Emu(3620000), Emu(5140000), Emu(260000))
tcf = tc.text_frame; tcf.word_wrap = True
tcf.margin_left = tcf.margin_right = tcf.margin_top = tcf.margin_bottom = 0
rc = tcf.paragraphs[0].add_run()
rc.text = '→ 交叉验证：38 人久坐族细分即主画像本体，颈挂形态精准命中'
rc.font.name = '微软雅黑'; rc.font.size = Pt(10.5); rc.font.bold = True
rc.font.color.rgb = GRAY

p.save(SRC)
print('OK - chartified')
