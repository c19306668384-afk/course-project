# -*- coding: utf-8 -*-
"""提取所有调研原始材料为纯文本，供分析用"""
import os, sys
from docx import Document
import openpyxl

sys.stdout.reconfigure(encoding='utf-8')

BASE = r"D:\course\Business and Marketing"
OUT = os.path.join(os.environ['TEMP'], 'yf_extract')
os.makedirs(OUT, exist_ok=True)

docx_files = [
    os.path.join(BASE, r"用户研究\用户访谈\访谈文字整理\S001.docx"),
    os.path.join(BASE, r"用户研究\用户访谈\访谈文字整理\S002.docx"),
    os.path.join(BASE, r"用户研究\用户访谈\访谈文字整理\S003.docx"),
    os.path.join(BASE, r"用户研究\用户访谈\访谈文字整理\S004.docx"),
    os.path.join(BASE, r"用户研究\用户访谈\访谈文字整理\S005.docx"),
    os.path.join(BASE, r"用户研究\访谈前调研\电子理疗仪使用第一次体调研.docx"),
    os.path.join(BASE, r"用户研究\访谈后调研\运动劳损人群_定量问卷.docx"),
]

xlsx_files = [
    os.path.join(BASE, r"用户研究\访谈前调研\电子理疗仪使用体验小调研.xlsx"),
    os.path.join(BASE, r"用户研究\访谈后调研\电子理疗仪用户调研_有效问卷.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\评论数据.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\小红书鱼跃使用体验评论1-肩膀疼.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\【社媒助手】评论数据-20261112-2048.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\【社媒助手】评论数据-20261112-2054.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\【社媒助手】评论数据-20261112-2058.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\【社媒助手】评论数据-20261112-2102.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\【社媒助手】评论数据-20261112-2103.xlsx"),
    os.path.join(BASE, r"竞品分析\用户评价数据\【社媒助手】评论数据-20261113-2228.xlsx"),
]

def extract_docx(path):
    doc = Document(path)
    lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if t:
            lines.append(t)
    for tbl in doc.tables:
        for row in tbl.rows:
            cells = [c.text.strip().replace('\n', ' ') for c in row.cells]
            lines.append(' | '.join(cells))
    return '\n'.join(lines)

def extract_xlsx(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = []
    for ws in wb.worksheets:
        out.append(f"=== Sheet: {ws.title} ===")
        for row in ws.iter_rows(values_only=True):
            cells = ['' if v is None else str(v).replace('\n', ' ') for v in row]
            if any(c for c in cells):
                out.append(' | '.join(cells).rstrip(' |'))
    return '\n'.join(out)

for p in docx_files:
    try:
        txt = extract_docx(p)
        name = os.path.splitext(os.path.basename(p))[0]
        # 用目录前缀区分
        prefix = os.path.basename(os.path.dirname(os.path.dirname(p))) + '_' + os.path.basename(os.path.dirname(p))
        outp = os.path.join(OUT, f"{prefix}_{name}.txt")
        with open(outp, 'w', encoding='utf-8') as f:
            f.write(txt)
        print(f"OK docx: {outp} ({len(txt)} chars)")
    except Exception as e:
        print(f"FAIL docx: {p} -> {e}")

for p in xlsx_files:
    try:
        txt = extract_xlsx(p)
        name = os.path.splitext(os.path.basename(p))[0]
        prefix = os.path.basename(os.path.dirname(p))
        outp = os.path.join(OUT, f"{prefix}_{name}.txt")
        with open(outp, 'w', encoding='utf-8') as f:
            f.write(txt)
        print(f"OK xlsx: {outp} ({len(txt)} chars)")
    except Exception as e:
        print(f"FAIL xlsx: {p} -> {e}")

print("\nDONE. Output dir:", OUT)
