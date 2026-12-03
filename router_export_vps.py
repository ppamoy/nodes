#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[DSH fork local] VPS-main + free nodes fallback config for OpenWrt.

Key fixes baked in:
- Own VPS node uses IP (132.145.91.216) not domain -> avoids OpenClash DoH resolve failure.
- All proxy/group names ASCII -> avoids old OpenClash ruby UTF-8 parse failures.
- Own VPS is first in a `fallback` group -> stable main, free nodes only fill when VPS fails.
"""
import sys, yaml

SRC = sys.argv[1] if len(sys.argv) > 1 else "export/subs/fast.yaml"
DST = sys.argv[2] if len(sys.argv) > 2 else "export/subs/vps_router.yaml"

VPS = {
    "name": "VPS-MAIN",
    "type": "vmess",
    "server": "132.145.91.216",
    "port": 30003,
    "uuid": "57c2c60f-51cb-435f-cc2c-c8d370a0a937",
    "alterId": 64,
    "cipher": "auto",
    "network": "http",
    "udp": True,
    "http-opts": {"method": "GET", "path": ["/"],
                  "headers": {"Host": ["HK2SCH130083c18593.wns.windows.com"]}},
}

with open(SRC, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
free = [p for p in (cfg.get("proxies") or [])]
for i, p in enumerate(free):
    p["name"] = "F%03d" % i
names = [p["name"] for p in free]
pool = names[:60]
UT = "http://www.gstatic.com/generate_204"

groups = [
    {"name": "MAIN", "type": "fallback", "url": UT, "interval": 300,
     "proxies": ["VPS-MAIN"] + pool[:8]},
    {"name": "LB", "type": "load-balance", "strategy": "consistent-hashing",
     "url": UT, "interval": 300, "proxies": ["G1", "G2", "G3", "G4"]},
]
for i in range(4):
    groups.append({"name": "G%d" % (i+1), "type": "url-test", "url": UT,
                   "interval": 300, "tolerance": 50, "proxies": pool[i::4]})
groups.append({"name": "AUTO", "type": "url-test", "url": UT,
               "interval": 300, "tolerance": 50, "proxies": ["VPS-MAIN"] + pool})
groups.append({"name": "SELECT", "type": "select",
               "proxies": ["MAIN", "LB", "AUTO", "VPS-MAIN"] + names})

cfg["proxies"] = [VPS] + free
cfg["proxy-groups"] = groups
cfg["sniffer"] = {"enable": True, "enhanced-mode": "normal",
    "sniff": {"TLS": {"ports": [443, 8443]},
              "HTTP": {"ports": [80, 8080, 8880], "override-domain": True}}}
cfg["rules"] = ["GEOIP,private,DIRECT,no-resolve", "GEOIP,cn,DIRECT,no-resolve", "MATCH,MAIN"]
with open(DST, "w", encoding="utf-8", newline="\n") as f:
    yaml.safe_dump(cfg, f, allow_unicode=False, sort_keys=False, width=200)
print("vps-router config ->", DST, "proxies=", len(cfg["proxies"]))
