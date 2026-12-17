# -*- coding: utf-8 -*-
"""直接解包 PPTX 检查：页数 / 每页来源标注 / 章节关键词（不截图，不依赖 python-pptx）。"""
import zipfile, re
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
deck = ROOT / '创新项目立项书_自我缓解设备.pptx'

ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

with zipfile.ZipFile(deck) as z:
    names = z.namelist()
    # 按 presentation.xml 的 sldIdLst 顺序取页
    pres = ET.fromstring(z.read('ppt/presentation.xml'))
    rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
    relmap = {rel.get('Id'): rel.get('Target') for rel in rels}
    order = []
    for sldId in pres.findall('.//p:sldIdLst/p:sldId', ns):
        rid = sldId.get('{%s}id' % ns['r'])
        target = relmap.get(rid, '')
        name = 'ppt/' + target.replace('../', '').lstrip('/')
        if name not in names:
            # fallback: 取 basename
            name = 'ppt/slides/' + Path(target).name
        order.append(name)
    print('页数:', len(order))

    def texts_of(slide_xml):
        root = ET.fromstring(slide_xml)
        return [''.join(t.text or '' for t in p.findall('.//a:t', ns)).strip()
                for p in root.findall('.//a:p', ns)]

    no_source = []
    for i, name in enumerate(order, 1):
        txts = [t for t in texts_of(z.read(name)) if t]
        joined = ' '.join(txts)
        has_src = ('来源' in joined) or ('Source' in joined)
        if not has_src:
            no_source.append(i)
        head = txts[0][:44] if txts else '(无文本)'
        print(f'P{i:02d} 来源={"有" if has_src else "无"} | {head}')

    print('\n=== 无来源标注页 ===', no_source if no_source else 'none')

    all_text = ' '.join(' '.join(t for t in texts_of(z.read(n)) if t) for n in order)
    print('\n=== 章节关键词 ===')
    for k in ['第一部分', '第二部分', '第三部分', '第四部分', '第五部分']:
        print(k, '出现' if k in all_text else '未出现')
