# -*- coding: utf-8 -*-
"""第19页：无差异行补充+体验差异结论；第23页：差异化内容填充"""
from pptx import Presentation
from pptx.util import Pt
from pptx.dml.color import RGBColor

PATH = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
p = Presentation(PATH)

# ============ 第19页（index 18） ============
s19 = p.slides[18]
tb = None
for sh in s19.shapes:
    try:
        if sh.has_table:
            tb = sh.table
            break
    except Exception:
        pass

# 无差异行（第4行）每格补第三行：评论证据，14pt 灰色，弱化于档位数字
add_row4 = {
    1: '评论 0 提及档位',
    2: '评论 0 提及模式',
    3: '评论 0 提及',
    4: '10+模式 0 感知',
    5: '20 档只推高售价',
}
GRAY = RGBColor(0x66, 0x66, 0x66)
for ci, txt in add_row4.items():
    cell = tb.cell(4, ci)
    paras = cell.text_frame.paragraphs
    # 找最后一个空段落，没有就新建
    target = None
    for pa in paras:
        if not pa.runs or all(not r.text for r in pa.runs):
            target = pa
            break
    if target is None:
        target = cell.text_frame.add_paragraph()
    r = target.runs[0] if target.runs else target.add_run()
    r.text = txt
    r.font.size = Pt(14)
    r.font.bold = False
    r.font.color.rgb = GRAY

# 体验差异结论框
for sh in s19.shapes:
    if sh.name == 'X3_concl':
        tf = sh.text_frame
        # 清空后重建
        for pa in list(tf.paragraphs):
            for r in list(pa.runs):
                r._r.getparent().remove(r._r)
        p0 = tf.paragraphs[0]
        r = p0.add_run()
        r.text = ('体验差异结论：安全底线全行业缺一半——禁忌提示仅 SKG 一家有、电流缓升 0 款；'
                  '单人可及无人做全（2 款需人帮贴、免手扶仅覆盖颈部）；档位/模式堆成数字竞赛，评论 0 提及。')
        r.font.size = Pt(14)
        p1 = tf.add_paragraph()
        r1 = p1.add_run()
        r1.text = ('我们只打四个差异点：禁忌提示前置＋电流强度缓升（S·安全）；单人可及＋免手不占手（S·可及）'
                   '——接触自检不做，App 与多档位模式不跟。')
        r1.font.size = Pt(14)
        r1.font.bold = True
        r1.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

# ============ 第23页（index 22） ============
s23 = p.slides[22]
# 取 benefit 的标题/正文颜色做参照
hdr_color = None
desc_color = None
for sh in s23.shapes:
    if sh.name == 'X4_benefit':
        hdr_run = sh.text_frame.paragraphs[0].runs[0]
        try:
            if hdr_run.font.color and hdr_run.font.color.type is not None:
                hdr_color = hdr_run.font.color.rgb
        except Exception:
            pass
        desc_run = sh.text_frame.paragraphs[1].runs[0]
        try:
            if desc_run.font.color and desc_run.font.color.type is not None:
                desc_color = desc_run.font.color.rgb
        except Exception:
            pass

diff_content = [
    ('三点差异化：', True, 15),
    ('① 安全可感（S·M1）', True, 16),
    ('禁忌前置＋电流缓升——全行业 0 款做全（禁忌仅 SKG 一家有）', False, 14),
    ('② 单人可及（S·E1）', True, 16),
    ('作用/控制分离＋基准传递佩戴——脉冲组 0 款做到', False, 14),
    ('③ 不占手（A·E2）', True, 16),
    ('免手扶随身穿戴＋桌面单手可调——竞品"免手扶"仅覆盖颈部', False, 14),
]
for sh in s23.shapes:
    if sh.name == 'X4_diff':
        tf = sh.text_frame
        # 清空既有段落（保留第一个）
        for pa in list(tf.paragraphs)[1:]:
            pa._p.getparent().remove(pa._p)
        first = tf.paragraphs[0]
        for r in list(first.runs):
            r._r.getparent().remove(r._r)
        paras = [first] + [tf.add_paragraph() for _ in range(len(diff_content) - 1)]
        for pa, (txt, bold, size) in zip(paras, diff_content):
            r = pa.add_run()
            r.text = txt
            r.font.size = Pt(size)
            r.font.bold = bold
            if bold:
                r.font.color.rgb = hdr_color if hdr_color else RGBColor(0x1F, 0x4E, 0x79)
            else:
                r.font.color.rgb = desc_color if desc_color else RGBColor(0x33, 0x33, 0x33)

p.save(PATH)
print('saved OK')
