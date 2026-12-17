# -*- coding: utf-8 -*-
"""第23页文字收紧：收益区第5条还原原文，差异化三点压缩到不溢出。"""
from pptx import Presentation

PATH = r'D:\course\Business and Marketing\项目立项书\三带一小组创新项目立项书_v2.pptx'
p = Presentation(PATH)
s = p.slides[22]

fix = {
    'X4_benefit': [
        '用得踏实',
        '安全看得见＋随时可停：贴好才输出、强度缓升、橙色停止键',
        '一个人装得好',
        '基准传递定位＋桌面控制器，不再需要第二个人在场',
        '强弱自己掌控',
        '无级微调——“多加一个难受，减一个没效果”不复存在',
        '不用为这点酸胀反复跑医院',
        '省的是排队、限次、请假——省事≠省钱',
        '不夸大，也不将就',
        '不承诺治好、不替代医院——主动划边界反而更可信',
    ],
    'X4_diff': [
        '三点差异化：',
        '① 安全三件套（S·M1）：接触自检＋跨心脏限制——全行业 0 款确证',
        '② 单人可及（S·E1）：作用/控制分离＋传递佩戴——脉冲组 0 款做到',
        '③ 体验验收（A·M2/M3）：无级微调＋60 秒引导——8 款竞品全灭',
    ],
}

for sh in s.shapes:
    if sh.has_text_frame and sh.name in fix:
        texts = fix[sh.name]
        for pi, txt in enumerate(texts):
            runs = sh.text_frame.paragraphs[pi].runs
            if runs:
                runs[0].text = txt
                for e in runs[1:]:
                    e.text = ''

p.save(PATH)
print('OK')
