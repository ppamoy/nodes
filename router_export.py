#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""[DSH fork local] 把高速榜 fast.yaml 处理成适合 OpenWrt 的负载均衡配置。

设计：
- 数据源 fast.yaml 已是项目实测带宽 >=1MB/s 并按速度排序的高速榜。
- 取前 N 个高速节点，交错分成 K 个 url-test 子组（每组先测活选最快可用节点）。
- load-balance 组在 K 个"已验证可用"的子组间做 consistent-hashing 分摊 -> 聚合带宽且避免失效节点。
- 保留"自动选择"(url-test) 作兜底，"节点选择"(select) 默认走负载均衡。
- 按目标 IP 分流：私网/CN 直连，其余走代理。sniffer 识别真实域名。
"""
import sys
import yaml

SRC = sys.argv[1] if len(sys.argv) > 1 else "export/subs/fast.yaml"
DST = sys.argv[2] if len(sys.argv) > 2 else "export/subs/fast_router.yaml"
POOL_N = 24   # 高速节点池大小（项目速度榜前 24）
K = 4         # 分成 4 个 url-test 子组

with open(SRC, encoding="utf-8") as f:
    cfg = yaml.safe_load(f)

names = [p["name"] for p in (cfg.get("proxies") or [])]
if not names:
    print("no proxies", file=sys.stderr)
    sys.exit(1)

pool = names[:POOL_N]
if len(pool) < K:
    K = 1

UT_URL = "http://www.gstatic.com/generate_204"
groups = []

# K 个 url-test 子组（交错分组，避免同地区/同类型集中，每组选出当前最快可用节点）
subgroups = []
for i in range(K):
    members = pool[i::K]
    gname = f"高速组{i+1}"
    groups.append({
        "name": gname, "type": "url-test", "url": UT_URL,
        "interval": 300, "tolerance": 50, "proxies": members,
    })
    subgroups.append(gname)

# 负载均衡：在已测活的子组间按目标哈希分摊（同站稳定出口 + 多连接聚合带宽）
groups.append({
    "name": "负载均衡", "type": "load-balance",
    "strategy": "consistent-hashing", "url": UT_URL, "interval": 300,
    "proxies": subgroups,
})

# 自动选择兜底：全部高速池里选延迟最低
groups.append({
    "name": "自动选择", "type": "url-test", "url": UT_URL,
    "interval": 300, "tolerance": 50, "proxies": pool,
})

# 节点选择：默认负载均衡，可手动切换；并列出全部节点
groups.append({
    "name": "节点选择", "type": "select",
    "proxies": ["负载均衡", "自动选择"] + names,
})

cfg["proxy-groups"] = groups

# sniffer：不接管 DNS，从 TLS/HTTP 嗅探真实域名
cfg["sniffer"] = {
    "enable": True,
    "enhanced-mode": "normal",
    "sniff": {
        "TLS": {"ports": [443, 8443]},
        "HTTP": {"ports": [80, 8080, 8880], "override-domain": True},
    },
}

# 按目标 IP 分流
cfg["rules"] = [
    "GEOIP,private,DIRECT,no-resolve",
    "GEOIP,cn,DIRECT,no-resolve",
    "MATCH,节点选择",
]

with open(DST, "w", encoding="utf-8") as f:
    yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False, width=200)

print(f"router LB config -> {DST}")
print(f"  total proxies={len(names)}, fast pool={len(pool)}, subgroups={subgroups}")
print(f"  groups={[g['name']+':'+g['type'] for g in groups]}")
