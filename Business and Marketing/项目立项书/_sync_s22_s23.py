# -*- coding: utf-8 -*-
"""第22/23页同步第21页 SAB v3 映射：
S级 = M1 安全 + E1 单人场景可及；A级 = E2 不占手 + M2 体验验收 + M3 电流可预期；B级 = 加分项。
第22页：表格行重排（S 3行 / A 3行 / B 1行）+ 级别列口径更新；
第23页：收益区按 S 优先重排、差异化三点加 S/A 编号标签。"""
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn

PATH = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
p = Presentation(PATH)

# ---------- 第22页：定价策略表 ----------
s = p.slides[21]
tbl = None
for sh in s.shapes:
    try:
        if sh.has_table:
            tbl = sh.table
            break
    except Exception:
        pass
assert tbl is not None, 'slide22 table not found'

# 1) 解除级别列合并
for tr in tbl._tbl.tr_lst:
    tc0 = tr.findall(qn('a:tc'))[0]
    tc0.attrib.pop('rowSpan', None)
    tc0.attrib.pop('vMerge', None)

def set_cell(cell, lines):
    """lines: [(text, size, bold)]"""
    tf = cell.text_frame
    for para in list(tf.paragraphs)[1:]:
        para._p.getparent().remove(para._p)
    para = tf.paragraphs[0]
    for r in list(para.runs):
        r._r.getparent().remove(r._r)
    for i, (txt, size, bold) in enumerate(lines):
        if i > 0:
            para = tf.add_paragraph()
        run = para.add_run()
        run.text = txt
        f = run.font
        f.name = '微软雅黑'
        f.size = Pt(size)
        f.bold = bold
        f.color.rgb = RGBColor.from_string('333333')

# 2) 级别列口径对齐第21页
set_cell(tbl.cell(1, 0), [('S 级', 14, True), ('必须做且做成', 12, True), ('才有竞争力', 12, True)])
set_cell(tbl.cell(6, 0), [('A 级', 14, True), ('显著提升体验', 12, True)])
set_cell(tbl.cell(7, 0), [('B 级', 14, True), ('加分项', 12, True)])

# 3) 行内容按新映射重排（行1/2/8不动）
rows = {
    3: ('③ E1 单人场景可及',
        '作用/控制分离＋基准复位佩戴，贴身端无电池（桌面控制器单手可调）',
        'K5/飞利浦仅颈部；MOLIWEI 背部需人帮贴',
        '仅颈部',
        '需人帮贴'),
    4: ('④ E2 不占手',
        '免手扶颈挂 ≤150g，可坐可行、调节独立完成',
        '颈挂 144–190g；贴片 38g 但需人帮',
        '125g＋滚轮交互',
        '38g 最轻但贴不了背'),
    5: ('⑤ M2 体验验收｜首用 60 秒',
        '无级微调＋首次体感引导，60 秒出"松"的体感',
        '离散档位，轻档无感重档刺痛',
        '9 档＋10+模式，颗粒度粗',
        '20 档离散，首用靠用户自己摸'),
    6: ('⑥ M3 电流可预期',
        '强度线性缓升＋进度可视＋独立橙色停止键',
        '均无缓升设计，档位跳变直接吓人',
        '无缓升',
        '无缓升'),
    7: ('⑦ 耗材＋颜值',
        '电极做在机身零耗材；低饱和 CMF＋哑光',
        'MOLIWEI 贴片 ¥25–30/片（结构税）',
        '',
        ''),
}
for ri, vals in rows.items():
    for ci, txt in enumerate(vals, start=1):
        set_cell(tbl.cell(ri, ci), [(txt, 14, False)])

# 4) 重新合并：S=1-3行，A=4-6行
tbl.cell(1, 0).merge(tbl.cell(3, 0))
tbl.cell(4, 0).merge(tbl.cell(6, 0))

# ---------- 第23页：强价值点说明 ----------
s = p.slides[22]

def rewrite_box(sh, texts):
    paras = sh.text_frame.paragraphs
    for pi, txt in enumerate(texts):
        para = paras[pi]
        runs = para.runs
        if not runs:
            continue
        runs[0].text = txt
        for extra in runs[1:]:
            extra.text = ''

for sh in s.shapes:
    if not sh.has_text_frame:
        continue
    name = sh.name
    if name == 'X4_benefit':
        rewrite_box(sh, [
            '用得踏实',
            '安全看得见＋随时可停：贴好才输出、强度缓升、橙色停止键',
            '一个人装得好',
            '基准传递定位＋桌面控制器，不再需要第二个人在场',
            '强弱自己掌控',
            '无级微调＋缓升可视——"多加一个难受，减一个没效果"不复存在',
            '不用为这点酸胀反复跑医院',
            '省的是排队、限次、请假——省事≠省钱',
            '不夸大，也不将就',
            '不承诺治好、不替代医院——主动划边界反而更可信',
        ])
    elif name == 'X4_perceive':
        rewrite_box(sh, [
            '结构可视化：贴身端无电池（轻）＋控制端桌面可见，一眼看懂"作用/控制分离"',
            '直观体验：贴好才输出（接触自检）＋保护动作屏显提示音；开机 60 秒引导，首用 3 分钟出体感',
            '信任可视化：明码标价＋禁忌边界前置＋零耗材——敢说"不治什么"反而更可信',
        ])
    elif name == 'X4_diff':
        rewrite_box(sh, [
            '三点差异化：',
            '① 安全三件套（S·M1）：接触自检＋跨心脏限制＋强度缓升——全行业 0 款确证',
            '② 单人场景可及（S·E1）：作用/控制分离＋基准传递佩戴——脉冲组 0 款做到',
            '③ 体验验收（A·M2/M3）：无级微调＋首用 60 秒引导——8 款竞品全灭',
        ])

p.save(PATH)
print('OK')
