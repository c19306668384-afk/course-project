# -*- coding: utf-8 -*-
"""立项书 v2 第21页 4-1 产品需求分级表：按新 SAB 定义重排"""
from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from copy import deepcopy

SRC = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'

p = Presentation(SRC)
s = p.slides[20]
tbl_shape = None
for sh in s.shapes:
    try:
        if sh.has_table:
            tbl_shape = sh
            break
    except Exception:
        pass
assert tbl_shape is not None, 'table not found'
table = tbl_shape.table
tbl = table._tbl

# 1) 解除所有合并（清除 tc 上的 span 属性）
from pptx.oxml.ns import qn
for tc in tbl.iter(qn('a:tc')):
    for attr in ('gridSpan', 'rowSpan', 'hMerge', 'vMerge'):
        if attr in tc.attrib:
            del tc.attrib[attr]

# 2) 复制最后一行两次（6 行 -> 8 行）
last_tr = tbl.tr_lst[-1]
for _ in range(2):
    tbl.append(deepcopy(last_tr))

print('rows now:', len(table.rows))

# 3) 行高（表头 472440 不动；正文行统一压到 ~570k）
table.rows[0].height = Emu(440000)
for i in range(1, 8):
    table.rows[i].height = Emu(575000)

# 4) 重写全部正文内容
BODY = {
    # (row, col): text
    (1, 0): 'S 级\n必须做且做成\n才有竞争力',
    (1, 1): 'M1 单人全场景可及',
    (1, 2): '取消"第二个人在场"这个前提',
    (1, 3): '① 作用/控制分离：贴身端无电池可穿戴，桌面控制器单手可调 ② 身体基准传递式佩戴（前侧基准→左右传递→后侧电极）',
    (1, 4): 'S005"独居的话，我就不使用这些仪器" 13/15"一个人弄不了就放弃"',
    (2, 1): 'M2 体感验收＋无级微调',
    (2, 2): '第一次就有"松"的体感，验收尺明着给',
    (2, 3): '① 无级微调替代离散档位 ② 开机 60 秒引导一体化流程（贴位引导＋首用体感校准）',
    (2, 4): '"效果说不清"36/124 第一大不满 S004"第一次就有感觉"',
    (3, 1): 'M3 行业标配基线',
    (3, 2): '标配一项不缺，缺一项对比表出局',
    (3, 3): '免手扶颈挂 ≤150g｜热敷｜定时｜禁忌提示｜基本安全（不烫伤不漏电）｜电极片可换、价格透明',
    (3, 4): '8 款竞品基线 B1–B8：热敷 6/8 标配，档位与价格脱钩',
    (4, 0): 'A 级\n显著提升体验',
    (4, 1): 'E1 安全三件套',
    (4, 2): '把"安全"从藏起来变成看得见',
    (4, 3): '① 接触质量自检：接触不良自动降档＋提示音 ② 跨心脏路径硬件级限制 ③ 强度线性缓升＋独立橙色停止键',
    (4, 4): '烫伤评论 109 赞／"难怪我早搏"——接触自检全行业 0 款确证',
    (5, 1): 'E2 首次体验不挫败',
    (5, 2): '第一次用就贴对、有感觉',
    (5, 3): '① 60 秒首用引导流程 ② 贴片位置图印上机身＋详情页',
    (5, 4): '首次体感不对 = 直接进入闲置流程，且用户归因为"没用"',
    (6, 1): 'E3 买得放心',
    (6, 2): '明码标价＋主动划边界',
    (6, 3): '双档明码 199–299／399–549；骨性/神经问题详情页引导就医',
    (6, 4): '义诊骗局毒化品类信任——反套路建立可信度',
    (7, 0): 'B 级\n加分项',
    (7, 1): 'B1 耗材与内容／B2 颜值／B3 语音·曲线',
    (7, 2): '锦上添花，不进卖点区',
    (7, 3): '电极片降本＋机身印保养指南；低饱和 CMF＋哑光＋全身唯一橙色停止键；语音播报·输出曲线公开',
    (7, 4): '评论民间保养偏方流行 57/124 偏好便携穿戴款',
}

def set_cell(cell, text, bold=False, size=13, color='333333'):
    tf = cell.text_frame
    # 清空多余段落，只留第一段
    for para in list(tf.paragraphs)[1:]:
        para._p.getparent().remove(para._p)
    para = tf.paragraphs[0]
    for r in list(para.runs):
        r._r.getparent().remove(r._r)
    lines = text.split('\n')
    for li, line in enumerate(lines):
        if li > 0:
            para = tf.add_paragraph()
        run = para.add_run()
        run.text = line
        f = run.font
        f.name = '微软雅黑'
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string(color)

for (ri, ci), txt in BODY.items():
    cell = table.cell(ri, ci)
    if ci == 0:
        set_cell(cell, txt, bold=True, size=14)
    elif ci == 1:
        set_cell(cell, txt, bold=True, size=13)
    else:
        set_cell(cell, txt, bold=False, size=13)

# 5) 重新合并级别列：S 级 r1-r3，A 级 r4-r6
table.cell(1, 0).merge(table.cell(3, 0))
table.cell(4, 0).merge(table.cell(6, 0))

# 6) 更新底部数据来源与口径说明
for sh in s.shapes:
    if sh.shape_id == 9 and sh.has_text_frame:
        para = sh.text_frame.paragraphs[0]
        run = para.runs[0]
        run.text = ('数据来源：用户访谈（S001–S005 逐字原话）＋问卷 n=124＋《竞品分析报告_8款完整版》（2026-11）'
                    '｜分级口径：S=必须做且做成才有竞争力、A=显著提升体验、B=加分项'
                    '｜负需求砍掉：AI 自动调强度／App 生态／多预设／档位竞赛｜概念落点见 5-1')
        print('footnote updated')

p.save(SRC)
print('saved OK')
