# -*- coding: utf-8 -*-
"""聚合问卷数据 + 导出填空题原文和竞品评论原文"""
import os, sys, re, json
from collections import Counter
import openpyxl

sys.stdout.reconfigure(encoding='utf-8')
SRC = r"D:\course\Business and Marketing"
OUT = r"E:\Temp\yf_extract"
Q1_PATH = os.path.join(SRC, r"用户研究\访谈前调研\电子理疗仪使用体验小调研.xlsx")
Q2_PATH = os.path.join(SRC, r"用户研究\访谈后调研\电子理疗仪用户调研_有效问卷.xlsx")
CMT_DIR = os.path.join(SRC, r"竞品分析\用户评价数据")

# ---------- 1. 访谈前问卷聚合 ----------
wb = openpyxl.load_workbook(Q1_PATH, read_only=True, data_only=True)
ws = wb.worksheets[0]
rows = [r for r in ws.iter_rows(values_only=True)]
header = rows[0]
data = rows[1:]
data = [r for r in data if any(v is not None for v in r)]
print(f"访谈前问卷总行数: {len(data)}")

# 列索引（0-based，对应 header）：6=Q1类型,12=Q13不用原因... 按header顺序
def col(name_sub):
    for i, h in enumerate(header):
        if h and name_sub in str(h):
            return i
    return None

idx = {
    "Q1用过类型": col("1. 你使用过"),
    "Q2最近使用": col("2. 你最近一次"),
    "Q3购买打算": col("3. 你未来"),
    "Q4不适": col("4. 过去一个月"),
    "Q5最困扰": col("5. 其中最困扰"),
    "Q6怎么办": col("6. 不适出现时"),
    "Q7渠道": col("7. 你主要通过"),
    "Q8品牌": col("8. 说到"),
    "Q9谁的主意": col("9. 当初购买"),
    "Q10比较几个": col("10. 购买前"),
    "Q11看重": col("11. 购买时最看重"),
    "Q12频率": col("12. 现在这台"),
    "Q13不用原因": col("13. 为什么不用"),
    "Q14最不满": col("14. 使用中最不满意"),
    "Q15AI态度": col("15. 如果理疗仪能"),
    "Q17形态": col("17. 你更接受"),
    "Q18价位": col("18. 你心理上"),
    "Q19更愿买": col("19. 如果以下情况"),
    "Q20年龄": col("20. 你的年龄段"),
    "Q21身份": col("21. 你的身份"),
    "Q23感受": col("23. 用一句话"),
}

def split_opts(v):
    if v is None: return []
    return [x.strip() for x in str(v).split("┋") if x.strip() and x.strip() != "(跳过)"]

stats = {}
for k, i in idx.items():
    if i is None: continue
    c = Counter()
    for r in data:
        v = r[i]
        if v is None or str(v).strip() in ("(跳过)", "", "None"):
            continue
        if k in ("Q1用过类型","Q4不适","Q6怎么办","Q7渠道","Q11看重","Q13不用原因","Q19更愿买"):
            for o in split_opts(v): c[o] += 1
        elif k in ("Q8品牌","Q23感受"):
            continue
        else:
            c[str(v).strip()] += 1
    stats[k] = c.most_common()

with open(os.path.join(OUT, "agg_访谈前.txt"), "w", encoding="utf-8") as f:
    for k, lst in stats.items():
        f.write(f"== {k} ==\n")
        for v, n in lst:
            f.write(f"  {n}\t{v}\n")
        f.write("\n")
    # 品牌题
    brands = Counter()
    for r in data:
        v = r[idx["Q8品牌"]]
        if v and str(v).strip() not in ("无", "(空)", "None", ""):
            brands[str(v).strip()] += 1
    f.write("== Q8第一反应品牌（非'无'）==\n")
    for v, n in brands.most_common(30):
        f.write(f"  {n}\t{v}\n")
    f.write("\n== Q23 整体感受 填空原文（全部）==\n")
    n = 0
    for r in data:
        v = r[idx["Q23感受"]]
        if v and str(v).strip() not in ("无", "(空)", "None", "吐槽"):
            n += 1
            f.write(f"[{n}] {str(v).strip()}\n")

# ---------- 2. 访谈后问卷聚合 ----------
wb2 = openpyxl.load_workbook(Q2_PATH, read_only=True, data_only=True)
ws2 = wb2.worksheets[0]
rows2 = [r for r in ws2.iter_rows(values_only=True)]
header2 = rows2[0]
data2 = [r for r in rows2[1:] if any(v is not None for v in r)]
print(f"访谈后问卷总行数: {len(data2)}")

with open(os.path.join(OUT, "agg_访谈后.txt"), "w", encoding="utf-8") as f:
    f.write("== 表头 ==\n")
    for i, h in enumerate(header2):
        f.write(f"  col{i}: {h}\n")
    f.write(f"\n== 总行数: {len(data2)} ==\n")
    # 找开放题列（含"想告诉我们"/"还有什么"）
    open_cols = [i for i, h in enumerate(header2) if h and ("想告诉" in str(h) or "原因" in str(h) or "为什么" in str(h))]
    # 全列频次统计（除开放题）
    for i, h in enumerate(header2):
        if not h: continue
        if i in open_cols: continue
        c = Counter()
        for r in data2:
            v = r[i]
            if v is None or str(v).strip() in ("(跳过)", ""): continue
            for o in split_opts(v): c[o] += 1
        if c:
            f.write(f"\n== col{i}: {str(h)[:60]} ==\n")
            for v, n in c.most_common(15):
                f.write(f"  {n}\t{str(v)[:100]}\n")
    # 开放题原文
    for i in open_cols:
        f.write(f"\n== 开放题 col{i}: {str(header2[i])[:80]} ==\n")
        n = 0
        for r in data2:
            v = r[i]
            if v and str(v).strip() not in ("(空)", "无", "None", ""):
                n += 1
                f.write(f"[{n}] {str(v).strip()}\n")

# ---------- 3. 竞品评论导出（只保留 内容+点赞+时间 相关列）----------
comment_files = [f for f in os.listdir(CMT_DIR) if f.endswith(".xlsx")]
with open(os.path.join(OUT, "agg_竞品评论.txt"), "w", encoding="utf-8") as f:
    for fn in sorted(comment_files):
        wb3 = openpyxl.load_workbook(os.path.join(CMT_DIR, fn), read_only=True, data_only=True)
        for ws3 in wb3.worksheets:
            rows3 = [r for r in ws3.iter_rows(values_only=True)]
            if not rows3: continue
            h3 = rows3[0]
            f.write(f"\n######## 文件: {fn} | Sheet: {ws3.title} | 行数: {len(rows3)-1} ########\n")
            f.write("表头: " + " | ".join(str(x) for x in h3 if x) + "\n")
            # 找内容列
            content_idx = []
            for i, h in enumerate(h3):
                if h and any(k in str(h) for k in ("内容", "评论", "正文", "点赞", "昵称", "标题", "发布时间")):
                    content_idx.append(i)
            for r in rows3[1:]:
                if not any(r): continue
                vals = []
                for i in content_idx:
                    if i < len(r) and r[i] is not None:
                        vals.append(str(r[i]).replace("\n", " ").strip())
                line = " | ".join(v for v in vals if v)
                if line:
                    f.write(line + "\n")

print("DONE")
