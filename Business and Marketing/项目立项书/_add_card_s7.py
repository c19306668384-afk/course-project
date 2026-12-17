# -*- coding: utf-8 -*-
"""在第7页右上空白区插入『久坐职场人群标签』问卷实证数据卡"""
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import copy

SRC = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
ORANGE = RGBColor(0xFF, 0x69, 0x00)
DARK = RGBColor(0x40, 0x40, 0x40)
GRAY = RGBColor(0x7F, 0x7F, 0x7F)

p = Presentation(SRC)
s = p.slides[6]

# --- 找参考卡片（id54 圆角矩形、id55 标题框）取圆角/阴影样式 ---
ref_card = None
for sh in s.shapes:
    if sh.shape_id == 54:
        ref_card = sh
        break

# --- 1. 新卡片背景：复制参考卡片的 XML 保持一致的圆角/阴影 ---
new_card = copy.deepcopy(ref_card._element)
s.shapes._spTree.append(new_card)
# 通过 python-pptx 重新定位（最后一个 shape）
card = s.shapes[-1]
card.left, card.top = Emu(6263640), Emu(1523365)
card.width, card.height = Emu(5422392), Emu(2474595)

# --- 2. 标题 ---
tb = s.shapes.add_textbox(Emu(6446520), Emu(1567340), Emu(5140000), Emu(300000))
tf = tb.text_frame
tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
para = tf.paragraphs[0]
r1 = para.add_run(); r1.text = '人群标签实证：久坐上班族（n=38，占30.6%，第一大职业）'
r1.font.name = '微软雅黑'; r1.font.size = Pt(13); r1.font.bold = True
r1.font.color.rgb = ORANGE

# --- 3. 五行数据（标签橙色加粗 + 内容深灰）---
lines = [
    ('年龄', '76% 为 26–35 岁（29/38），与主画像年龄完全吻合'),
    ('部位', '87% 出现颈部僵硬酸痛（33/38）｜47% 列为最困扰第 1 位'),
    ('预算', '84% 落在 100–600 元（100–300 元 55%｜300–600 元 29%）'),
    ('形态', '68% 首选便携穿戴款｜63% 已在用按摩仪、55% 靠自己揉'),
    ('决策', '最看重效果口碑 55%｜渠道：电商推荐 79%＋小红书/抖音 74%'),
]
tb2 = s.shapes.add_textbox(Emu(6446520), Emu(1930000), Emu(5140000), Emu(1950000))
tf2 = tb2.text_frame
tf2.word_wrap = True
tf2.margin_left = tf2.margin_right = tf2.margin_top = tf2.margin_bottom = 0
for i, (label, content) in enumerate(lines):
    para = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
    para.space_after = Pt(7)
    rA = para.add_run(); rA.text = f'▪ {label}｜'
    rA.font.name = '微软雅黑'; rA.font.size = Pt(12); rA.font.bold = True
    rA.font.color.rgb = ORANGE
    rB = para.add_run(); rB.text = content
    rB.font.name = '微软雅黑'; rB.font.size = Pt(12)
    rB.font.color.rgb = DARK

# --- 4. 卡片底注释（灰色小字）---
tb3 = s.shapes.add_textbox(Emu(6446520), Emu(3830000), Emu(5140000), Emu(230000))
tf3 = tb3.text_frame
tf3.word_wrap = True
tf3.margin_left = tf3.margin_right = tf3.margin_top = tf3.margin_bottom = 0
para = tf3.paragraphs[0]
r = para.add_run()
r.text = '→ 交叉验证：38 人久坐族细分即主画像本体，颈挂形态精准命中'
r.font.name = '微软雅黑'; r.font.size = Pt(11); r.font.bold = True
r.font.color.rgb = GRAY

p.save(SRC)
print('OK - card added')
