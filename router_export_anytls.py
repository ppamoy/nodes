#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 export/subs/all.yaml 提取全部 anytls 节点，输出成 router 用的 proxies-only YAML。
供 daily.yml 加密发布为 data/anytls.enc。
"""
import sys, yaml

src = sys.argv[1] if len(sys.argv) > 1 else 'export/subs/all.yaml'
dst = sys.argv[2] if len(sys.argv) > 2 else 'export/subs/anytls_only.yaml'

try:
    c = yaml.safe_load(open(src, encoding='utf-8')) or {}
except Exception as e:
    print('load err', e)
    sys.exit(1)

seen = set()
out = []
for p in (c.get('proxies') or []):
    if str(p.get('type', '')).lower() != 'anytls':
        continue
    k = (p.get('server'), p.get('port'))
    if k in seen:
        continue
    seen.add(k)
    out.append(p)

with open(dst, 'w', encoding='utf-8') as f:
    f.write(yaml.safe_dump({'proxies': out}, allow_unicode=False, sort_keys=False))
print('anytls nodes:', len(out))
