# -*- coding: utf-8 -*-
"""把生成的 5 张概念图写入第五部分，并等比缩放留出左下角来源位"""
import sys; sys.path.insert(0, '.')
from _lib import replace_picture_src, fit_picture_bottom, OUT

MAPPING = {
    25: ('0001ae', 'concept_p25.png'),
    26: ('0001b1', 'concept_p26.png'),
    28: ('0001bb', 'concept_p28.png'),
    29: ('0001be', 'concept_p29.png'),
    30: ('0001c1', 'concept_p30.png'),
}

for pg, (pid, img) in MAPPING.items():
    sp = OUT / f'{pg:02d}.slide'
    s = sp.read_text(encoding='utf-8')
    s = replace_picture_src(s, pid, 'assets\\' + img)
    s = fit_picture_bottom(s, pid, 664)
    sp.write_text(s, encoding='utf-8')
    print(f'P{pg}: {img} ok')
