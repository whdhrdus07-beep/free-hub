"""Pngtree 5건 + 셀수스 협동조합 5건에 작은 대표 썸네일(assets/thumbs/*.svg)을 붙여요.
한 줄 카드(list-one)가 글자만 나오지 않고 카테고리를 한눈에 알아보게 하려는 작업.
URL 기준이라 다시 돌려도 같은 값으로 맞춰집니다."""
import json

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

path = "data/items.json"
d = json.load(open(path, encoding="utf-8"))
n = 0
for it in d["items"]:
    img = THUMBS.get(it["url"])
    if img and it.get("image") != img:
        it["image"] = img
        n += 1
json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(path, "a", encoding="utf-8").write("\n")
print("thumbnails set:", n, "/ total items", len(d["items"]))
