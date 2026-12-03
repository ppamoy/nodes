#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[DSH fork local] 把 best.yaml 处理成适合 OpenWrt 透明代理的配置。

- 注入 sniffer（TLS/HTTP），帮助识别真实域名；
- 按目标 IP 分流：私网/CN 直连，其余走代理组（默认"自动选择" url-test）；
- 不改动项目的采集/测评/导出逻辑，仅新增本脚本供 workflow 调用。
"""
import sys
import yaml

SRC = sys.argv[1] if len(sys.argv) > 1 else "export/subs/best.yaml"
DST = sys.argv[2] if len(sys.argv) > 2 else "export/subs/best_router.yaml"

with open(SRC, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

# 1) sniffer：从 TLS SNI / HTTP Host 嗅探域名（不接管 DNS）
cfg["sniffer"] = {
    "enable": True,
    "enhanced-mode": "normal",
    "sniff": {
        "TLS": {"ports": [443, 8443]},
        "HTTP": {"ports": [80, 8080, 8880], "override-domain": True},
    },
}

# 2) 按目标 IP 分流：私网与 CN 直连，其余走代理
#    no-resolve 避免对纯 IP 流量做反向 DNS 查询
cfg["rules"] = [
    "GEOIP,private,DIRECT,no-resolve",
    "GEOIP,cn,DIRECT,no-resolve",
    "MATCH,节点选择",
]

with open(DST, "w", encoding="utf-8") as f:
    yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False, width=200)

print(f"router config -> {DST}: {len(cfg.get('proxies') or [])} proxies, rules={cfg['rules']}")
