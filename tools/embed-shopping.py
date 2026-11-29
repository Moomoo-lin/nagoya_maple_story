#!/usr/bin/env python3
"""把 shopping/data/*.json 同步進 index.html 的內嵌備份（離線 / file:// 開啟時使用）。
用法：python3 tools/embed-shopping.py   （改完 JSON 後執行一次）"""
import json, re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
names = {'trip':'trip','purchases':'purchases','products':'products','tax':'tax-refunds',
         'cmp':'price-comparisons','pending':'pending-verification','brands':'brands'}
data = {k: json.loads((root/'shopping/data'/f'{v}.json').read_text(encoding='utf-8')) for k, v in names.items()}
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
p = root/'index.html'
s = p.read_text(encoding='utf-8')
pat = re.compile(r'(<script type="application/json" id="ledger-embed">)(.*?)(</script>)', re.S)
assert pat.search(s), 'ledger-embed block not found'
p.write_text(pat.sub(lambda m: m.group(1)+blob+m.group(3), s, count=1), encoding='utf-8')
print('embedded', len(blob), 'bytes')
