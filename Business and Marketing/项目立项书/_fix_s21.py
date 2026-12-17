# -*- coding: utf-8 -*-
"""修复第21页 A 级合并区残留旧文字"""
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

SRC = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
p = Presentation(SRC)
s = p.slides[20]
table = None
for sh in s.shapes:
    try:
        if sh.has_table:
            table = sh.table
            break
    except Exception:
        pass

tbl = table._tbl
# 解除 A 级 r4-r6 c0 合并
for tc in tbl.iter(qn('a:tc')):
    for attr in ('gridSpan', 'rowSpan', 'hMerge', 'vMerge'):
        if attr in tc.attrib:
            del tc.attrib[attr]

def set_cell(cell, text, bold, size):
    tf = cell.text_frame
    for para in list(tf.paragraphs)[1:]:
        para._p.getparent().remove(para._p)
    para = tf.paragraphs[0]
    for r in list(para.runs):
        r._r.getparent().remove(r._r)
    run = para.add_run()
    run.text = text
    f = run.font
    f.name = '微软雅黑'
    f.size = Pt(size)
    f.bold = bold
    f.color.rgb = RGBColor.from_string('333333')

set_cell(table.cell(5, 0), '', False, 13)
set_cell(table.cell(6, 0), '', False, 13)

table.cell(1, 0).merge(table.cell(3, 0))
table.cell(4, 0).merge(table.cell(6, 0))

p.save(SRC)
print('fixed')
