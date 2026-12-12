import json, hashlib

NOW = "2026-12-12T18:30:00+09:00"
path = "data/items.json"
d = json.load(open(path, encoding="utf-8"))
items = d["items"]


def hid(url):
    return hashlib.sha1(url.encode()).hexdigest()[:12]


# 1) Creative Market 같은 URL 중복 병합 (디자이너명 있는 제목·설명 유지, 썸네일 보충)
by_url = {}
merged = []
for i in items:
    u = i["url"]
    if i["source"] == "Creative Market" and u in by_url:
        keep = merged[by_url[u]]
        if not keep.get("image") and i.get("image"):
            keep["image"] = i["image"]
        keep["last_seen"] = max(keep.get("last_seen") or "", i.get("last_seen") or "")
        if not keep.get("summary") and i.get("summary"):
            keep["summary"] = i["summary"]
        continue
    if i["source"] == "Creative Market":
        by_url[u] = len(merged)
    merged.append(i)
items = merged

# 2) 오늘 확인한 기존 항목 last_seen 갱신 (화면에 없던 체험단은 건드리지 않음)
TODAY_CF = {
    "https://www.creativefabrica.com/product/good-star/",
    "https://www.creativefabrica.com/product/made-with-christmas-magic/",
    "https://www.creativefabrica.com/product/merry-christmas-with-coastal-decor/",
}
DESIGNBUNDLES_WEB = "https://designbundles.net/free-design-of-the-week"
FONTBUNDLES_WEB = "https://fontbundles.net/free-font-of-the-week"
CHEONJUN = {f"https://cheonjun.com/products/cheonjun-store-{n}" for n in (100, 99, 98)}
TRIAL_SEEN = {
    "https://tumblbug.com/8202",  # 누아블랑 가을 숲향기
    "https://tumblbug.com/8203",  # 누아블랑 봄숲속 향기
    "https://tumblbug.com/joseon72",
    "https://tumblbug.com/perfume_muk",
    "https://tumblbug.com/eehnus",
    "https://tumblbug.com/book_atelier",
    "https://tumblbug.com/henji",
}
PINNED_SEEN = {
    "https://www.creativefabrica.com/freebies/",
    "https://designbundles.net/free-design-resources",
    "https://www.utoimage.com/?m=goods.free",
    "https://www.iclickart.co.kr/free/freeimage",
    "https://www.iclickart.co.kr/free/pptfree",
    "https://www.iclickart.co.kr/free/fontfree",
    "https://anizzang.co.kr/category",
    "https://cheonjun.com/?catalog=free",
}

for it in items:
    u = it["url"]
    if (
        u in TODAY_CF
        or u in DESIGNBUNDLES_WEB
        or u in FONTBUNDLES_WEB
        or u in CHEONJUN
        or u in TRIAL_SEEN
        or u in PINNED_SEEN
        or it["source"] in ("Creative Market", "Fab (Epic Games)")
    ):
        it["last_seen"] = NOW

# 3) 텀블벅 체험단 알림신청 수 갱신
trial_updates = {
    "https://tumblbug.com/joseon72": "7중 딥머스크의 농밀함. 알림신청 125명.",
    "https://tumblbug.com/perfume_muk": "사색을 담은 묵향 향기. 알림신청 65명.",
    "https://tumblbug.com/eehnus": "브라패드 내장 탑·볼륨 팬츠 요가복. 알림신청 229명.",
    "https://tumblbug.com/book_atelier": "미니북 책갈피 키트. 알림신청 78명.",
    "https://tumblbug.com/henji": "7.5cm 키높이 스니커즈. 알림신청 392명.",
    "https://tumblbug.com/8203": "[팬콜/누적1억] 다시만나는 봄숲속 향기. 알림신청 91명.",
}
for it in items:
    if it["url"] in trial_updates:
        it["summary"] = trial_updates[it["url"]]

# 4) 천준스토어 남은 시간·문구 갱신
for it in items:
    if it["url"] in CHEONJUN:
        it["tags"] = [t for t in it.get("tags", []) if "시간" not in t] + ["95시간 남음"]
        it["summary"] = it["summary"].replace("119시간 남음", "95시간 남음 (12/16 17:15 무료 종료)")

# 5) 새 항목 추가
new_items = [
    # Creative Fabrica 데일리 기프트 (12/12 15:00 교체 → 12/13 15:00 마감)
    {
        "id": hid("https://www.creativefabrica.com/product/toast-bread/"),
        "category": "design",
        "title": "Toast Bread",
        "url": "https://www.creativefabrica.com/product/toast-bread/",
        "source": "Creative Fabrica",
        "deadline": "2026-12-13T15:00:00+09:00",
        "summary": "12/12 데일리 기프트(폰트) — Creative Fabrica Fonts의 동글동글 토스트 감성 디스플레이 폰트. 상업용 라이선스 포함, 12/13 15:00까지 24시간 무료.",
        "image": "https://www.creativefabrica.com/wp-content/uploads/2024/05/16/Toast-Bread-Fonts-97742046-1-312x208.png",
        "tags": ["폰트", "데일리 기프트", "24시간"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    {
        "id": hid("https://www.creativefabrica.com/product/christmas-lights-dog/"),
        "category": "design",
        "title": "Christmas Lights Dog",
        "url": "https://www.creativefabrica.com/product/christmas-lights-dog/",
        "source": "Creative Fabrica",
        "deadline": "2026-12-13T15:00:00+09:00",
        "summary": "12/12 데일리 기프트(그래픽) — Everglyph Designs의 크리스마스 전구를 뒤집어쓴 강아지 일러스트. 상업용 라이선스 포함, 12/13 15:00까지 무료.",
        "image": "https://www.creativefabrica.com/wp-content/uploads/2025/11/17/Christmas-Lights-Dog-Graphics-135689032-1-312x208.png",
        "tags": ["그래픽", "크리스마스", "데일리 기프트", "24시간"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    {
        "id": hid("https://www.creativefabrica.com/product/the-magic-of-christmas-is-not-in-the-presents-but-in-his-presence-2/"),
        "category": "design",
        "title": "The Magic of Christmas is Not in the Presents but in His Presence",
        "url": "https://www.creativefabrica.com/product/the-magic-of-christmas-is-not-in-the-presents-but-in-his-presence-2/",
        "source": "Creative Fabrica",
        "deadline": "2026-12-13T15:00:00+09:00",
        "summary": "12/12 데일리 기프트(크래프트) — Creative Fabrica Crafts의 크리스마스 문구 컷 디자인(SVG·PNG·DXF·EPS). 상업용 라이선스 포함, 12/13 15:00까지 무료.",
        "image": "https://www.creativefabrica.com/wp-content/uploads/2020/11/09/1604957286/The-magic-of-christmas-is-not-in-the-presents-but-312x208.jpg",
        "tags": ["크래프트", "크리스마스", "데일리 기프트", "24시간"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    # 디자인번들·폰트번들 주간 무료 (12/12 00:00 교체 → 12/19 00:00 마감)
    {
        "id": hid("https://designbundles.net/free-design-of-the-week"),
        "category": "design",
        "title": "The Christmas Joy Plus Bundle - Pack of 25 Exciting Designs",
        "url": "https://designbundles.net/free-design-of-the-week",
        "source": "디자인번들",
        "deadline": "2026-12-19T00:00:00+09:00",
        "summary": "이번 주 무료 디자인(12/12 교체) — 크리스마스 디자인 25종 묶음, SVG. 프리미엄 라이선스(상업·개인용).",
        "image": "https://i.fbcd.co/products/resized/resized-750-500/preview-b472ccc7cb5dc2e0fc8da7450e5ad6ab692d7f4af19b30f84767b349a1f61369.jpg",
        "tags": ["이번 주 무료", "SVG", "크리스마스"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    {
        "id": hid("https://fontbundles.net/free-font-of-the-week#elfie"),
        "category": "design",
        "title": "Elfie - Free Font Of The Week",
        "url": "https://fontbundles.net/free-font-of-the-week",
        "source": "디자인번들",
        "deadline": "2026-12-19T00:00:00+09:00",
        "summary": "이번 주 무료 폰트(12/12 교체) — 엘프 감성 장식 폰트(OTF·TTF). Font Bundles 프리미엄 라이선스(상업·개인용).",
        "image": "https://i.fbcd.co/products/resized/resized-750-500/95df11aa1466d4369831d8f4dc141c4f735989833fcc1ebdca821c075930775c.jpg",
        "tags": ["이번 주 무료", "폰트", "크리스마스"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    # 클립스튜디오 한정기간 무료 2건
    {
        "id": hid("https://assets.clip-studio.com/ko-kr/detail?id=2329627"),
        "category": "3d",
        "title": "침엽수 3D 소재 세트 5종 (잎 없음)",
        "url": "https://assets.clip-studio.com/ko-kr/detail?id=2329627",
        "source": "클립스튜디오",
        "deadline": None,
        "summary": "2026-12-11 공개, 기간 한정 무료. 일본 산림의 침엽수 5종(삼나무·사이프러스·레드소나무·전나무·낙송) 3D 소재. 클튜 4.2.0 이상 PRO/EX, 스튜디오 모드 이용.",
        "image": "",
        "tags": ["클립스튜디오", "3D", "소재집", "한정기간 무료"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    {
        "id": hid("https://assets.clip-studio.com/ko-kr/detail?id=2329623"),
        "category": "3d",
        "title": "3D 눈송이 귀걸이",
        "url": "https://assets.clip-studio.com/ko-kr/detail?id=2329623",
        "source": "클립스튜디오",
        "deadline": None,
        "summary": "2026-12-11 공개, 한정기간 무료(이후 100CP 전환). 크리스마스용 3D 눈송이 귀걸이 오브젝트, 클튜 4.2.0 이상 PRO/EX·DEBUT.",
        "image": "",
        "tags": ["클립스튜디오", "3D 오브젝트", "크리스마스", "한정기간 무료"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    # 텀블벅 웹툰배경제작소 헤일로소재 무료 다운로드
    {
        "id": hid("https://tumblbug.com/halo_1"),
        "category": "design",
        "title": "후광부터 문양까지 〈헤일로소재〉 무료 소재 (패턴브러쉬 40종)",
        "url": "https://tumblbug.com/halo_1",
        "source": "텀블벅",
        "deadline": "2026-12-24T23:59:00+09:00",
        "summary": "웹툰배경제작소 펀딩(692% 달성) 기념 무료 공개분 — 패턴브러쉬 자개 20종 + 라인 20종(.sut), 프로젝트 소개의 Pattern Brush40 다운로드에서 받기. 후원 여부와 무관하게 무료, 상업·비상업 사용 가능(재배포·양도 금지).",
        "image": "",
        "tags": ["클립스튜디오", "패턴브러쉬", "웹툰 소재", "무료 배포"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
    # 포스타입 자작 프로그램 (AI 활용 일정관리)
    {
        "id": hid("https://www.postype.com/@whit5water/post/23848026"),
        "category": "etc",
        "title": "DearOrbit — 일정·가계부·메모 통합 관리 프로그램 (12/25까지 무료)",
        "url": "https://www.postype.com/@whit5water/post/23848026",
        "source": "포스타입",
        "deadline": "2026-12-25T00:00:00+09:00",
        "summary": "2026-12-12 공개, 12/25 자정까지 무료(이후 배포 미정). 일정·가계부·달력·메모·갤러리·테마 꾸미기·유튜브 노래재생·항목별 스티커를 한 프로그램에 담았고 안 쓰는 메뉴는 끌 수 있음. Windows x64 실행 파일 78.7MB.",
        "image": "",
        "tags": ["자작 프로그램", "일정관리", "Windows", "기간한정 무료"],
        "first_seen": NOW,
        "last_seen": NOW,
        "notified": False,
    },
]

have = {(i.get("source"), i["title"]) for i in items}
for n in new_items:
    if (n["source"], n["title"]) in have:
        continue
    items.append(n)

# 6) 정렬: 마감 있는 항목 마감 오름차순, 나머지는 뒤로
from datetime import datetime, timezone, timedelta
KST = timezone(timedelta(hours=9))
far = datetime.max.replace(tzinfo=KST)
items.sort(key=lambda i: datetime.fromisoformat(i["deadline"]) if i.get("deadline") else far)

d["items"] = items
json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("총", len(items), "건")
print("추가", len(new_items), "건")
