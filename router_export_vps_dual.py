#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[DSH fork local] VPS1+VPS2 load-balance + free nodes fallback for OpenWrt.
ASCII-only names; IPs not domains (avoids OpenClash DoH resolve failure).
"""
import sys, yaml

SRC = sys.argv[1] if len(sys.argv) > 1 else "export/subs/fast.yaml"
DST = sys.argv[2] if len(sys.argv) > 2 else "export/subs/vps_dual_router.yaml"

def vps(name, ip, port):
    return {
        "name": name, "type": "vmess", "server": ip, "port": port,
        "uuid": "57c2c60f-51cb-435f-cc2c-c8d370a0a937",
        "alterId": 64, "cipher": "auto", "network": "http", "udp": True,
        "http-opts": {"method": "GET", "path": ["/"],
                      "headers": {"Host": ["HK2SCH130083c18593.wns.windows.com"]}},
    }

V1 = vps("VPS1-MAIN", "132.145.91.216", 30003)
V2 = vps("VPS2-MAIN", "152.70.232.191", 30002)

with open(SRC, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)
free = [p for p in (cfg.get("proxies") or [])]
for i, p in enumerate(free):
    p["name"] = "F%03d" % i
names = [p["name"] for p in free]
pool = names[:60]
UT = "http://www.gstatic.com/generate_204"

groups = [
    {"name": "VPS-LB", "type": "load-balance", "strategy": "consistent-hashing",
     "url": UT, "interval": 300, "proxies": ["VPS1-MAIN", "VPS2-MAIN"]},
    {"name": "MAIN", "type": "fallback", "url": UT, "interval": 300,
     "proxies": ["VPS1-MAIN", "VPS2-MAIN"] + pool[:8]},
    {"name": "LB", "type": "load-balance", "strategy": "consistent-hashing",
     "url": UT, "interval": 300, "proxies": ["G1", "G2", "G3", "G4"]},
]
for i in range(4):
    groups.append({"name": "G%d" % (i+1), "type": "url-test", "url": UT,
                   "interval": 300, "tolerance": 50, "proxies": pool[i::4]})
groups.append({"name": "AUTO", "type": "url-test", "url": UT,
               "interval": 300, "tolerance": 50,
               "proxies": ["VPS1-MAIN", "VPS2-MAIN"] + pool})
groups.append({"name": "SELECT", "type": "select",
               "proxies": ["VPS-LB", "MAIN", "LB", "AUTO", "VPS1-MAIN", "VPS2-MAIN"] + names})

cfg["proxies"] = [V1, V2] + free
cfg["proxy-groups"] = groups
cfg["sniffer"] = {"enable": True, "enhanced-mode": "normal",
    "sniff": {"TLS": {"ports": [443, 8443]},
              "HTTP": {"ports": [80, 8080, 8880], "override-domain": True}}}
cfg["rules"] = ["GEOIP,private,DIRECT,no-resolve", "GEOIP,cn,DIRECT,no-resolve", "MATCH,VPS-LB"]

with open(DST, "w", encoding="utf-8", newline="\n") as f:
    yaml.safe_dump(cfg, f, allow_unicode=False, sort_keys=False, width=200)
print("vps-dual config ->", DST, "free=", len(free))
