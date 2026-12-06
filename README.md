# SapaBantu

Offline-first aid eligibility and nearest-service finder for underserved
communities. Pure Python stdlib, zero network, explainable rules,
SMS-style Indonesian text queries for low-bandwidth phones.

## Why
Families who most need social assistance often do not know which programs
they qualify for, or where the nearest office, posyandu, or disaster post
is. SapaBantu answers both questions offline, with reasons in plain
Indonesian, and ranks nearby services by walking time.

## Run
```
python3 sapabantu.py
python3 -m unittest discover tests -v   # 15 tests
```

## How it works
- Eligibility rules for PKH, BPJS PBI, KIP, Sembako, and disaster aid,
  each returning eligible/not plus human-readable reasons.
- Offline service directory (`data/directory.json`), haversine distance,
  walking-time estimates.
- SMS parser: `BANSOS 4 orang 1200000 2 anak` becomes a structured query.

## Honest limits
Program thresholds are simplified public approximations for guidance,
not official determinations. Directory coordinates are illustrative for
Pekanbaru. Always confirm at the local Dinas Sosial.

## AI disclosure
AI assisted with brainstorming, drafting, and code support. All code was
reviewed, understood, and tested by the entrant (15 tests passing). The
product itself contains no AI model.
