# -*- coding: utf-8 -*-
"""一键重建：生成各页 -> 应用图片 -> 后处理 -> 写入 PPTX"""
import subprocess, sys, os
from pathlib import Path

ROOT = Path(__file__).parent
os.chdir(ROOT)

def run(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, encoding='utf-8', errors='ignore')
    return r

# 1) 生成 DSL
for g in ['gen_part1.py', 'gen_part234.py', 'gen_part5.py']:
    r = run(f'python {g}')
    print(g, '->', (r.stdout or '').strip()[:60], (r.stderr or '').strip()[:200])

# 2) 图片 + 后处理
r = run('python apply_images.py')
print('apply_images ->', (r.stdout or '').strip()[:200], (r.stderr or '').strip()[:200])

# 3) 复制章节页 / 封面 / 附页
for i in ['01', '02', '03', '12', '16', '20', '24', '31', '32', '33', '34', '35', '36', '37', '38', '39', '40']:
    src = ROOT / 'template' / 'slides' / f'{i}.slide'
    dst = ROOT / 'slides' / f'{i}.slide'
    dst.write_text(src.read_text(encoding='utf-8'), encoding='utf-8')

# 4) 后处理字号/高度微调（P27 CMF 框加高）
p27 = ROOT / 'slides' / '27.slide'
sys.path.insert(0, str(ROOT))
from _lib import set_style_field
s = p27.read_text(encoding='utf-8')
s = set_style_field(s, '0001b7', 'height', 52)
p27.write_text(s, encoding='utf-8')

# 5) 重建 PPTX
out = '创新项目立项书_自我缓解设备.pptx'
if Path(out).exists():
    Path(out).unlink()
r = run(f'slidep template-reuse init "." --out "./{out}"')
print('init ->', '"ok":true' in (r.stdout or ''))

ORDER = [f'{n:02d}' for n in range(1, 41)]
fails = []
for i in ORDER:
    r = run(f'slidep upsert-dsl "./{out}" --dsl-file "./slides/{i}.slide" --project-dir "./template" --strict-resources')
    tail = (r.stdout or '').strip().splitlines()[-1] if (r.stdout or '').strip() else ''
    if '"failures":[]' not in tail:
        fails.append((i, tail[:120]))
print('failures:', fails if fails else 'none')
