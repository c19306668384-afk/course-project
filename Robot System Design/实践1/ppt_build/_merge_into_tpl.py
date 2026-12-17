# -*- coding: utf-8 -*-
"""
把 PptxGenJS 生成的 deck（slide2~slide17，共 16 页内容页）合并进学校 VI 模板。
最终顺序：模板封面(slide1) + deck 2..17(→slide4..19) + 模板致谢页(slide3)
模板自带的 slide2（目录占位 XXXX）从 sldIdLst 移除，交由 clean.py 清理。
"""
import os, re, shutil, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = r"D:\course\Robot System Design\中期报告\ppt_build"
TPL = os.path.join(BASE, "tpl_unpacked")
DECK = os.path.join(BASE, "deck_unpacked")

R_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
# 注意：Relationship 的 Type 用的是 officeDocument 命名空间，不是 package 命名空间！
OD_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
T_SLIDE = OD_NS + "/slide"
T_LAYOUT = OD_NS + "/slideLayout"
T_NOTES = OD_NS + "/notesSlide"
T_NOTES_MASTER = OD_NS + "/notesMaster"
T_IMAGE = OD_NS + "/image"

# ---------- 1. 复制 deck slides 2..17 -> tpl slides 4..19 ----------
imported = []  # (new_no, deck_no)
for deck_no in range(2, 18):
    new_no = deck_no + 2
    imported.append((new_no, deck_no))

    # slide xml 原样复制（尺寸已一致，无需缩放）
    shutil.copy(os.path.join(DECK, "ppt", "slides", f"slide{deck_no}.xml"),
                os.path.join(TPL, "ppt", "slides", f"slide{new_no}.xml"))

    # slide rels：重写 layout / notesSlide / image 目标
    rels = open(os.path.join(DECK, "ppt", "slides", "_rels", f"slide{deck_no}.xml.rels"), encoding="utf-8").read()
    out_rels = []
    for m in re.finditer(r'<Relationship [^>]*/>', rels):
        tag = m.group(0)
        rid = re.search(r'Id="([^"]+)"', tag).group(1)
        rtype = re.search(r'Type="([^"]+)"', tag).group(1)
        target = re.search(r'Target="([^"]+)"', tag).group(1)
        if rtype == T_LAYOUT:
            new_target = "../slideLayouts/slideLayout7.xml"  # 空白版式
        elif rtype == T_NOTES:
            new_target = f"../notesSlides/notesSlide{new_no}.xml"
        elif rtype == T_IMAGE:
            fname = os.path.basename(target)
            src = os.path.join(DECK, "ppt", "media", fname)
            dst = os.path.join(TPL, "ppt", "media", fname)
            if not os.path.exists(dst):
                shutil.copy(src, dst)
            new_target = f"../media/{fname}"
        else:
            new_target = target  # 其他类型原样
        out_rels.append(f'  <Relationship Id="{rid}" Type="{rtype}" Target="{new_target}"/>')
    open(os.path.join(TPL, "ppt", "slides", "_rels", f"slide{new_no}.xml.rels"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="utf-8"?>\n<Relationships xmlns="%s">\n%s\n</Relationships>\n' % (R_NS, "\n".join(out_rels)))

    # notesSlide xml + rels
    nsrc = os.path.join(DECK, "ppt", "notesSlides", f"notesSlide{deck_no}.xml")
    if os.path.exists(nsrc):
        shutil.copy(nsrc, os.path.join(TPL, "ppt", "notesSlides", f"notesSlide{new_no}.xml"))
        nrels = open(os.path.join(DECK, "ppt", "notesSlides", "_rels", f"notesSlide{deck_no}.xml.rels"), encoding="utf-8").read()
        nrels = nrels.replace(f"../slides/slide{deck_no}.xml", f"../slides/slide{new_no}.xml")
        open(os.path.join(TPL, "ppt", "notesSlides", "_rels", f"notesSlide{new_no}.xml.rels"), "w", encoding="utf-8").write(nrels)

# ---------- 2. 更新 [Content_Types].xml ----------
ct_path = os.path.join(TPL, "[Content_Types].xml")
ct = open(ct_path, encoding="utf-8").read()
adds = []
for new_no, _ in imported:
    adds.append(f'  <Override PartName="/ppt/slides/slide{new_no}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>')
    adds.append(f'  <Override PartName="/ppt/notesSlides/notesSlide{new_no}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>')
ct = ct.replace("</Types>", "\n".join(adds) + "\n</Types>")
open(ct_path, "w", encoding="utf-8").write(ct)

# ---------- 3. 更新 presentation.xml.rels ----------
pr_path = os.path.join(TPL, "ppt", "_rels", "presentation.xml.rels")
pr = open(pr_path, encoding="utf-8").read()
add_rels = []
for idx, (new_no, _) in enumerate(imported):
    add_rels.append(f'  <Relationship Id="rId1{idx:02d}" Type="{T_SLIDE}" Target="slides/slide{new_no}.xml"/>')
pr = pr.replace("</Relationships>", "\n".join(add_rels) + "\n</Relationships>")
open(pr_path, "w", encoding="utf-8").write(pr)

# ---------- 4. 更新 presentation.xml 的 sldIdLst ----------
pp_path = os.path.join(TPL, "ppt", "presentation.xml")
pp = open(pp_path, encoding="utf-8").read()
# 移除模板 slide2（rId5，目录占位页）
pp = re.sub(r'\s*<p:sldId id="1227" r:id="rId5"/>', "", pp)
# 在致谢页（rId6）之前插入 16 页新 slide
new_ids = "".join(f'\n    <p:sldId id="{2000+idx}" r:id="rId1{idx:02d}"/>' for idx in range(len(imported)))
pp = pp.replace('<p:sldId id="1186" r:id="rId6"/>', new_ids + '\n    <p:sldId id="1186" r:id="rId6"/>')
open(pp_path, "w", encoding="utf-8").write(pp)

# ---------- 5. 填充模板封面文字 ----------
s1_path = os.path.join(TPL, "ppt", "slides", "slide1.xml")
s1 = open(s1_path, encoding="utf-8").read()
# 主标题（48pt 的 XXX）
s1 = s1.replace('<a:t>XXX</a:t>', '<a:t>智能复合机器人技术深度调研</a:t>')
# 副标题（28pt 的 XXXX）
s1 = s1.replace('<a:t>XXXX</a:t>', '<a:t>工业方向</a:t>', 1)
# 剩下的 XXXX 是团队成员
s1 = s1.replace('<a:t>XXXX</a:t>', '<a:t>陈丽婷  黄麟杰  邱锋</a:t>')
# 日期
s1 = s1.replace('<a:t>.XX.XX</a:t>', '<a:t>.10.10</a:t>')
# 加宽团队成员文本框（2336800 -> 5500000）
s1 = s1.replace('cx="2336800" cy="398780"', 'cx="5500000" cy="398780"')
open(s1_path, "w", encoding="utf-8").write(s1)

# ---------- 6. 彻底移除模板 slide2（目录占位页）及其附属 ----------
for f in [
    r"ppt\slides\slide2.xml",
    r"ppt\slides\_rels\slide2.xml.rels",
    r"ppt\notesSlides\notesSlide2.xml",
    r"ppt\notesSlides\_rels\notesSlide2.xml.rels",
]:
    p = os.path.join(TPL, f)
    if os.path.exists(p):
        os.remove(p)
        print("removed:", f)

# presentation.xml.rels 去掉 rId5（指向 slide2）
pr = open(pr_path, encoding="utf-8").read()
pr = re.sub(r'\s*<Relationship Id="rId5" [^>]*/>', "", pr)
open(pr_path, "w", encoding="utf-8").write(pr)

# Content_Types 去掉 slide2 / notesSlide2 的 Override
ct = open(ct_path, encoding="utf-8").read()
ct = re.sub(r'\s*<Override PartName="/ppt/slides/slide2\.xml" [^>]*/>', "", ct)
ct = re.sub(r'\s*<Override PartName="/ppt/notesSlides/notesSlide2\.xml" [^>]*/>', "", ct)
open(ct_path, "w", encoding="utf-8").write(ct)

# ---------- 7. 删除不再被引用的媒体文件 ----------
referenced = set()
for root, _, files in os.walk(TPL):
    for fn in files:
        if fn.endswith(".rels"):
            txt = open(os.path.join(root, fn), encoding="utf-8").read()
            for m2 in re.finditer(r'Target="([^"]*media/[^"]+)"', txt):
                referenced.add(os.path.basename(m2.group(1)))
media_dir = os.path.join(TPL, "ppt", "media")
for fn in os.listdir(media_dir):
    if fn not in referenced:
        os.remove(os.path.join(media_dir, fn))
        print("removed orphan media:", fn)

print("merge done:", len(imported), "slides imported")
print("final order: tpl-cover + deck[2..17] + tpl-thanks")
