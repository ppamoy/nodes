#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[DSH fork local] 低延迟榜 -> 速度最快配置(纯 url-test 延迟优先)。"""
import sys
import yaml

SRC = sys.argv[1] if len(sys.argv) > 1 else "export/subs/lowlat.yaml"
DST = sys.argv[2] if len(sys.argv) > 2 else "export/subs/lowlat_router.yaml"
POOL_N = 120

with open(SRC, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

names = [p["name"] for p in (cfg.get("proxies") or [])]
if not names:
    print("no proxies", file=sys.stderr); sys.exit(1)

pool = names[:POOL_N]
UT_URL = "http://www.gstatic.com/generate_204"

# 保持单一 url-test 组，纯延迟优先，从低延迟榜里选最快
cfg["proxy-groups"] = [
    {"name": "自动选择", "type": "url-test", "url": UT_URL,
     "interval": 300, "tolerance": 50, "proxies": pool},
    {"name": "节点选择", "type": "select",
     "proxies": ["自动选择"] + names},
]

cfg["sniffer"] = {
    "enable": True, "enhanced-mode": "normal",
    "sniff": {
        "TLS": {"ports": [443, 8443]},
        "HTTP": {"ports": [80, 8080, 8880], "override-domain": True},
    },
}
cfg["rules"] = [
    "GEOIP,private,DIRECT,no-resolve",
    "GEOIP,cn,DIRECT,no-resolve",
    "MATCH,自动选择",
]
cfg["safe-paths"] = ["/usr/share/openclash/ui", "/etc/openclash"]

with open(DST, "w", encoding="utf-8") as f:
    yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False, width=200)

print(f"speed config -> {DST}: {len(names)} proxies, pool={len(pool)}, MATCH,自动选择")
