# -*- coding: utf-8 -*-
"""第五部分 产品概念设计 P25-P30 内容生成（文字与来源；图片src留待生成后替换）"""
import sys; sys.path.insert(0,'.')
from _lib import *

def build():
    # ---------- P25 产品概念设计图 ----------
    s=load(25)
    s=fix_source(s,'0001ad',"设计来源：B1 轻量化双肩细带式颈肩穿戴方案 + 颈部2 设计图；概念示意图由 AI 生成，非最终设计产出",sz=950)
    save(s,25)

    # ---------- P26 产品概念爆炸图 ----------
    s=load(26)
    s=append_source_box(s,114,681)
    s=fix_source(s,'SOURCEBOX',"设计来源：B1 工业设计方案 M1–M6 结构分解；概念爆炸示意图由 AI 生成，非最终工程图",sz=950)
    save(s,26)

    # ---------- P27 概念名称 + CMF 提案（纯文字页）----------
    s=load(27)
    s=replace_shape_text(s,'0001b2',["5-3 概念名称与 CMF 提案"],sz=2600)
    s=replace_shape_text(s,'0001b3',[
      "综合设计创新点，形成一套完整概念方案并命名。",
      "方案方向：一个人也能贴准、当场找到“刚好那档”的颈部舒缓穿戴设备。",
    ],sz=2200)
    s=replace_shape_text(s,'0001b4',["① 概念名称 + 一句设计主张"],sz=1400)
    s=replace_shape_text(s,'0001b5',[
      "概念名称：颈舒·刚刚好（工作名）｜主张句：为“非规律运动型的自己扛族”，做一件一个人就能贴准、当场找到那档刚好的颈部舒缓穿戴。",
    ],sz=1000)
    s=replace_shape_text(s,'0001b6',["② CMF 提案：颜色 / 材质 / 工艺 + 一句话理由"],sz=1400)
    s=replace_shape_text(s,'0001b7',[
      "颜色：石墨灰/银灰低饱和色系——理由：无龄感、不像医疗器械（QA-Q17 便携穿戴 46.4%）；",
      "材质：编织织物＋哑光工程塑料——理由：轻角色、随身不突兀；工艺：磨砂金属接口——理由：对应“贴得准”的精密感。",
    ],sz=1000)
    # 概念升华补充框 + 来源
    c=[
      "概念升华：不只是一个按摩工具，更是一份“我自己能搞定”的小小确认。",
      "对外第一句：这一次，你自己就能找到那档刚好的感觉（Slogan「不用猜，刚好就行」待合规审核）。",
      "三条确定性交付落到形态：连续可见的强度显示 + 单人可贴准的双肩细带 + 接触质量可见。",
    ]
    # 纵向重排，避免文字被框高截断
    s=set_style_field(s,'0001b3','height',100)
    s=set_style_field(s,'0001b4','top',318)
    s=set_style_field(s,'0001b5','top',352); s=set_style_field(s,'0001b5','height',58)
    s=add_textbox(s,'NEWCONTENT',96,418,1088,86,c,1000)
    s=set_style_field(s,'0001b6','top',516)
    s=set_style_field(s,'0001b7','top',550); s=set_style_field(s,'0001b7','height',104)
    s=append_source_box(s,114,681)
    s=fix_source(s,'SOURCEBOX',"设计来源：产品定义_最终版 v1.3 §7.4/7.5（Slogan与概念升华为待合规审核草稿）；B1 工业设计方案 CMF 段",sz=930)
    save(s,27)

    # ---------- P28/P29/P30 场景图 ----------
    scenes={
      28:("场景01｜工位间隙·久坐",
          "久坐≥6h 的上班族，工位间隙戴上，边做事边用——不专门腾时间、不需要第二个人。"),
      29:("场景02｜独居夜晚·一个人",
          "一个人住也能贴准、自己按停、当场确认那档刚好——破解“没人帮就干脆不用”(QB-Z 93.3%)。"),
      30:("场景03｜居家沙发·伴随放松",
          "看电视／听音乐时戴着，身体舒缓不打断生活——对应“轻角色”，拒绝像个病人的疗程。"),
    }
    for pg,(title,desc) in scenes.items():
        s=load(pg)
        s=replace_shape_text(s,'0001b9' if pg==28 else ('0001bc' if pg==29 else '0001bf'),["5-4 产品应用场景图"],sz=2600)
        _tid='0001ba' if pg==28 else ('0001bd' if pg==29 else '0001c0')
        s=replace_shape_text(s,_tid,[title],sz=1500)
        s=set_style_field(s,_tid,'width',380)
        c=[desc,"", "场景依据：主要用户分析 8 个真实情境（场景2 医院平替 / 场景4 久坐间隙 / 场景5 伴随式 / 场景7 独居阻断）。"]
        s=add_textbox(s,'NEWCONTENT',47,272,368,250,c,1000)
        s=append_source_box(s,114,681)
        s=fix_source(s,'SOURCEBOX',"场景来源：主要用户分析 S001–S005 访谈原话 + 问卷 A n=125 / B n=15；场景示意图由 AI 生成",sz=930)
        save(s,pg)

if __name__=='__main__':
    build()
    print('PART5 generated P25-P30')
