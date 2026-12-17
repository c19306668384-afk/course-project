import re, json
from pathlib import Path

ROOT = Path(r'D:/course/Business and Marketing\项目立项书\_run_lixiang')
TPL = ROOT/'template'/'slides'
OUT = ROOT/'slides'
OUT.mkdir(exist_ok=True)

def esc(s):
    return json.dumps(s, ensure_ascii=False)

def txbody(lines, sz=1100, bold_first=False):
    """生成带多段落的 txBody 字符串（微软雅黑，兼容模板）"""
    paras=[]
    for idx,line in enumerate(lines):
        rpr = f'"sz":{sz},"lang":"zh-CN","altLang":"en-US","ea":{{"typeface":"微软雅黑"}}'
        if bold_first and idx==0:
            rpr += ',"b":true'
        paras.append('{"pPr":{},"egTextRun":[{"r":{"t":%s,"rPr":{%s}}}]}' % (esc(line), rpr))
    return 'txBody={{"bodyPr":{"wrap":"square"},"p":[' + ','.join(paras) + ']}}'

def load(tpl_no):
    return (TPL/f'{tpl_no:02d}.slide').read_text(encoding='utf-8')

def add_text_to_shape(s, shape_id, lines, sz=1100, bold_first=False):
    """给一个空 Shape（无 txBody）注入文字。匹配 <Shape id="X" ... />"""
    pat = re.compile(r'(<Shape id="'+re.escape(shape_id)+r'"[^>]*?)(/>)')
    def rep(m):
        tag=m.group(1)
        # 若已有 txBody 则跳过
        if 'txBody' in tag:
            return m.group(0)
        return tag + ' ' + txbody(lines, sz, bold_first) + ' />'
    s2,n = pat.subn(rep, s, count=1)
    if n!=1: raise ValueError(f'add_text_to_shape {shape_id}: matched {n}')
    return s2

def remove_element(s, tag, elem_id):
    pat = re.compile(r'\s*<'+tag+r'\b[^>]*id="'+re.escape(elem_id)+r'"[^>]*/>', re.S)
    s2,n=pat.subn('', s, count=1)
    if n!=1: raise ValueError(f'remove {tag} {elem_id}: matched {n}')
    return s2

def remove_all_pictures(s):
    return re.sub(r'\s*<Picture\b[^>]*/>', '', s, flags=re.S)

def set_style_field(s, elem_id, field, value):
    """修改元素 style 中某个字段（left/top/width/height）"""
    pat = re.compile(r'(<(?:Shape|Picture) id="'+re.escape(elem_id)+r'"[^>]*?style=\{\{)(.*?)(\}\})', re.S)
    def rep(m):
        body=m.group(2)
        body2=re.sub(rf'({field}:\s*)-?\d+', rf'\g<1>{value}', body, count=1)
        return m.group(1)+body2+m.group(3)
    s2,n=pat.subn(rep,s,count=1)
    if n!=1: raise ValueError(f'set_style {elem_id}: matched {n}')
    return s2

def append_source_box(s, left=114, top=681, text='数据来源：'):
    """在 </Slide> 前插入一个左下角来源文本框"""
    box = ('    <Shape id="SOURCEBOX" preset="rect" prstGeom={{"prst":5}} '+txbody([text],1400)+' style={{ position: \'absolute\', left: '+str(left)+', top: '+str(top)+', width: 900, height: 32, display: \'flex\' }} />\n')
    return s.replace('</Slide>', box+'</Slide>')

def save(s, out_no):
    (OUT/f'{out_no:02d}.slide').write_text(s, encoding='utf-8')


def fix_source(s, elem_id, text, left=114, top=681, width=1060, sz=1050):
    """统一来源框：深色文字、加宽、左下角、缩小字号、直接写文字"""
    # 改位置和宽度
    s=set_style_field(s,elem_id,'left',left)
    s=set_style_field(s,elem_id,'top',top)
    s=set_style_field(s,elem_id,'width',width)
    # 整体替换 txBody：深色 #404040，指定字号
    pat=re.compile(r'(<Shape id="'+re.escape(elem_id)+r'"[^>]*?)(txBody=\{.*?\})( style=\{\{)',re.S)
    def rep(m):
        return m.group(1)+txbody([text],sz)+' '+m.group(3)
    s2,n=pat.subn(rep,s,count=1)
    if n!=1: raise ValueError(f'fix_source {elem_id}: {n}')
    return s2


def add_textbox(s, elem_id, left, top, width, height, lines, sz=1050, align=None):
    """在 </Slide> 前新增一个文本框"""
    algn = ''
    if align:
        algn = ',"algn":'+str(align)  # 2=center 1=left
    box = ('    <Shape id="'+elem_id+'" preset="rect" prstGeom={{"prst":5}} '+txbody(lines,sz)+' style={{ position: \'absolute\', left: '+str(left)+', top: '+str(top)+', width: '+str(width)+', height: '+str(height)+', display: \'flex\' }} />\n')
    return s.replace('</Slide>', box+'</Slide>')

def replace_shape_text(s, elem_id, lines, sz=None):
    """替换一个已有 Shape 的 txBody 文字。sz=None 保留原字号"""
    pat=re.compile(r'(<Shape id="'+re.escape(elem_id)+r'"[^>]*?)(txBody=\{.*?\})( style=\{\{)',re.S)
    def rep(m):
        if sz:
            return m.group(1)+txbody(lines,sz)+' '+m.group(3)
        # 保留原字号
        return m.group(1)+txbody_keep(sz=1050)+' '+m.group(3)
    s2,n=pat.subn(rep,s,count=1)
    if n!=1: raise ValueError(f'replace_shape_text {elem_id}: {n}')
    return s2

def txbody_keep(sz=1050):
    return txbody([""],sz)


def replace_picture_src(s, elem_id, new_src):
    pat=re.compile(r'(<Picture id="'+re.escape(elem_id)+r'"[^>]*?src=")([^"]*)(")')
    def rep(m):
        return m.group(1)+new_src+m.group(3)
    s2,n=pat.subn(rep,s,count=1)
    if n!=1: raise ValueError(f'replace_picture_src {elem_id}: {n}')
    return s2


def strip_to_clean(s, keep_ids):
    """删除所有 Shape/Picture/Table/Box 中不在 keep_ids 的元素（保留 Slide 根与注释）。
       keep_ids: 需要保留的元素 id 集合（如背景、导航条父Box、标题、来源框）"""
    # 处理自闭合元素 Shape/Picture/Table
    def filt_selfclose(m):
        tag=m.group(1); attrs=m.group(2)
        idm=re.search(r'id="([^"]+)"',attrs)
        if idm and idm.group(1) not in keep_ids:
            return ''
        return m.group(0)
    s=re.sub(r'(<)(Shape|Picture|Table)\b([^>]*?)(/>)',
             lambda m: ('' if (re.search(r'id="([^"]+)"',m.group(3)) and re.search(r'id="([^"]+)"',m.group(3)).group(1) not in keep_ids) else m.group(0)),
             s)
    # 处理 Box（有开闭标签）：删除不在 keep_ids 的 Box 整块
    def filt_box(m):
        whole=m.group(0); idm=re.search(r'id="([^"]+)"',m.group(1))
        if idm and idm.group(1) not in keep_ids:
            return ''
        return whole
    s=re.sub(r'(<Box\b[^>]*>)(.*?)(</Box>)', filt_box, s, flags=re.S)
    return s


def remove_box(s, box_id):
    """删除一个带开闭标签的 <Box id="X"> ... </Box>（支持嵌套与自闭合 <Box ... />）"""
    m=re.search(r'<Box id="'+re.escape(box_id)+r'"[^>]*>',s)
    if not m: raise ValueError(f'remove_box {box_id}: open not found')
    start=m.start(); pos=m.end(); depth=1
    while depth>0:
        no=s.find('<Box',pos); nc=s.find('</Box>',pos)
        if nc<0: raise ValueError(f'remove_box {box_id}: no close')
        if no!=-1 and no<nc:
            # 判断是否自闭合：从 no 到最近的 '>' 之间是否有 '/>'
            gt=s.find('>', no)
            tag=s[no:gt+1]
            if tag.rstrip().endswith('/>'):
                pos=gt+1   # 自闭合，不增加深度
            else:
                depth+=1; pos=no+4
        else:
            depth-=1; pos=nc+6
            if depth==0:
                return s[:start]+s[pos:]
    raise ValueError(f'remove_box {box_id}: unbalanced')

REMOVE_MAP = {
  8:  ['000111','000112','000113','000114','000115','000116','000117','000118','000119','00011a'],
  9:  ['00011e'],
  10: ['000124','000125','000126','00012f','000130','000131'],
  11: ['000135'],
  13: ['00013c'],
  14: ['000142'],
  15: ['000147'],
  17: ['000150'],
  18: ['000157','000159','00015a','00015b','00015c','00015d','00015e','000160','000161',
       '000163','000164','000165','000166','000167','000169','00016c','00016f','000170','000173'],
  19: ['000176','000179','00017a','00017b','00017c','00017d','00017e'],
  21: ['000185'],
  22: ['000189'],
  23: ['000198','000197','000191','000192','00018e'],
}

def clean_page(s, pg):
    """删除模板页内容区残留元素（示例表格/卡片/图/Box），保留导航/标题/来源"""
    for eid in REMOVE_MAP.get(pg,[]):
        # 先试 Box（配对）
        if re.search(r'<Box id="'+re.escape(eid)+r'"[^>]*>',s):
            try: s=remove_box(s,eid); continue
            except: pass
        for tag in ['Table','Picture','Shape']:
            try: s=remove_element(s,tag,eid); break
            except ValueError: continue
        else:
            print(f'  WARN clean_page P{pg} {eid} not found')
    return s


def fit_picture_bottom(s, elem_id, bottom=664):
    """等比缩放图片并居中，使其底边不超过 bottom，给左下角来源留位"""
    m=re.search(r'<Picture id="'+re.escape(elem_id)+r'"(.*?)/>',s,re.S)
    if not m: raise ValueError(f'fit_picture_bottom {elem_id}: not found')
    attrs=m.group(1)
    st=re.search(r"style=\{\{(.*?)\}\}",attrs,re.S)
    g=lambda k:int(re.search(rf"{k}:\s*(-?\d+)",st.group(1)).group(1))
    left,top,w,h=g('left'),g('top'),g('width'),g('height')
    avail=bottom-top
    if h<=avail: return s
    nh=avail; nw=int(w*nh/h)
    nleft=left+(w-nw)//2
    s=set_style_field(s,elem_id,'left',nleft)
    s=set_style_field(s,elem_id,'width',nw)
    s=set_style_field(s,elem_id,'height',nh)
    return s
