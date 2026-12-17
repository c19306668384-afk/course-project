# -*- coding: utf-8 -*-
"""第7页右上：撤掉『久坐职场人群标签』条形卡，改为『年龄×颈部不适交叉表』"""
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
import copy

SRC = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
ORANGE = RGBColor(0xFF, 0x69, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x40, 0x40, 0x40)
GRAY = RGBColor(0x7F, 0x7F, 0x7F)
HL_FILL = RGBColor(0xFF, 0xF1, 0xE8)   # 26-35 行高亮浅橙
ZEBRA = RGBColor(0xF7, 0xF7, 0xF7)

p = Presentation(SRC)
s = p.slides[6]

# --- 1. 删除右上区域所有旧形状（我此前加的卡片/条形图/文字） ---
to_del = []
for sh in s.shapes:
    try:
        if sh.left is not None and sh.left > 6200000 and 1400000 < sh.top < 4100000:
            to_del.append(sh)
    except Exception:
        pass
for sh in to_del:
    sh._element.getparent().remove(sh._element)
print('removed old shapes:', len(to_del))

# --- 2. 复用白底圆角卡片背景 ---
ref_card = None
for sh in s.shapes:
    if sh.shape_id == 54:
        ref_card = sh
        break
new_card = copy.deepcopy(ref_card._element)
s.shapes._spTree.append(new_card)
card = s.shapes[-1]
card.left, card.top = Emu(6263640), Emu(1523365)
card.width, card.height = Emu(5422392), Emu(2474595)

# --- 3. 标题 ---
tb = s.shapes.add_textbox(Emu(6446520), Emu(1590000), Emu(5140000), Emu(300000))
tf = tb.text_frame; tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
r = tf.paragraphs[0].add_run()
r.text = '谁在用：年龄 × 颈部不适交叉——26–35 岁四项全领先'
r.font.name = '微软雅黑'; r.font.size = Pt(13); r.font.bold = True
r.font.color.rgb = ORANGE

# --- 4. 交叉表：6列 × 6行 ---
headers = ['年龄段', 'n', '颈部不适', '颈部=最困扰', '便携穿戴偏好', '最看重口碑']
data = [
    ('18–25', 28, '50%', '29%', '54%', '21%'),
    ('26–35', 36, '89%', '42%', '72%', '67%'),
    ('36–50', 35, '54%', '34%', '49%', '63%'),
    ('51–60', 18, '50%', '0%',  '0%',  '11%'),
    ('60 以上', 8, '50%', '0%',  '0%',  '50%'),
]
col_w = [Emu(900000), Emu(560000), Emu(990000), Emu(1120000), Emu(1050000), Emu(802392)]
gf = s.shapes.add_table(6, 6, Emu(6446520), Emu(1940000), Emu(5422392), Emu(1600000))
table = gf.table
table.first_row = False
table.horz_banding = False
for i, w in enumerate(col_w):
    table.columns[i].width = w
table.rows[0].height = Emu(300000)
for ri in range(1, 6):
    table.rows[ri].height = Emu(260000)

def set_cell(cell, text, *, fill, font_color, size, bold, align_center=True):
    cell.fill.solid(); cell.fill.fore_color.rgb = fill
    cell.margin_left = cell.margin_right = Emu(40000)
    cell.margin_top = cell.margin_bottom = Emu(15000)
    cell.vertical_anchor = 1  # MIDDLE
    tf = cell.text_frame; tf.word_wrap = True
    para = tf.paragraphs[0]
    if align_center:
        from pptx.enum.text import PP_ALIGN
        para.alignment = PP_ALIGN.CENTER
    run = para.add_run(); run.text = text
    run.font.name = '微软雅黑'; run.font.size = Pt(size)
    run.font.bold = bold; run.font.color.rgb = font_color

# 表头
for ci, h in enumerate(headers):
    set_cell(table.cell(0, ci), h, fill=ORANGE, font_color=WHITE, size=9.5, bold=True)
# 数据行
for ri, row in enumerate(data, start=1):
    is_hl = (row[0] == '26–35')
    fill = HL_FILL if is_hl else (ZEBRA if ri % 2 == 0 else WHITE)
    for ci, val in enumerate(row):
        set_cell(table.cell(ri, ci), str(val), fill=fill,
                 font_color=(ORANGE if is_hl else DARK),
                 size=10, bold=is_hl)

# --- 5. 结论行 ---
tc = s.shapes.add_textbox(Emu(6446520), Emu(3660000), Emu(5140000), Emu(260000))
tcf = tc.text_frame; tcf.word_wrap = True
tcf.margin_left = tcf.margin_right = tcf.margin_top = tcf.margin_bottom = 0
rc = tcf.paragraphs[0].add_run()
rc.text = '→ 26–35 岁颈部不适率 89% 为全场峰值，便携/口碑偏好同步最高 → 主画像成立'
rc.font.name = '微软雅黑'; rc.font.size = Pt(10); rc.font.bold = True
rc.font.color.rgb = GRAY

p.save(SRC)
print('OK - cross table added')
