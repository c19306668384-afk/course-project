# -*- coding: utf-8 -*-
"""导出 docx 全文（带标题级别），供制作 PPT 使用"""
from docx import Document

doc = Document(r'D:/course/Robot System Design/中期报告/智能复合机器人技术深度调研报告_工业方向.docx')

lines = []
for p in doc.paragraphs:
    t = p.text.strip()
    if not t:
        continue
    style = p.style.name or ''
    if 'Heading' in style or '标题' in style:
        try:
            lvl = int(style.split()[-1].replace('标题', '') or 1)
        except Exception:
            lvl = 1
        lines.append('#' * lvl + ' ' + t)
    else:
        lines.append(t)

# 表格
for i, tbl in enumerate(doc.tables):
    lines.append(f'\n[表格{i+1}]')
    for row in tbl.rows:
        cells = [c.text.strip().replace('\n', ' ') for c in row.cells]
        lines.append(' | '.join(cells))

out = r'D:/course/Robot System Design/中期报告/_report_fulltext.txt'
with open(out, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print('段落+表格已导出:', out, '共', len(lines), '行')
