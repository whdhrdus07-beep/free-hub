import json, hashlib, datetime

NOW = "2026-12-10T18:15:00+09:00"
path = "data/items.json"
d = json.load(open(path, encoding="utf-8"))
items = d["items"]


def hid(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


# 1) 만료된 Creative Fabrica 12-09 배치 제거
expired_cf = {
    "https://www.creativefabrica.com/product/rising-winter/",
    "https://www.creativefabrica.com/product/all-i-want-for-christmas-is-a-nap-6/",
    "https://www.creativefabrica.com/product/papel-picado-christmas-tree-4/",
}
# 2) 천준 만료(그랜드 피아노) 제거
expired_other = {"https://cheonjun.com/products/cheonjun-store-96"}
items = [i for i in items if i["url"] not in expired_cf and i["url"] not in expired_other]

# 3) Creative Market 같은 URL 중복 병합(디자이너명 있는 제목 유지 + 썸네일 보충)
by_url = {}
merged = []
for i in items:
    u = i["url"]
    if i["source"] == "Creative Market" and u in by_url:
        keep = merged[by_url[u]]
        if not keep.get("image") and i.get("image"):
            keep["image"] = i["image"]
        keep["last_seen"] = max(keep.get("last_seen") or "", i.get("last_seen") or "")
        continue
    if i["source"] == "Creative Market":
        by_url[u] = len(merged)
    merged.append(i)
items = merged

# 4) Creative Fabrica 12-10 데일리 기프트 3종 추가
DEADLINE_CF = "2026-12-11T15:00:00+09:00"
new_items = [
    {
        "id": hid("https://www.creativefabrica.com/product/paws-doggy/"),
        "category": "design",
        "title": "Paws Doggy",
        "url": "https://www.creativefabrica.com/product/paws-doggy/",
        "source": "Creative Fabrica",
        "deadline": DEADLINE_CF,
        "summary": "12/10 데일리 기프트(폰트) — 강아지 발바닥 테마 디스플레이 폰트, 상업용 라이선스 포함. 하루(12/11 15:00까지)만 무료.",
        "image": "https://cdn.creativefabrica.com/2022/05/05/Paws-Doggy-Fonts-30079514-1-1.png",
        "tags": ["폰트", "데일리 기프트", "24시간"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    {
        "id": hid("https://www.creativefabrica.com/product/christmas-cute-underneath/"),
        "category": "design",
        "title": "Christmas Cute Underneath",
        "url": "https://www.creativefabrica.com/product/christmas-cute-underneath/",
        "source": "Creative Fabrica",
        "deadline": DEADLINE_CF,
        "summary": "12/10 데일리 기프트(그래픽) — 겨울 코트에 파묻힌 사람과 문구 디자인, PNG·SVG 2파일. 상업용 라이선스, 24시간 한정.",
        "image": "https://cdn.creativefabrica.com/2025/11/20/Christmas-Cute-Underneath-Graphics-135915573-1.png",
        "tags": ["그래픽", "겨울", "데일리 기프트", "24시간"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    {
        "id": hid("https://www.creativefabrica.com/daily-gifts#cute-christmas-trees"),
        "category": "design",
        "title": "Cute Christmas Trees",
        "url": "https://www.creativefabrica.com/daily-gifts",
        "source": "Creative Fabrica",
        "deadline": DEADLINE_CF,
        "summary": "12/10 데일리 기프트(크래프트) — Creative Fabrica Crafts의 크리스마스 트리 컷 디자인(SVG·PNG·DXF·EPS). 상업용 라이선스, 24시간 한정.",
        "image": "",
        "tags": ["크래프트", "크리스마스", "데일리 기프트", "24시간"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
]
items.extend(new_items)

# 5) 갱신: 천준스토어 카운트다운 / 텀블벅 체험단 달성·알림 수 / last_seen
cheonjun = {
    "https://cheonjun.com/products/cheonjun-store-97": (
        "2026-12-11T14:15:00+09:00",
        "18:15 기준 20시간 남음(12/11 오후 유료 전환 예정). 클립스튜디오 외곽선 3D 소품, 로그인 없이 바로 다운로드. 링크 공유만 가능, 파일 재배포·판매 금지.",
        "20시간 남음",
    ),
    "https://cheonjun.com/products/cheonjun-store-100": (
        "2026-12-16T17:15:00+09:00",
        "18:15 기준 143시간 남음. Basketball.zip 22.9MB 바로 다운로드. 클립스튜디오 외곽선 3D 소품, 링크 공유만 가능, 파일 재배포·판매 금지.",
        "143시간 남음",
    ),
    "https://cheonjun.com/products/cheonjun-store-99": (
        "2026-12-16T17:15:00+09:00",
        "18:15 기준 143시간 남음. 클립스튜디오 외곽선 3D 소품, 로그인 없이 바로 다운로드. 링크 공유만 가능, 파일 재배포·판매 금지.",
        "143시간 남음",
    ),
    "https://cheonjun.com/products/cheonjun-store-98": (
        "2026-12-16T17:15:00+09:00",
        "18:15 기준 143시간 남음. 클립스튜디오 외곽선 3D 소품, 로그인 없이 바로 다운로드. 링크 공유만 가능, 파일 재배포·판매 금지.",
        "143시간 남음",
    ),
}
tb = {
    "https://tumblbug.com/8203": "봄 향기 싱크로율 100% 향수, 새 프로젝트. 알림신청 79명.",
    "https://tumblbug.com/folded-line": "앞뒤를 뒤집어 읽는 양면 제본, 같은 날 두 신문과 두 시선을 담은 3부작 제1권. 알림신청 10명.",
    "https://tumblbug.com/eehnus": "브라패드 내장 탑·볼륨 팬츠 요가복. 알림신청 216명.",
    "https://tumblbug.com/henji": "신는 순간 7.5cm 커지는 키높이 스니커즈 HENJI. 알림신청 196명.",
    "https://tumblbug.com/min-chan": "원고지 규칙이 저절로 맞춰지는 PC 원고지 프로그램, 빨간 펜 첨삭·원고지 PDF 출력. 알림신청 70명.",
    "https://tumblbug.com/joseon72": "7중 딥머스크 향 세안제 2탄. 알림신청 113명.",
    "https://tumblbug.com/book_atelier": "직접 만드는 미니북 책갈피와 미니 책장 키트. 알림신청 63명.",
}
refresh_sources = {"디자인번들", "Creative Market", "Fab (Epic Games)", "유토이미지", "애니짱"}

for i in items:
    u = i["url"]
    if u in cheonjun:
        dl, summ, tag = cheonjun[u]
        i["deadline"] = dl
        i["summary"] = summ
        i["tags"] = [t for t in i.get("tags", []) if not t.endswith("남음")] + [tag]
        i["last_seen"] = NOW
    if u in tb:
        i["summary"] = tb[u]
        i["last_seen"] = NOW
    if i["source"] in refresh_sources:
        i["last_seen"] = NOW
    if i["id"] == "250fb5fe4c3c":  # Creative Fabrica Freebies 상시 카드
        i["last_seen"] = NOW

# 6) 텀블벅 체험단 신규 1건
items.append(
    {
        "id": hid("https://tumblbug.com/perfume_muk"),
        "category": "trial",
        "title": "한지에 스며드는 사색의 향, 묵향 (센트유니크 탐향)",
        "url": "https://tumblbug.com/perfume_muk",
        "source": "텀블벅 체험단",
        "deadline": None,
        "summary": "사색을 담은 묵향 향기, 재출시 프로젝트. 알림신청 52명(12/10 18:15 기준).",
        "image": "",
        "tags": ["체험단"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    }
)

# 7) 천준스토어 상시 카드: 무료 22종으로 정리
for i in items:
    if i["id"] == "ebfd5c0c0f3e":
        i["title"] = "천준스토어 무료 3D 소품 · 외곽선 리더기 (무료 카탈로그 22종)"
        i["tags"] = [t.replace("무료 23종", "무료 22종") for t in i["tags"]]
        i["summary"] = (
            "클립스튜디오·스케치업용 외곽선 3D 소품을 로그인 없이 바로 내려받는 무료 카탈로그(현재 22종). "
            "그랜드 피아노는 12/9 유료 전환돼 목록에서 빠졌고, 통기타(12/11 오후)·농구공·축구공·야구공(12/16 오후)이 카운트다운 중이에요. "
            "무료 다운로드 횟수가 차면 유료로 전환되고 지금까지 13종이 전환됐어요. 상품 링크 공유만 되고 파일 재배포·양도·재판매는 금지."
        )
        i["last_seen"] = NOW

d["items"] = items
d["updated"] = "2026-12-10T18:16:00+09:00"
json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("total", len(items))
from collections import Counter
print(Counter(i["source"] for i in items))
