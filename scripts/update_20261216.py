#!/usr/bin/env python3
"""2026-12-16 18:00 free-hub items.json 병합 스크립트 (화니)"""
import json, hashlib

PATH = "data/items.json"
NOW = "2026-12-16T18:45:00+09:00"

with open(PATH, encoding="utf-8") as f:
    data = json.load(f)

items = data["items"]


def new_id(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def upsert(url, **fields):
    for it in items:
        if it["url"] == url:
            it.update(fields)
            it["last_seen"] = NOW
            return "updated"
    it = {"id": new_id(url), "url": url}
    it.update(fields)
    it.setdefault("category", "design")
    it.setdefault("image", "")
    it.setdefault("tags", [])
    it["first_seen"] = NOW
    it["last_seen"] = NOW
    it["notified"] = False
    items.append(it)
    return "added"


updated_urls = set()


def track(res, url):
    updated_urls.add(url)
    return res


# ---------- 1. Creative Fabrica 데일리 기프트 (12/16 15:00 ~ 12/17 15:00) ----------
CF_DEADLINE = "2026-12-17T15:00:00+09:00"
cf = [
    ("Stay Fair", "https://www.creativefabrica.com/product/stay-fair/",
     "12/16 데일리 기프트(폰트) — Creative Fabrica Fonts의 모던 세리프 폰트. 상업용 라이선스 포함, 12/17 15:00까지 24시간 무료.",
     ["폰트", "데일리 기프트", "24시간"]),
    ("Holiday Mischief Christmas Elf", "https://www.creativefabrica.com/product/holiday-mischief-christmas-elf/",
     "12/16 데일리 기프트(그래픽) — Everglyph Designs의 크리스마스 엘프 카와이 그래픽(PNG·SVG). 상업용 라이선스 포함, 12/17 15:00까지 24시간 무료.",
     ["그래픽", "데일리 기프트", "24시간", "SVG"]),
    ("Christmas Post Card, Vintage Ephemera - Santa Claus", "https://www.creativefabrica.com/product/christmas-post-card-vintage-ephemera-santa-claus-2/",
     "12/16 데일리 기프트(크래프트) — Creative Fabrica Crafts의 빈티지 산타 크리스마스 엽서 커팅 파일(SVG·투명 PNG·DXF·EPS). 상업용 라이선스 포함, 12/17 15:00까지 24시간 무료. (12/8 데일리 기프트와 같은 상품이 다시 올라옴)",
     ["크래프트", "데일리 기프트", "24시간", "SVG"]),
]
for title, url, summary, tags in cf:
    print("CF", track(upsert(url, title=title, source="Creative Fabrica", category="design",
                            deadline=CF_DEADLINE, summary=summary, tags=tags), url))

# ---------- 2. Fab 기간 한정 무료 새 배치 (12/16 ~ 12/29 23:59 KST) ----------
FAB_DEADLINE = "2026-12-29T23:59:00+09:00"
fab = [
    ("Inspection System Pro (Moonville Entertainment)",
     "https://www.fab.com/listings/26d11592-c261-4c4f-be68-30f25f0d837d",
     "Fab 기간 한정 무료 12/16 새 배치(12/29 23:59 KST까지) — Moonville Entertainment의 조사·검사(Inspection) 시스템. 정가 ₩29,503 → 무료. Epic Games 계정으로 라이브러리에 담으면 계속 보유.",
     ["기간한정 무료", "3D 모델", "게임 에셋", "원래 ₩29,503"]),
    ("Frostscape (CropCraft Studios)",
     "https://www.fab.com/listings/d998e898-995e-4287-a765-7f60df233438",
     "Fab 기간 한정 무료 12/16 새 배치(12/29 23:59 KST까지) — CropCraft Studios의 언리얼엔진용 겨울 숲 환경 팩(웨스턴 헴록 침엽수 등). 정가 ₩25,812 → 무료.",
     ["기간한정 무료", "3D 모델", "환경", "언리얼", "원래 ₩25,812"]),
    ("VLGS 2D Sidescroller Framework (Vanlife Game Studio)",
     "https://www.fab.com/listings/b8f645bf-b94b-4fcb-b83f-e9a1dd0b5bbe",
     "Fab 기간 한정 무료 12/16 새 배치(12/29 23:59 KST까지) — Vanlife Game Studio의 언리얼엔진용 2D 사이드스크롤러 게임 프레임워크 템플릿(서드파티 플러그인 없이 동작). 정가 ₩14,743 → 무료.",
     ["기간한정 무료", "게임 템플릿", "언리얼", "원래 ₩14,743"]),
]
for title, url, summary, tags in fab:
    print("FAB", track(upsert(url, title=title, source="Fab (Epic Games)", category="3d",
                             deadline=FAB_DEADLINE, summary=summary, tags=tags), url))

# ---------- 3. 클립스튜디오 한정 무료 신규 (12/15 공개) ----------
cs = [
    ("【한정 기간 무료 제공】효과음 모음집4 (공격력센주인님)",
     "https://assets.clip-studio.com/ko-kr/detail?id=2330817",
     "2026-12-15 공개, 12/17 자정 유료 전환 예정인 한정 기간 무료. 웹툰·만화용 효과음(의성어) 모음집, 수정하기 쉽게 벡터 레이어로 작성. 획을 겹쳐 쓴 효과음은 확대·축소 시 래스터화 권장. 클튜 소재집.",
     ["클립스튜디오", "효과음", "웹툰 소재", "한정기간 무료"],
     "2026-12-17T00:00:00+09:00"),
    ("[한정 시간 무료] S 남성 헤드 01 (sononaka)",
     "https://assets.clip-studio.com/ko-kr/detail?id=2330721",
     "2026-12-15 공개, 한정 시간 무료(이후 20CP 전환 예정). 고개를 숙이거나 비스듬히 돌린 각도에서도 이목구비가 또렷하게 따라오는 남성 3D 두상(.cs3o). 머리 두글 기능 사용, 캔버스에 가져올 땐 광원 끄기. 클튜 5.2.0 이상.",
     ["클립스튜디오", "3D 두상", "남성", "한정기간 무료"],
     None),
    ("(48시간 무료) 3D 셔츠교차끈 (내가만든소재너를위해구웠지)",
     "https://assets.clip-studio.com/ko-kr/detail?id=2329745",
     "2026-12-15 공개, 48시간 한정 무료. 셔츠 앞섶에 엇갈려 달린 끈 3D 오브젝트(.cs3o). 끈 그리기가 번거로울 때 붙여 쓰는 용도. 클튜 스튜디오 모드.",
     ["클립스튜디오", "3D 오브젝트", "의상", "48시간 무료"],
     None),
]
for title, url, summary, tags, deadline in cs:
    print("CS", track(upsert(url, title=title, source="클립스튜디오", category="design",
                            deadline=deadline, summary=summary, tags=tags), url))

# ---------- 4. 포스타입 소재 배포 ----------
ps = [
    ("[무료배포] 자료용 페어틀 (히깨)",
     "https://www.postype.com/@higgea/post/23875895",
     "2026-12-15 공개, 무료 배포. 나나곰 바게트 페어 정리 틀 PSD(11.44MB). 상식선의 사용·개조 가능(출처 삭제, 1인·다인 수정, 재배치 OK) / 재배포·도용 금지.",
     ["포스타입", "PSD", "페어틀", "무료배포"]),
]
for title, url, summary, tags in ps:
    print("PS", track(upsert(url, title=title, source="포스타입", category="design",
                            deadline=None, summary=summary, tags=tags), url))

# ---------- 5. 텀블벅 체험단 신규 + 알림신청 수 갱신 ----------
tb_new = [
    ("[Logly] 녹화 없이 작업을 기억해요 (nickmoong)", "https://tumblbug.com/logly",
     "켜두기만 하면 자동 기록·몰입률 분석까지, 회원가입 없이 내 PC에만 저장되는 작업 트래커. 알림신청 23명."),
]
for title, url, summary in tb_new:
    print("TB", track(upsert(url, title=title, source="텀블벅 체험단", category="trial",
                            deadline=None, summary=summary, tags=["체험단"]), url))

tb_upd = {
    "https://tumblbug.com/eehnus": ("스포츠브라 없이, 레깅스 대신 입는 요가복 (EEHNUS 이엔어스)",
        "브라패드 내장 탑·볼륨 팬츠 요가복. 알림신청 252명."),
    "https://tumblbug.com/henji": ("[7.5CM] 티 안 나는 키높이 스니커즈 (헨지)",
        "7.5cm 키높이 스니커즈. 알림신청 668명."),
    "https://tumblbug.com/hoho_whistle": ("[새해선물] 호(랑이)·호(신용)·호루라기 (봄페니 Bomapny)",
        "호랑이 기운을 담은 새해선물 — 호루라기·거치대·피젯 3in1 키링. 알림신청 105명."),
    "https://tumblbug.com/book_atelier": ("책상 위 작은 제본소, 미니북 책갈피 키트 (묘시 스튜디오)",
        "직접 만드는 미니북 책갈피 키트. 알림신청 122명."),
    "https://tumblbug.com/unggu-diary": ("운세처방전 사주다이어리 (운구기일)",
        "내 성격 풀이와 2027 처방이 든 사주 다이어리, 태블릿·휴대폰·인쇄 겸용. 41% 달성·207,700원·7일 남음."),
    "https://tumblbug.com/oeo": ("수많은 소원이 빚어낸 빛, 자개 소원팔찌 (오에오)",
        "자개로 빚은 소원팔찌. 28% 달성·201,200원·9일 남음."),
    "https://tumblbug.com/pigmenta-studio": ("[그림 프로그램] 구독 없이 평생, Pigmenta (스튜디오 포유)",
        "그림·사진·로고를 하나로 합치는 평생 사용 그림 프로그램. 75% 달성·751,000원·14일 남음. 29,000원부터(50개 한정)."),
}
for url, (title, summary) in tb_upd.items():
    print("TB갱신", track(upsert(url, title=title, source="텀블벅 체험단", category="trial",
                               deadline=None, summary=summary, tags=["체험단"]), url))

# ---------- 6. 천준스토어: 3종 유료 전환 확인 + 상시 카드 갱신 ----------
cj = {
    "https://cheonjun.com/products/cheonjun-store-100": "농구공 (Cheonjun Outline · 클립스튜디오)",
    "https://cheonjun.com/products/cheonjun-store-99": "축구공 (Cheonjun Outline · 클립스튜디오)",
    "https://cheonjun.com/products/cheonjun-store-98": "야구공·야구배트 (Cheonjun Outline · 클립스튜디오)",
}
for url, title in cj.items():
    print("천준", track(upsert(url, title=title, source="천준스토어", category="3d",
                             deadline="2026-12-16T17:15:00+09:00",
                             summary="12/16 17:15 무료 종료 → 유료 전환 확인(무료 목록에서 빠짐, 전환 개수 17개). 클립스튜디오 외곽선 3D 소품. 무료 파일은 downloads/free-assets/cheonjun/에 받아 둠.",
                             tags=["클립스튜디오", "3D 소품", "무료→유료 전환"]), url))

print("천준상시", upsert(
    "https://cheonjun.com/?catalog=free",
    title="천준스토어 무료 3D 소품 · 외곽선 리더기 (무료 카탈로그 18종)",
    summary="무료 탭 18건(2페이지)·전환 개수 17개. 농구공·축구공·야구공은 12/16 17:15 유료로 전환돼 목록에서 빠짐. 무료 상품은 정해진 무료 다운로드 횟수에 도달하면 유료 전환. 로그인 없이 바로 다운로드, 링크 공유만 가능·파일 재배포 금지.",
    source="천준스토어", category="3d", deadline=None, pinned=True))
updated_urls.add("https://cheonjun.com/?catalog=free")

# ---------- 7. 나머지 항목 last_seen 갱신 (마감 지난 기록도 삭제하지 않음) ----------
for it in items:
    if it["url"] in updated_urls:
        continue
    it["last_seen"] = NOW

data["updated"] = NOW
data["items"] = items
with open(PATH, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("총", len(items), "건")
