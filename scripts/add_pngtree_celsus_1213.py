"""2026-12-13 사용자 요청: Pngtree 5개 카테고리 + 셀수스 협동조합 5개 카테고리를
free-hub data/items.json 에 상시(pinned) 항목으로 넣는다. 기존 항목은 건드리지 않고,
아이클릭아트 항목 뒤에 새 블록을 끼워 넣는다."""
import hashlib
import json
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST).replace(microsecond=0).isoformat()

path = "data/items.json"
d = json.load(open(path, encoding="utf-8"))
items = d["items"]


def hid(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def row(category, title, url, source, summary, tags):
    return {
        "id": hid(url),
        "category": category,
        "title": title,
        "url": url,
        "source": source,
        "deadline": None,
        "summary": summary,
        "image": THUMBS.get(url, ""),   # 작은 대표 썸네일(assets/thumbs) — 다시 돌려도 지워지지 않게
        "tags": tags,
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
        "pinned": True,
    }


HOLD = "회원권(유료 멤버십) 결제 보유 · 상시 이용 가능."
SHARE = "저작권 프리 자료 무상공유 · 상시 이용 가능."

# 한 줄 카드(list-one)에 붙는 작은 썸네일 — scripts/thumbs_pngtree_celsus_1213.py 와 같은 값
THUMBS = {
    "https://kor.pngtree.com/so/목업": "assets/thumbs/pngtree-mockup.svg",
    "https://kor.pngtree.com/so/이펙트": "assets/thumbs/pngtree-effect.svg",
    "https://kor.pngtree.com/so/템플릿": "assets/thumbs/pngtree-template.svg",
    "https://kor.pngtree.com/so/텍스처": "assets/thumbs/pngtree-texture.svg",
    "https://kor.pngtree.com/so/배경": "assets/thumbs/pngtree-transparent.svg",
    "https://www.celsus.org/photo": "assets/thumbs/celsus-photo.svg",
    "https://www.celsus.org/25": "assets/thumbs/celsus-audio.svg",
    "https://www.celsus.org/26": "assets/thumbs/celsus-video.svg",
    "https://www.celsus.org/1558586000": "assets/thumbs/celsus-script.svg",
    "https://www.celsus.org/21": "assets/thumbs/celsus-best.svg",
}

new = [
    # ── Pngtree (kor.pngtree.com) ──
    row("design", "Pngtree 목업 (패키지 · 디바이스 · 인쇄)",
        "https://kor.pngtree.com/so/목업", "Pngtree",
        HOLD + " 스마트폰·노트북·티셔츠·패키지·인쇄물 목업 PNG/PSD 모음(이미지 1만 5천+ · 템플릿 2,400+). 상세 페이지에서 바로 내려받아 합성에 쓰면 돼요.",
        ["회원권", "목업"]),
    row("design", "Pngtree 이펙트 (텍스트 효과 · 빛 · 파티클)",
        "https://kor.pngtree.com/so/이펙트", "Pngtree",
        HOLD + " 텍스트 효과·빛·파티클·반짝임 등 이펙트 PNG/PSD 소스 모음. 썸네일·포스터 마감용으로 쓰기 좋아요.",
        ["회원권", "이펙트"]),
    row("design", "Pngtree 템플릿 (포스터 · 배너 · SNS)",
        "https://kor.pngtree.com/so/템플릿", "Pngtree",
        HOLD + " 포스터·배너·SNS·PPT 템플릿(PSD/AI) 모음. 카드뉴스·상세페이지 초안 잡을 때 꺼내 쓰면 돼요.",
        ["회원권", "템플릿"]),
    row("design", "Pngtree 텍스처 (재질 · 패턴 · 표면)",
        "https://kor.pngtree.com/so/텍스처", "Pngtree",
        HOLD + " 종이·금속·패브릭·그라데이션 등 재질·패턴·표면 텍스처 모음. 배경·합성 질감 올릴 때 써요.",
        ["회원권", "텍스처"]),
    row("photo", "Pngtree 투명 PNG · 배경 (누끼 · 일러스트)",
        "https://kor.pngtree.com/so/배경", "Pngtree",
        HOLD + " 누끼 딴 투명 PNG와 배경 이미지 모음. 일러스트·합성 소스로 바로 쓰면 돼요.",
        ["회원권", "PNG · 배경"]),
    # ── 셀수스 협동조합 (celsus.org) ──
    row("photo", "셀수스 협동조합 사진 (저작권 프리 무상공유)",
        "https://www.celsus.org/photo", "셀수스 협동조합",
        SHARE + " 저작권 프리 사진 자료 모음. 출처 표기·사용 조건은 상세 페이지에서 한 번 확인해요.",
        ["무상공유", "사진"]),
    row("etc", "셀수스 협동조합 오디오 (사운드 · 음악 무상공유)",
        "https://www.celsus.org/25", "셀수스 협동조합",
        SHARE + " 사운드·음악 오디오 자료 모음. 영상 배경음·효과음 소스로 쓰면 돼요.",
        ["무상공유", "오디오"]),
    row("etc", "셀수스 협동조합 동영상 (영상 소스 무상공유)",
        "https://www.celsus.org/26", "셀수스 협동조합",
        SHARE + " 영상 소스 모음. 릴스·쇼츠 컷 사이에 끼울 소재로 쓰면 돼요.",
        ["무상공유", "동영상"]),
    row("etc", "셀수스 협동조합 대본 · 시나리오 (텍스트 · 원고 모음)",
        "https://www.celsus.org/1558586000", "셀수스 협동조합",
        SHARE + " 대본·시나리오 등 텍스트·원고 모음. 영상 기획·연출 참고용으로 봐요.",
        ["무상공유", "대본·시나리오"]),
    row("etc", "셀수스 협동조합 금주의 베스트 (인기 무상공유 자료)",
        "https://www.celsus.org/21", "셀수스 협동조합",
        SHARE + " 그 주에 인기 있는 무상공유 자료를 모아 둔 목록. 뭘 받을지 고를 때 먼저 보면 돼요.",
        ["무상공유", "베스트"]),
]

# 같은 URL 이 이미 있으면(재실행) 그 항목은 새 값으로 바꿔요.
by_url = {i["url"]: i for i in items}
for it in new:
    if it["url"] in by_url:
        by_url[it["url"]].update({k: v for k, v in it.items() if k != "first_seen"})

# 아이클릭아트 마지막 항목 뒤에 새 블록을 끼워 넣어요.
insert_at = 0
for idx, it in enumerate(items):
    if it.get("source") == "아이클릭아트":
        insert_at = idx + 1
if insert_at:
    items[insert_at:insert_at] = [it for it in new if it["url"] not in by_url or by_url[it["url"]] is it]
else:
    items.extend(new)

d["items"] = items
d["updated"] = NOW
json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(path, "a", encoding="utf-8").write("\n")
print("added", len(new), "updated_at", NOW, "total", len(items))
