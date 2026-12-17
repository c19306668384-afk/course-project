# -*- coding: utf-8 -*-
"""全量 lint：逐页检查 40 页，汇总 ok / error / warning。"""
import subprocess, json, re
from pathlib import Path

ROOT = Path(__file__).parent
import os
os.chdir(ROOT)

DECK = './创新项目立项书_自我缓解设备.pptx'
results = []
bad = []

for i in range(1, 41):
    dsl = f'./slides/{i:02d}.slide'
    cmd = f'slidep lint "{DECK}" --dsl-file "{dsl}" --project-dir "./template"'
    r = subprocess.run(
        cmd, shell=True, capture_output=True, text=True, encoding='utf-8', errors='ignore'
    )
    out = r.stdout or ''
    # 抽取最后一个 {"ok": ...} JSON 对象
    m = None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith('{"ok"'):
            m = line
    data = None
    if m:
        try:
            data = json.loads(m)
        except Exception as e:
            data = {'ok': None, 'parse_error': str(e)}
    if data is None:
        bad.append((i, 'NO_JSON', (out[-200:] or (r.stderr or '')[-200:])))
        results.append((i, None, 'NO_JSON', ''))
        continue
    ok = data.get('ok')
    diags = data.get('diagnostics') or []
    errs = [d for d in diags if d.get('severity') == 'error']
    warns = [d for d in diags if d.get('severity') == 'warning']
    baselined = data.get('baselined') or {}
    if not ok or errs:
        bad.append((i, ok, errs, warns))
    results.append((i, ok, len(errs), len(warns), list(baselined.keys())))

print('===== 全量 lint 汇总 =====')
for row in results:
    print(row)
print('===== 不合格页 =====')
if not bad:
    print('none')
else:
    for i, ok, errs, warns in bad:
        print(f'--- P{i:02d} ok={ok} ---')
        if isinstance(errs, list):
            for e in errs:
                print('  ERROR:', e.get('ruleId'), '|', (e.get('message') or '')[:400])
            for w in (warns or []):
                print('  WARN :', w.get('ruleId'), '|', (w.get('message') or '')[:200])
        else:
            print(' ', errs)
print('===== 不合格页数 =====', len(bad))
