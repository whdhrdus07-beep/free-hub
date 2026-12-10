import json

path = "data/references.json"
d = json.load(open(path, encoding="utf-8"))
items = d["items"]
have = {i["url"] for i in items}

new = [
    {
        "id": "open-slideshow",
        "name": "open-slideshow — 카드뉴스·틱톡 슬라이드를 코딩 AI가 만들어 주는 MIT 도구",
        "desc": "클로드 코드·코덱스에 붙여 쓰는 플러그인. 한 줄로 주제를 주면 템플릿(팁·실수·전후비교·체크리스트 등 14가지) 고르기, 글쓰기, 사진 찾기, 카드 이미지 만들기, 넘친 글자·가려진 영역 점검까지 진행하고, 같은 슬라이드를 릴스·쇼츠용 MP4로도 뽑아 줘요. 사진마다 라이선스를 기록해 근거 없는 사진은 게시 단계에서 막아 줍니다.",
        "point": "/plugin marketplace add appeeky/open-slideshow → /plugin install open-slideshow@open-slideshow → \"인스타 카드뉴스 만들어 줘: 주제\"",
        "url": "https://github.com/appeeky/open-slideshow",
        "category": "AI·프롬프트",
        "source": "X @1Vil0p 소개 (2026-12-09), GitHub MIT",
        "kind": "link",
        "tags": ["카드뉴스", "캐러셀", "릴스", "쇼츠", "클로드코드", "MIT"],
        "added": "2026-12-10",
    },
    {
        "id": "pomelli-promo-video",
        "name": "포멜리(Pomelli) — 사진 몇 장으로 홍보 영상 만드는 구글 랩스 무료 도구",
        "desc": "구글 랩스의 실험적 AI 마케팅 도구에 2026-12-07 영상 기능 3가지가 붙었어요. 제품 사진 몇 장으로 브랜드 색·폰트가 반영된 세로 홍보 영상, 폰으로 찍은 원본 클립에서 주요 장면만 이어 붙인 하이라이트 릴스, 정지 이미지를 짧게 반복되는 루프 영상으로 바꾸는 기능입니다. 웹사이트 주소만 넣으면 색·폰트를 읽어 브랜드 프로필을 만들어 두고, 결과물은 내려받아 인스타·틱톡·유튜브에 올리는 방식이에요.",
        "point": "영어만 지원 · 18세 이상 · 한국 포함 지원국에서 무료 · gmail 계정이면 사용 가능 · 결과는 실험 단계라 편차 있음",
        "url": "https://blog.google/innovation-and-ai/models-and-research/google-labs/pomelli-features-update/",
        "category": "AI·프롬프트",
        "source": "Google 블로그 (2026-12-07), X @hoyoyoda 정리 (2026-12-09)",
        "kind": "link",
        "tags": ["AI영상", "릴스", "홍보영상", "구글랩스", "무료"],
        "added": "2026-12-10",
    },
]
added = [n for n in new if n["url"] not in have]
items.extend(added)
d["items"] = items
d["updated"] = "2026-12-10T18:16:00+09:00"
json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("added", len(added), "total", len(items))
