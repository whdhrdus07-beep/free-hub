#!/usr/bin/env python3
"""2026-12-17 free-hub items.json 정리 (화니).

1) 게임파워 큐레이션 적용 — 에픽게임즈 스토어(한국 미지원)·잡화·언어 부담 항목은 빼고,
   공포·레이싱·도트 같은 장르 항목과 스토브 항목만 남겨요.
2) Creative Fabrica 데일리 기프트 3종에 `group` 값을 넣어, 하나만 골라도 3개가 같이 선택되게 해요.
"""
import json
import sys

sys.path.insert(0, "crawler")
import crawl  # noqa: E402

PATH = "data/items.json"

data = json.load(open(PATH, encoding="utf-8"))
items = data["items"]

kept, dropped = [], []
for it in items:
    if str(it.get("source", "")).strip() != "GamePower":
        kept.append(it)
        continue
    ok, genre_tags, why = crawl.gp_verdict(
        it.get("title", ""), " ".join(it.get("tags") or []), it.get("summary", ""), it.get("url", ""))
    if not ok:
        dropped.append((it.get("title", ""), why))
        continue
    worth = [t for t in (it.get("tags") or []) if str(t).startswith("정가")]
    base = [t for t in (it.get("tags") or []) if not str(t).startswith("정가")]
    # 장르 태그를 앞에 놓아 카드에서 바로 보이게 해요.
    it["tags"] = genre_tags + [t for t in base if t not in genre_tags] + worth
    kept.append(it)

# Creative Fabrica 데일리 기프트는 하루 3개가 한 묶음
cf = 0
for it in kept:
    if it.get("source") == "Creative Fabrica" and "데일리 기프트" in (it.get("tags") or []) and it.get("deadline"):
        it["group"] = "cf-daily-" + it["deadline"][:10]
        cf += 1

data["items"] = kept
json.dump(data, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("게임파워 제외", len(dropped), "건")
for t, why in dropped:
    print("  -", t[:60], "|", why)
print("데일리 기프트 묶음 지정", cf, "건 / 남은 항목", len(kept), "건")
