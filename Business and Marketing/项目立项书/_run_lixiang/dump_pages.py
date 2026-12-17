# -*- coding: utf-8 -*-
"""dump 指定页全部文本，检查内容质量与占位符残留。"""
import zipfile, sys
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).parent
deck = ROOT / '创新项目立项书_自我缓解设备.pptx'
ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

want = set(int(x) for x in sys.argv[1:]) if len(sys.argv) > 1 else set()

with zipfile.ZipFile(deck) as z:
    pres = ET.fromstring(z.read('ppt/presentation.xml'))
    rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
    relmap = {rel.get('Id'): rel.get('Target') for rel in rels}
    order = []
    for sldId in pres.findall('.//p:sldIdLst/p:sldId', ns):
        rid = sldId.get('{%s}id' % ns['r'])
        target = relmap.get(rid, '')
        name = 'ppt/' + target.replace('../', '').lstrip('/')
        if name not in z.namelist():
            name = 'ppt/slides/' + Path(target).name
        order.append(name)

    for i, name in enumerate(order, 1):
        if want and i not in want:
            continue
        root = ET.fromstring(z.read(name))
        paras = [''.join(t.text or '' for t in p.findall('.//a:t', ns)).strip()
                 for p in root.findall('.//a:p', ns)]
        paras = [p for p in paras if p]
        print(f'========== P{i:02d} ==========')
        for p in paras:
            print('  ', p)
