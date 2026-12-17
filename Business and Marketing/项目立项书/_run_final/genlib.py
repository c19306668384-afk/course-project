# -*- coding: utf-8 -*-
"""DSL 生成工具：保留模板外壳，在内容区用图表/表格/卡片重排。"""
import re, json
from pathlib import Path

ROOT = Path(r'D:/course/Business and Marketing/项目立项书/_run_final')
TPL  = ROOT/'template'/'slides'
OUT  = ROOT/'slides'
OUT.mkdir(exist_ok=True)

ORANGE='FF6900'; BLUE='4874CB'; ORG2='EE822F'; YEL='F2BA02'; GREEN='75BD42'; TEAL='30C0B4'
DARK='404040'; GRAY='808080'
DK_GREEN='2E7D32'; DK_YELLOW='9A6B00'; DK_ORANGE='B45309'; DK_TEAL='00695C'; DK_BLUE='1D4ED8'; LIGHT='F5F5F5'; PEACH='F8CDAC'; WHITE='FFFFFF'

def esc(s): return json.dumps(str(s), ensure_ascii=False)

def jstr(s): return esc(s)

# ---------- 段落 / txBody 构造 ----------
def para(text, sz=1100, color=DARK, bold=False, align=None, bullet=False):
    rpr = f'"solidFill":{{"egColorChoice":{{"srgbClr":{{"val":"{color}"}}}}}},"lang":"zh-CN","altLang":"en-US","sz":{sz}'
    if bold: rpr += ',"b":true'
    rpr += ',"ea":{"typeface":"微软雅黑"},"latin":{"typeface":"微软雅黑"}'
    ppr = ''
    if bullet:
        ppr = '"pPr":{"buFont":{"typeface":"Arial"},"buChar":{"charKeyword":"•"},"marL":285750,"indent":-285750}'
    elif align is not None:
        ppr = f'"pPr":{{"algn":{align}}}'
    return '{' + (ppr + ',' if ppr else '') + '"egTextRun":[{"r":{"t":' + esc(text) + ',"rPr":{' + rpr + '}}}]}'

def txbody(lines, sz=1100, color=DARK, bold=False, align=None, wrap=True):
    """lines: str 或 [(text,{opts})] 或 [str]"""
    if isinstance(lines, str): lines=[lines]
    ps=[]
    for ln in lines:
        if isinstance(ln, tuple):
            txt,opt=ln
            o={'sz':sz,'color':color,'bold':bold}
            o.update(opt)
            ps.append(para(txt,o['sz'],o['color'],o['bold'],o.get('align',align),o.get('bullet',False)))
        else:
            ps.append(para(ln,sz,color,bold,align))
    return 'txBody={{"bodyPr":{"wrap":"square"},"p":[' + ','.join(ps) + ']}}'

# ---------- 基础形状 ----------
def shape(eid, l, t, w, h, lines='', sz=1100, color=DARK, bold=False, align=None,
          bg=None, radius=False, valign=None):
    bgattr = f' background={{{{"color":"#{bg}"}}}}' if bg else ''
    prst = 'roundRect' if radius else 'rect'
    extra = ' prstGeom={{"prst":26}}' if radius else ' prstGeom={{"prst":5}}'
    tx = txbody(lines,sz,color,bold,align) if lines else ''
    sty = f"position:'absolute',left:{l},top:{t},width:{w},height:{h}"
    if bg: sty += f",background:'#{bg}'"
    if radius: sty += ',borderRadius:8'
    if align==2: sty += ",display:'flex',justifyContent:'center'"
    return f'    <Shape id="{eid}" preset="{prst}"{bgattr}{extra} {tx} style={{{{{sty}}}}} />\n'

def rect(eid,l,t,w,h,bg,border=None,radius=False):
    bgattr=f' background={{{{"color":"#{bg}"}}}}' if bg else ''
    extra=' prstGeom={{"prst":26}}' if radius else ' prstGeom={{"prst":5}}'
    sty=f"position:'absolute',left:{l},top:{t},width:{w},height:{h}"
    if bg: sty+=f",background:'#{bg}'"
    if radius: sty+=',borderRadius:8'
    return f'    <Shape id="{eid}" preset="{"roundRect" if radius else "rect"}"{bgattr}{extra} style={{{{{sty}}}}} />\n'

def line(eid,l,t,w,h=3,color=ORANGE):
    return f'    <Shape id="{eid}" preset="rect" background={{{{"color":"#{color}"}}}} prstGeom={{"prst":5}} style={{position:\'absolute\',left:{l},top:{t},width:{w},height:{h},background:\'#{color}\'}} />\n'

def chart(eid,l,t,w,h,ctype,data,title='',colors=None,showLegend=True,showLabels=False,
          barDir='column',grouping='clustered',bg='transparent',titleColor=DARK,axisColor='999999'):
    colors=colors or [BLUE,ORG2,YEL,GREEN,TEAL,ORANGE]
    arr=[]
    for row in data:
        arr.append('['+','.join((esc(c) if isinstance(c,str) else str(c)) for c in row)+']')
    cs=','.join("'#"+c+"'" for c in colors)
    sty="{position:'absolute',left:%d,top:%d,width:%d,height:%d}"%(l,t,w,h)
    return (f'    <Chart id="{eid}" style={{{sty}}} '
            f'chartType="{ctype}" data={{[\n      '+',\n      '.join(arr)+f'\n    ]}} title={jstr(title)} '
            f'showLegend={{{str(showLegend).lower()}}} showDataLabels={{{str(showLabels).lower()}}} '
            f'grouping="{grouping}" barDirection="{barDir}" colors={{[{cs}]}} background=\'{bg}\' '
            f'legendColor="#595959" axisColor="#{axisColor}" dataLabelColor="#{DARK}" titleColor="#{titleColor}" />\n')

def table(eid,l,t,w,h,cells,headbg=BLUE,fontsz=1100,headsz=1150,align=1,firstcolleft=False):
    hs=headsz/100.0; fs=fontsz/100.0
    rows=[]
    for ri,row in enumerate(cells):
        cs=[]
        for ci,c in enumerate(row):
            if ri==0:
                cs.append("{ text: "+esc(c)+f", textStyle: {{ fontSize: {hs}, bold: true, color: '#{WHITE}' }}, cellStyle: {{ background: {{ color: '#{headbg}' }} }} }}")
            else:
                bgc = 'F3F6FB' if ri%2==0 else WHITE
                if firstcolleft and ci==0: bgc='E8EEF8'
                algn = 1 if (firstcolleft and ci==0) else align
                cs.append("{ text: "+esc(c)+f", textStyle: {{ fontSize: {fs}, color: '#{DARK}' }}, paragraphStyle: {{ textAlign: {algn} }}, cellStyle: {{ background: {{ color: '#{bgc}' }} }} }}")
        rows.append('['+','.join(cs)+']')
    sty="{position:'absolute',left:%d,top:%d,width:%d,height:%d}"%(l,t,w,h)
    dts = "{{fontSize:%.1f,fontFamily:'微软雅黑',color:'#%s'}}"%(fs,DARK)
    dps = "{{textAlign:%d,lineHeight:1.15}}"%align
    return ('    <Table id="'+eid+'" style={'+sty+'} '
            +'defaultTextStyle='+dts+' '
            +'defaultParagraphStyle='+dps+' cells={[\n      '
            +',\n      '.join(rows)+'\n    ]} />\n')

def image(eid,l,t,w,h,src,fit='contain'):
    sty="{position:'absolute',left:%d,top:%d,width:%d,height:%d}"%(l,t,w,h)
    return (f'    <Picture id="{eid}" src="assets/{src}" style={{{sty}}} '
            'objectFit="'+fit+'" prstGeom={{"avLst":{},"prst":5}} />\n')

# ---------- 复合卡片 ----------
def card(eid, l, t, w, h, title, lines, accent=BLUE, tsz=1200, bsz=1000, bg='F7F9FC'):
    """标题色条 + 正文卡片（矮卡片自动切换紧凑排版）"""
    if h < 120:
        ty,th,by,bh = t+4,22,t+28,h-32
    else:
        ty,th,by,bh = t+10,30,t+44,h-52
    return (rect(eid+'bg',l,t,w,h,bg,radius=True)
            + rect(eid+'bar',l,t,6,h,accent)
            + shape(eid+'tt',l+18,ty,w-30,th,title,tsz,accent,True)
            + shape(eid+'bd',l+18,by,w-32,bh,lines,bsz,DARK,False))

def kpi(eid,l,t,w,h,value,label,accent=ORANGE,vsz=2600):
    return (rect(eid+'bg',l,t,w,h,'FFFFFF',radius=True)
            + rect(eid+'ln',l,t+8,4,h-16,accent)
            + shape(eid+'v',l+16,t+8,w-24,int(h*0.55),value,vsz,accent,True)
            + shape(eid+'lb',l+16,t+int(h*0.58),w-24,int(h*0.4),label,1000,GRAY,False))

# ---------- 页面 shell ----------
SHELL = {
  4:('0000f2','0000f3','0000f4'),5:('0000f6','0000f7','0000f8'),
  6:('0000fd','0000fe','0000ff'),7:('000104','000105','000106'),
  8:('00010e','00010f','000110'),9:('00011b','00011c','00011d'),
  10:('000120','000121','000122'),11:('000132','000133','000134'),
  13:('000138','00013a',''),14:('00013f','000141',''),
  15:('000144','000146',''),17:('00014d','00014e','00014f'),
  18:('000156','000157',''),19:('00017e','000177','000178'),
  21:('000182','000183','000184'),22:('000186','000187','000188'),
  23:('00018b','',''),25:('0001ac','','0001ad'),
  26:('0001b0','',''),27:('0001b2','0001b3',''),
  28:('0001b9','0001ba',''),29:('0001bc','0001bd',''),
  30:('0001bf','0001c0',''),32:('0001c5','0001c6',''),
  33:('0001c8','0001c9',''),34:('0001cc','0001cd',''),
  35:('0001ce','0001cf',''),36:('0001d0','0001d1','0001d2'),
  37:('0001d3','0001d6',''),38:('0001dd','0001e0',''),
  39:('0001e9','',''),
}

def load(pg):
    return (TPL/f'{pg:02d}.slide').read_text(encoding='utf-8')

def replace_text(s, eid, newtext, sz=None, color=None, bold=None, align=None):
    m=re.search(r'<Shape id="'+re.escape(eid)+r'"[^>]*?txBody=\{',s)
    if not m: raise ValueError(f'replace_text {eid}: shape/txBody not found')
    start=m.end()-1  # index of opening {
    depth=0; i=start
    while i<len(s):
        if s[i]=='{': depth+=1
        elif s[i]=='}':
            depth-=1
            if depth==0: break
        i+=1
    end=i+1  # exclusive
    o={}
    if sz: o['sz']=sz
    if color: o['color']=color
    if bold is not None: o['bold']=bold
    if align is not None: o['align']=align
    tb = txbody(newtext,**o) if o else txbody(newtext)
    # txbody returns 'txBody={{...}}'; replace only the {...} value part
    val = tb[len('txBody='):]
    return s[:start]+val+s[end:]

def set_style(s,eid,field,value):
    pat=re.compile(r'(<Shape id="'+re.escape(eid)+r'"[^>]*?style=\{\{)(.*?)(\}\})',re.S)
    def rep(m):
        body=re.sub(rf'({field}:\s*)-?\d+',rf'\g<1>{value}',m.group(2),count=1)
        return m.group(1)+body+m.group(3)
    s2,n=pat.subn(rep,s,count=1)
    if n!=1: raise ValueError(f'set_style {eid}: {n}')
    return s2

def remove_box(s, box_id):
    """删除一个带开闭标签的 <Box id="X"> ... </Box>（支持嵌套）。"""
    m=re.search(r'<Box id="'+re.escape(box_id)+r'"[^>]*>',s)
    if not m: raise ValueError(f'remove_box {box_id}: open not found')
    start=m.start(); pos=m.end(); depth=1
    while depth>0:
        no=s.find('<Box',pos); nc=s.find('</Box>',pos)
        if nc<0: raise ValueError(f'remove_box {box_id}: no close')
        if no!=-1 and no<nc:
            gt=s.find('>',no); tag=s[no:gt+1]
            if tag.rstrip().endswith('/>'): pos=gt+1
            else: depth+=1; pos=no+4
        else:
            depth-=1; pos=nc+6
            if depth==0: return s[:start]+s[pos:]
    raise ValueError(f'remove_box {box_id}: unbalanced')

def remove_el(s, eid):
    """删除任意元素（Shape/Picture/Table/Chart 自闭合，或 Box 配对）。"""
    if re.search(r'<Box id="'+re.escape(eid)+r'"[^>]*>',s):
        try: return remove_box(s,eid)
        except ValueError: pass
    pat=re.compile(r'\s*<(?:Shape|Picture|Table|Chart|Image)\b[^>]*id="'+re.escape(eid)+r'"[^>]*/>',re.S)
    s2,n=pat.subn('',s,count=1)
    if n!=1: raise ValueError(f'remove_el {eid}: matched {n}')
    return s2

REMOVE = {
 4:['0000f1'],5:['0000f9'],6:['000100'],7:['000107'],
 8:['000113','000114','000115','000116','000117','000118','000119','00011a'],
 9:['00011e'],10:['00012f','000130','000131'],
 11:['000135'],
 13:['00013c','00013d','00013e'],14:['000142'],15:['000147','000148','00014a'],
 17:['000150'],18:['000172','000173','000174','000175'],
 19:['000176','000179','00017a','00017b','00017c','00017d'],
 21:['000185'],22:['000189'],
 23:['00018c','00018e','000191','000192','000193','000194','000195','000196','000197','000198','00019b','00019c','00019d'],
 25:['0001ae'],26:['0001b1'],
 27:['0001b4','0001b5','0001b6','0001b7'],
 28:['0001bb'],29:['0001be'],30:['0001c1'],
 32:['0001c7'],33:['0001ca'],36:['0001d2'],
 37:['0001d4','0001d5','0001d7','0001d8'],
 38:['0001de','0001df','0001e1','0001e2'],
 39:['0001ec','0001ed','0001ee'],
}

def strip_content(s,pg):
    """删除内容区示例元素，保留导航/title/subtitle/source。"""
    for eid in REMOVE.get(pg,[]):
        try: s=remove_el(s,eid)
        except ValueError as e: print('  WARN',e)
    # 删除所有残留 Picture（示例图）
    s=re.sub(r'\s*<Picture\b[^>]*/>','',s,flags=re.S)
    return s

def source(s,pg,text):
    sid=SHELL.get(pg,('','',''))[2]
    if sid and re.search(r'<Shape id="'+re.escape(sid)+r'"[^>]*txBody=',s):
        s=replace_text(s,sid,text,sz=1050,color='8C8C8C')
        for fld,val in [('left',119),('top',682),('width',1060),('height',30)]:
            try: s=set_style(s,sid,fld,val)
            except: pass
        return s
    # 无来源槽：追加一个来源文本框
    box = shape('SRCPAD',119,680,1070,38,text,1000,'8C8C8C')
    return s.replace('</Slide>', box+'</Slide>')

def save(s,pg):
    # 深色化浅底上的文字（text 的 srgbClr），确保对比度
    darkmap={'FF6900':'B45309','EE822F':'B45309','F2BA02':'8A6100','75BD42':'2E7D32','30C0B4':'00695C','4874CB':'1D4ED8'}
    def fix(m):
        c=m.group(1)
        return m.group(0).replace(c, darkmap.get(c,c))
    # 统一处理所有 srgbClr，避免文本内含转义引号时漏匹配
    s=re.sub(r'(\{"srgbClr":\{"val":")([0-9A-F]{6})("\}\})',
             lambda m: m.group(1)+darkmap.get(m.group(2),m.group(2))+m.group(3), s)
    (OUT/f'{pg:02d}.slide').write_text(s,encoding='utf-8')

def cover_rect():
    # 白色覆盖内容区（在追加内容之前插入，盖住模板示例）
    return rect('COVER',119,152,1072,516,'FFFFFF')
