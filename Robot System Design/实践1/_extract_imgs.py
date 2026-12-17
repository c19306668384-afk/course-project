# -*- coding: utf-8 -*-
"""从 docx 提取全部内嵌图片，供 PPT 复用"""
import os, zipfile, shutil

src = r'D:/course/Robot System Design/中期报告/智能复合机器人技术深度调研报告_工业方向.docx'
out = r'D:/course/Robot System Design/中期报告/_ppt_imgs'
os.makedirs(out, exist_ok=True)

with zipfile.ZipFile(src) as z:
    for n in z.namelist():
        if n.startswith('word/media/') and not n.endswith('/'):
            base = os.path.basename(n)
            if not base:
                continue
            with z.open(n) as f, open(os.path.join(out, base), 'wb') as g:
                shutil.copyfileobj(f, g)
            print(base, os.path.getsize(os.path.join(out, base)))
