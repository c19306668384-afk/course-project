# -*- coding: utf-8 -*-
"""第21页需求分级表 v3：
S级 = M1 安全 + E1 单人场景可及；A级 = E2 不占手 + M2 体验验收 + M3 电流可预期；B级保持不变。
8行 -> 7行（删原M3行业标配基线行），重写内容并重新合并级别列。"""
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

PATH = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
p = Presentation(PATH)
s = p.slides[20]
tbl = None
for sh in s.shapes:
    try:
        if sh.has_table:
            tbl = sh.table
            break
    except Exception:
        pass
assert tbl is not None, 'table not found'

# 1) 解除级别列所有合并（去掉 rowSpan / vMerge 属性）
for tr in tbl._tbl.tr_lst:
    tc0 = tr.findall(qn('a:tc'))[0]
    tc0.attrib.pop('rowSpan', None)
    tc0.attrib.pop('vMerge', None)

# 2) 删除原第3行（M3 行业标配基线）
trs = tbl._tbl.tr_lst
tbl._tbl.remove(trs[3])
# 现在行序：0 表头 | 1 原M1 | 2 原M2 | 3 原E1 | 4 原E2 | 5 原E3 | 6 B级

def set_cell(cell, lines, size=13, bold=False):
    tf = cell.text_frame
    for para in list(tf.paragraphs)[1:]:
        para._p.getparent().remove(para._p)
    para = tf.paragraphs[0]
    for r in list(para.runs):
        r._r.getparent().remove(r._r)
    for i, line in enumerate(lines):
        if i > 0:
            para = tf.add_paragraph()
        run = para.add_run()
        run.text = line
        f = run.font
        f.name = '微软雅黑'
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string('333333')

rows = {
    1: ('M1 安全', '把"安全"从藏起来变成看得见',
        '① 接触质量自检：贴片干燥/接触不良自动降档＋提示音 ② 跨心脏路径硬件级限制 ③ 过流过温双保护＋禁忌告知前置（机身贴纸＋首屏＋详情页）',
        '烫伤评论 109 赞／"难怪我早搏"——接触自检全行业 0 款确证'),
    2: ('E1 单人场景可及', '取消"第二个人在场"这个前提',
        '① 作用/控制分离：贴身端无电池可穿戴，桌面控制器单手可调 ② 身体基准传递式佩戴（前侧基准→左右传递→后侧电极）',
        'S005"独居的话，我就不使用这些仪器" 13/15"一个人弄不了就放弃"'),
    3: ('E2 不占手', '可坐可行，调节独立完成',
        '免手扶随身穿戴（颈挂 ≤150g）＋桌面控制器单手可调',
        '68% 偏好便携穿戴款（问卷 n=124）'),
    4: ('M2 体验验收', '第一次就有"松"的体感，验收尺明着给',
        '① 无级微调替代离散档位 ② 开机 60 秒引导（贴位引导＋首用体感校准）',
        '"效果说不清"36/124 第一大不满 S004"第一次就有感觉"'),
    5: ('M3 电流可预期', '电流恐慌→"我知道下一步会怎样"',
        '强度线性缓升＋进度可视＋独立橙色停止键',
        'S005"再大一级的时候，就会有点吓人"'),
}
for ri, (c1, c2, c3, c4) in rows.items():
    set_cell(tbl.cell(ri, 1), [c1], 13, True)
    set_cell(tbl.cell(ri, 2), [c2])
    set_cell(tbl.cell(ri, 3), [c3])
    set_cell(tbl.cell(ri, 4), [c4])

# 3) 重新合并级别列：S=1-2行，A=3-5行
tbl.cell(1, 0).merge(tbl.cell(2, 0))
tbl.cell(3, 0).merge(tbl.cell(5, 0))

# 4) 行高微调：8行压成7行后，正文行从575k提到670k EMU补齐版面
tbl.rows[0].height = Emu(575000)
for ri in range(1, len(tbl.rows)):
    tbl.rows[ri].height = Emu(670000)

p.save(PATH)
print('rows now:', len(tbl.rows))
