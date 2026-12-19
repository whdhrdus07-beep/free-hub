#!/usr/bin/env python3
"""무료정보 허브 크롤러.

여러 출처를 모아 data/items.json 으로 저장하고,
마감이 임박했거나 새로 올라온 항목은 구글 메일 웹훅(Apps Script)으로 알립니다.
"""
import hashlib
import html as htmllib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "items.json"
CONF = Path(__file__).with_name("sources.json")
KST = timezone(timedelta(hours=9))
# 일부 사이트(특히 Cloudflare 등 보안이 걸린 곳)는 "나는 크롤러예요"라고 밝히는 User-Agent를
# 바로 차단해요. 그래서 일반 데스크톱 브라우저와 똑같은 모양의 헤더를 보내요.
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36")
S = requests.Session()
S.headers.update({
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
})


def now():
    return datetime.now(KST)


def clean(s):
    """HTML 태그 제거 + 공백 정리"""
    return " ".join(htmllib.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


def make_item(cat, title, url, source, deadline=None, summary="", image="", tags=None, group=None):
    item = {
        "id": hashlib.sha1(url.encode()).hexdigest()[:12],
        "category": cat,  # game | design | photo | gov | trial
        "title": clean(title),
        "url": url,
        "source": source,
        "deadline": deadline.astimezone(KST).isoformat() if deadline else None,
        "summary": clean(summary)[:200],
        "image": image or "",
        "tags": [t for t in (tags or []) if t],
    }
    if group:  # 한 페이지에서 같이 받는 묶음(예: Creative Fabrica 데일리 기프트 3개)
        item["group"] = group
    return item


def parse_deadline(text):
    """텍스트 안의 날짜 중 마지막 것을 마감일로 봅니다. ('9.1 ~ 9.30' → 9/30). 못 찾으면 None."""
    dates = [
        (int(m[1]), int(m[2]), int(m[3]))
        for m in re.finditer(r"(20\d{2})[.\-/년 ]+(\d{1,2})[.\-/월 ]+(\d{1,2})", text)
    ]
    if not dates:
        n = now()
        for m in re.finditer(r"(?<![\d.])(\d{1,2})[./월 ]\s?(\d{1,2})\s?일?(?![\dA-Za-z])", text):
            mo, d = int(m[1]), int(m[2])
            if 1 <= mo <= 12 and 1 <= d <= 31:
                y = n.year
                try:
                    if datetime(y, mo, d, tzinfo=KST) < n - timedelta(days=200):
                        y += 1  # 연말에 '1월 5일'이 나오면 내년으로
                except ValueError:
                    continue
                dates.append((y, mo, d))
    if not dates:
        return None
    y, mo, d = dates[-1]
    try:
        return datetime(y, mo, d, 23, 59, tzinfo=KST)
    except ValueError:
        return None


def match(text, src):
    t = text.lower()
    inc, exc = src.get("include") or [], src.get("exclude") or []
    return (not inc or any(k.lower() in t for k in inc)) and not any(k.lower() in t for k in exc)


# ───────── 내장 출처 ─────────
def epic():
    """Epic Games 지금 무료인 게임 (공개 엔드포인트)"""
    r = S.get(
        "https://store-site-backend-static.ak.epicgames.com/freeGamesPromotions",
        params={"locale": "ko", "country": "KR", "allowCountries": "KR"},
        timeout=20,
    )
    r.raise_for_status()
    out = []
    for g in r.json()["data"]["Catalog"]["searchStore"]["elements"]:
        offers = (g.get("promotions") or {}).get("promotionalOffers") or []
        if not offers or not offers[0].get("promotionalOffers"):
            continue  # 예고(upcoming)는 제외, 지금 무료인 것만
        if ((g.get("price") or {}).get("totalPrice") or {}).get("discountPrice", 1) != 0:
            continue
        end = offers[0]["promotionalOffers"][0]["endDate"]
        slug = (
            g.get("productSlug")
            or (g.get("offerMappings") or [{}])[0].get("pageSlug")
            or g.get("urlSlug")
        )
        url = f"https://store.epicgames.com/ko/p/{slug}" if slug else "https://store.epicgames.com/ko/free-games"
        img = next(
            (k["url"] for k in g.get("keyImages", []) if k.get("type") in ("Thumbnail", "OfferImageWide")), ""
        )
        out.append(
            make_item(
                "game", g["title"], url, "Epic Games",
                datetime.fromisoformat(end.replace("Z", "+00:00")),
                g.get("description", ""), img, ["Epic", "지금 무료"],
            )
        )
    return out


# ── 게임파워 큐레이션 규칙 (2026-12-17 사용자 요청) ──────────────────────
# "좀 재밋어 보이는거 언어없이 할수잇는거 위주로 띄워줘 재미없어 보이는건 수집x (스토브는 수집)
#  (게임파워안에 에픽게임즈 스토어는 한국지원x) 공포,레이싱,도트"
# 게임파워 API 에는 장르 항목이 없어서 제목·플랫폼·설명에 있는 낱말로 판단해요.
GP_EPIC = ("epic games store", "epic games")   # 에픽게임즈 스토어(모바일 앱 포함)는 한국 미지원 → 제외
GP_JUNK = (
    "dlc", "expansion", "season pass", "battle pass", "in-game item", "in game item",
    "ingame", "coupon", "discount code", "currency", "coin pack", "gem pack", "loot box",
    "booster", "skin pack", "starter pack", "playtest", "closed beta", "beta key",
    "soundtrack", "artbook", "wallpaper pack", "free weekend", "demo",
)  # 게임이 아니라 인게임 아이템·쿠폰·음원이나 알파·베타 모집 같은 것
GP_LANG = (
    "visual novel", "text adventure", "text-based", "interactive fiction",
    "word game", "quiz", "trivia", "typing", "language learning",
)  # 언어를 읽어야 즐길 수 있는 장르
GP_GENRES = [
    ("도트", ("pixel", "pixel-art", "8-bit", "16-bit", "retro", "dot art")),
    ("레이싱", ("racing", "race", "racer", "drift", "rally", "kart")),
    ("공포", ("horror", "survival", "scary", "zombie", "ghost", "haunted", "nightmare",
              "evil", "witch", "creepy", "dark")),
    ("플랫포머", ("platformer", "platform game", "side-scrolling", "sidescroller", "metroidvania")),
    ("액션", ("action", "brawler", "beat 'em up", "shooter", "shmup", "bullet hell",
              "fighting", "hack and slash", "twin-stick")),
    ("리듬", ("rhythm", "music game")),
    ("퍼즐", ("puzzle",)),
    ("아케이드", ("arcade", "roguelike", "rogue-like", "tower defense", "party game", "2d")),
]
GP_STOVE = ("stove",)  # 스토브는 장르와 상관없이 수집해요


def gp_has(text, words):
    """낱말이 단어로 들어 있는지만 봐요('race' 가 'trace' 에 걸리지 않게)."""
    for w in words:
        if re.search(r"(?<![0-9a-z])" + re.escape(w) + r"(?![0-9a-z])", text):
            return True
    return False


def gp_verdict(title, platforms, desc, url=""):
    """게임파워 항목 하나를 수집할지 정해요 → (남길까, 장르 태그, 이유).

    예전 items.json 에 남아 있는 항목도 같은 규칙으로 정리할 때 함께 써요.
    """
    text = " ".join(str(x or "") for x in (title, platforms, desc, url)).lower()
    plat = str(platforms or "").lower()
    if gp_has(text, GP_EPIC):
        return False, [], "에픽게임즈 스토어(한국 미지원)"
    if gp_has(text, GP_JUNK):
        return False, [], "인게임 아이템·쿠폰·행사성"
    if gp_has(text, GP_LANG):
        return False, [], "언어 부담 큰 장르"
    if re.search(r"requires?\s+\d+\s*(arp|points?|tokens?)", text):
        return False, [], "포인트를 모아야 받는 키"
    stove = gp_has(text, GP_STOVE)
    # VR 기기에서만 돌아가는 항목은 휴대폰·PC 로 못 하니 빼요.
    if not stove and "pc" not in plat and re.search(r"(?<![0-9a-z])vr(?![0-9a-z])", plat):
        return False, [], "VR 기기 전용"
    genres = [ko for ko, words in GP_GENRES if gp_has(text, words)]
    if not (stove or genres):
        return False, [], "재밌어 보이는 장르 신호 없음"
    tags = (["스토브"] if stove else []) + genres[:2]
    return True, tags, "OK"


def gamerpower():
    """게임파워 무료 배포 게임 — 2026-12-17 사용자 요청으로 큐레이션해서 모아요.

    "게임파워는 좀 재밋어 보이는거 언어없이 할수잇는거 위주로 띄워줘 재미없어 보이는건 수집x
     (스토브는 수집) (게임파워안에 에픽게임즈 스토어는 한국지원x) 공포,레이싱,도트"
    → 남길지 버릴지는 아래 gp_verdict() 가 정해요.
    """
    r = S.get("https://www.gamerpower.com/api/giveaways", params={"type": "game"}, timeout=20)
    r.raise_for_status()
    out = []
    for g in r.json():
        if g.get("status") != "Active":
            continue
        keep, genre_tags, why = gp_verdict(
            g.get("title", ""), g.get("platforms", ""), g.get("description", ""),
            g.get("open_giveaway_url", ""),
        )
        if not keep:
            print(f"  · 게임파워 제외: {g.get('title', '')[:60]} ({why})")
            continue
        end = g.get("end_date")
        dl = None
        if end and end != "N/A":
            dl = datetime.strptime(end, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        worth = g.get("worth")
        # 카드에는 앞의 두 태그만 보여서, 장르(공포·레이싱·도트)를 먼저 놓고 플랫폼을 뒤에 둬요.
        tags = genre_tags + [p.strip() for p in (g.get("platforms") or "").split(",") if p.strip()][:2]
        if worth and worth != "N/A":
            tags.append(f"정가 {worth}")
        out.append(
            make_item("game", g["title"], g["open_giveaway_url"], "GamePower", dl,
                      g.get("description", ""), g.get("thumbnail", ""), tags)
        )
    return out


def gov24():
    """보조금24(공공서비스 혜택) — 공공데이터포털 API 키 필요 (환경변수 DATA_GO_KR_KEY)"""
    key = os.environ.get("DATA_GO_KR_KEY")
    if not key:
        print("  (DATA_GO_KR_KEY 없음 → 건너뜀)")
        return []
    r = S.get(
        "https://api.odcloud.kr/api/gov24/v3/serviceList",
        params={"page": 1, "perPage": 100, "serviceKey": key},
        timeout=30,
    )
    r.raise_for_status()
    out = []
    for d in r.json().get("data", []):
        title = d.get("서비스명")
        sid = d.get("서비스ID")
        if not title or not sid:
            continue
        url = d.get("상세조회URL") or f"https://www.gov.kr/portal/rcvfvrSvc/dtlEx/{sid}"
        out.append(
            make_item(
                "gov", title, url, d.get("소관기관명") or "보조금24",
                parse_deadline(d.get("신청기한") or ""),
                d.get("서비스목적요약") or d.get("지원내용") or "",
                "", [d.get("지원유형"), d.get("신청기한") if not parse_deadline(d.get("신청기한") or "") else None],
            )
        )
    return out


# ───────── 직접 추가하는 출처 (sources.json 의 custom) ─────────
def crawl_rss(src):
    import feedparser

    feed = feedparser.parse(src["url"], agent=UA)
    out = []
    for e in feed.entries[: src.get("limit", 30)]:
        text = f'{e.get("title", "")} {clean(e.get("summary", ""))}'
        if not match(text, src):
            continue
        out.append(
            make_item(src["category"], e.get("title", ""), e.get("link", ""), src["name"],
                      parse_deadline(text), e.get("summary", ""))
        )
    return [i for i in out if i["url"]]


def crawl_html(src):
    from bs4 import BeautifulSoup

    r = S.get(src["url"], timeout=20)
    r.raise_for_status()
    r.encoding = r.apparent_encoding  # 구청 사이트 등 euc-kr 대비
    soup = BeautifulSoup(r.text, "html.parser")
    out = []
    for row in soup.select(src["item"])[: src.get("limit", 30)]:
        a = row.select_one(src.get("link", "a"))
        if not a or not a.get("href"):
            continue
        t_el = row.select_one(src["title"]) if src.get("title") else a
        title = (t_el or a).get_text(" ", strip=True)
        text = row.get_text(" ", strip=True)
        if not title or not match(text, src):
            continue
        out.append(
            make_item(src["category"], title, urljoin(src["url"], a["href"]), src["name"],
                      parse_deadline(text), text)
        )
    return out


def creativefabrica_deadline():
    """데일리 기프트는 매일 15:00(KST)에 새로 바뀌어요 → 지금 묶음의 마감 시각."""
    n = now()
    due = n.replace(hour=15, minute=0, second=0, microsecond=0)
    if due <= n:
        due += timedelta(days=1)
    return due


def cf_og_image(product_url):
    """크리에이티브 패브리카는 서버 요청을 403 으로 막아서, 상품 사진은 공개 메타 수집 서비스로 가져와요.

    실패하면 빈 글자를 돌려주고, 화면은 제목 첫 글자 카드로 대신 보여줘요.
    """
    try:
        from urllib.parse import quote
        api = ("https://api.microlink.io/?url=" + quote(product_url, safe="")
               + "&data.image.selector=" + quote('meta[property="og:image"]', safe="")
               + "&data.image.attr=content")
        r = S.get(api, timeout=45)
        r.raise_for_status()
        img = ((r.json().get("data") or {}).get("image") or {})
        url = img.get("url") if isinstance(img, dict) else img
        return url if isinstance(url, str) and url.startswith("http") else ""
    except Exception as e:
        print(f"  (CF 상품 사진 못 가져옴: {product_url} — {e})")
        return ""


def creativefabrica_daily():
    """Creative Fabrica 데일리 기프트(폰트/그래픽/크래프트 3개).

    페이지는 Next.js로 서버에서 미리 렌더링돼서 requests만으로도 상품명이 담긴
    JSON 조각(productName)을 그대로 읽을 수 있어요(화니의 '영어 제목 유지' 스크립트와 같은 원리).
    다만 상품 URL/이미지 키 이름은 직접 열어 확인하지 못해 추정으로 짰어요 —
    실행해서 0건이 나오면 daily-gifts 페이지의 <script id="__NEXT_DATA__"> 안쪽을
    Claude에게 보내주면 선택자를 정확히 맞출 수 있어요.
    """
    r = S.get("https://www.creativefabrica.com/daily-gifts", timeout=20)
    r.raise_for_status()
    html = r.text
    names = [m.replace('\\"', '"') for m in re.findall(r'productName\\?":\\?"(.*?)\\?"', html)]
    slugs = re.findall(r'"slug\\?":\\?"(.*?)\\?"', html)
    imgs = re.findall(r'"(?:thumbnail|image|imageUrl)\\?":\\?"(https:[^"\\]+)', html)
    # 3그룹(폰트/그래픽/크래프트) x [받을 선물, 추천1, 추천2] 순서라 0,3,6번째가 실제 선물
    due = creativefabrica_deadline()
    group = "cf-daily-" + due.strftime("%Y-%m-%d")
    out = []
    for i in (0, 3, 6):
        if i >= len(names) or not names[i]:
            continue
        url = f"https://www.creativefabrica.com/product/{slugs[i]}/" if i < len(slugs) else "https://www.creativefabrica.com/daily-gifts"
        img = imgs[i] if i < len(imgs) else ""
        if not img.startswith("http"):
            img = cf_og_image(url)  # 페이지에서 못 뽑았으면 상품 사진을 따로 찾아요
        out.append(make_item("design", names[i], url, "Creative Fabrica", due, "", img,
                             ["데일리 기프트"], group=group))
    return out


def crawl_by_link_pattern(url, pattern, name, category, limit=12, tags=None, deadline=None, page_text=None):
    """목록 페이지에서 특정 모양의 상품 링크만 찾아 제목·이미지를 함께 뽑는 범용 함수.

    exact 클래스 이름 대신 URL 모양(정규식)으로 상품 카드를 찾기 때문에
    사이트가 디자인을 바꿔도 비교적 잘 버텨요. (디자인번들 어댑터와 같은 방식)
    page_text 를 주면 이미 받아 둔 HTML을 다시 요청하지 않고 그대로 써요.
    """
    from bs4 import BeautifulSoup

    r = S.get(url, timeout=20) if page_text is None else None
    html_text = r.text if r is not None else page_text
    if r is not None:
        r.raise_for_status()
        base = r.url
    else:
        base = url
    soup = BeautifulSoup(html_text, "html.parser")
    rx = re.compile(pattern)
    seen, out = set(), []
    for a in soup.select("a[href]"):
        href = urljoin(base, a["href"].split("?")[0])
        if not rx.search(href) or href in seen:
            continue
        seen.add(href)
        box = a.find_parent(["div", "li", "article"]) or a.parent
        img = a.find("img") or (box.find("img") if box else None)
        title = clean(a.get_text(" ")) or (img.get("alt") if img else "") or ""
        if not title or len(title) < 2:
            continue
        src = (img.get("src") or img.get("data-src") or "") if img else ""
        out.append(make_item(category, title, href, name, deadline, "", src, tags))
        if len(out) >= limit:
            break
    return out


def creativemarket_deadline():
    """Creative Market 주간 무료(Drops) 마감 = 다음 월요일 23:59 미국 중부 시간.

    크리에이티브 마켓 공식 안내: 무료 상품은 화요일 0시(중부)부터
    다음 주 월요일 23:59(중부)까지 내려받을 수 있어요.
    """
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("America/Chicago")
    except Exception:  # tzdata 없는 환경이면 12월 기준 고정 -6
        tz = timezone(timedelta(hours=-6))
    n = datetime.now(tz)
    days = (7 - n.weekday()) % 7  # 월요일까지 남은 날 (월요일이면 0)
    due = (n + timedelta(days=days)).replace(hour=23, minute=59, second=59, microsecond=0)
    if due <= n:
        due += timedelta(days=7)
    return due


CREATIVEMARKET_URL = "https://creativemarket.com/free-goods"


def creativemarket_free():
    """Creative Market 이번 주 무료 상품 4개 (free-goods 페이지).

    주의: 이 페이지엔 진짜 무료 4개 말고도 '월간 드롭(Monthly Drop)'이라는
    유료($9.95) 상품들이 같은 모양의 링크(숍이름/숫자-상품명)로 잔뜩 섞여 있어요.
    그래서 URL 모양만으로 고르면 안 되고, 무료 상품을 담는 영역
    (featured-asset = 대표 1개, free-asset-card = 나머지 3개) 안에서만 찾아요.
    무료 기간은 주간이라 마감일을 함께 넣어요.

    2026-12-06 부터 크리에이티브 마켓은 Cloudflare 가 서버 요청을 403 으로 막아서
    (GitHub Actions 에서도 막혀요) 직접 받기가 안 돼요. 그때는 공개 읽기 서비스
    r.jina.ai 가 대신 받아 온 마크다운에서 같은 4개를 찾아요.
    """
    try:
        r = S.get(CREATIVEMARKET_URL, timeout=20)
        r.raise_for_status()
        items = creativemarket_parse(r.text, r.url)
        if items:
            return items
        print("  (크리에이티브 마켓 페이지에서 무료 4개를 못 찾음 → 읽기 프록시로 다시 시도)")
    except Exception as e:
        print(f"  (크리에이티브 마켓 직접 요청 실패: {e} → 읽기 프록시로 다시 시도)")
    return creativemarket_from_reader()


def creativemarket_parse(html_text, base_url):
    """free-goods 페이지 HTML 에서 무료 상품 4개를 꺼내요."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html_text, "html.parser")
    due = creativemarket_deadline()
    rx = re.compile(r"creativemarket\.com/[^/]+/\d+-")
    seen, out = set(), []
    for box in soup.select(".featured-asset, .free-asset-card"):
        a = next((a for a in box.select("a[href]") if rx.search(urljoin(base_url, a["href"]))), None)
        if not a:
            continue
        href = urljoin(base_url, a["href"])
        if href in seen:
            continue
        seen.add(href)
        h = box.select_one(".featured-asset__product-name, .free-asset-card__product-title")
        if h is None:
            h = box.select_one("h3, [class*='product-title'], [class*='featured-asset__title']")
        title = clean(h.get_text(" ")) if h else clean(a.get_text(" "))
        shop = box.select_one("[class*='shop-name']")
        if shop:  # 대표 상품 제목 뒤에 붙는 숍 이름은 제목에서 빼요
            s = clean(shop.get_text(" "))
            if s and title.endswith(" by " + s):
                title = title[: -len(" by " + s)].strip()
        img = box.find("img")
        src = (img.get("src") or img.get("data-src") or "") if img else ""
        if not title:
            continue
        out.append(make_item("design", title, href, "Creative Market", due, "", src, ["이번 주 무료"]))
    return out[:4]


def creativemarket_from_reader():
    """Cloudflare 403 우회로: r.jina.ai 가 대신 받아 온 마크다운에서 무료 4개를 꺼내요.

    마크다운은 이렇게 생겼어요.
      #### This week's free assets —
      ![Image 52](https://tint.creativemarket.com/...)
      [Beads & Sequins for Procreate ![Image 53: Hanna Inaiáh](아바타)](https://creativemarket.com/hannainaiah/92435178-...)
    '이번 달 드롭'(유료)이 시작되는 지점에서 자르고, 그 앞의 상품 링크만 봐요.
    이미지는 링크 바로 앞에 있는 tint.creativemarket.com 썸네일을 써요.
    """
    r = S.get("https://r.jina.ai/" + CREATIVEMARKET_URL, timeout=60)
    r.raise_for_status()
    md = r.text
    start = md.find("This week's free assets")
    start = 0 if start < 0 else start
    end = len(md)
    for mark in ("This month's drop", "Unlock the full Drop"):
        i = md.find(mark, start)
        if i > 0:
            end = min(end, i)
    body = md[start:end]
    link_rx = re.compile(
        r"\[((?:[^\[\]]|!\[[^\]]*\]\([^)]*\))*)\]"
        r"\((https://creativemarket\.com/[^/]+/\d+-[^)\s]+)\)"
    )
    img_rx = re.compile(r"!\[[^\]]*\]\((https://tint\.creativemarket\.com/[^)]+)\)")
    due = creativemarket_deadline()
    seen, out = set(), []
    for m in link_rx.finditer(body):
        label, href = m.group(1), m.group(2).split("?")[0]
        if href in seen:
            continue
        seen.add(href)
        alt = re.search(r"!\[[^\]]*?:\s*([^\]]+)\]\([^)]*\)", label)
        shop = clean(alt.group(1)) if alt else ""
        title = clean(re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", label))
        title = re.sub(r"\s*Download( for free)?\s*$", "", title).strip()
        if shop and title.endswith(shop):  # 링크 안에 붙은 숍 이름은 제목에서 빼요
            title = title[: -len(shop)].strip()
        if not title:
            continue
        imgs = img_rx.findall(body[: m.start()])
        out.append(make_item("design", title, href, "Creative Market", due, "",
                             imgs[-1] if imgs else "", ["이번 주 무료"]))
        if len(out) >= 4:
            break
    if not out:
        raise RuntimeError("읽기 프록시에서도 크리에이티브 마켓 무료 4개를 찾지 못했어요")
    return out


def codester_free():
    """코드이스터 무료 코드/템플릿 (Free 카테고리 목록).

    페이지 위쪽 카운트다운의 data-due(주간 무료 종료 시각)를 마감일로 넣어요.
    예: data-due="2026-12-07T00:00:00" → 12/7 00:00(KST) 마감.
    """
    url = "https://www.codester.com/free/"
    r = S.get(url, timeout=20)
    r.raise_for_status()
    due = None
    m = re.search(r'data-due="([^"]+)"', r.text)
    if m:
        try:
            due = datetime.fromisoformat(m.group(1))
            if due.tzinfo is None:
                due = due.replace(tzinfo=KST)
        except ValueError:
            due = None
    return crawl_by_link_pattern(
        url, r"codester\.com/items/\d+",
        "Codester", "design", limit=12, tags=["무료"],
        deadline=due, page_text=r.text,
    )


def tumblbug_pre_experience():
    """텀블벅 '프리체험단' 컬렉션 페이지에 올라온 프로젝트들"""
    return crawl_by_link_pattern(
        "https://tumblbug.com/collections/pre-experience2024", r"tumblbug\.com/projects/[^/?#]+/?$",
        "텀블벅 체험단", "trial", limit=16, tags=["체험단"],
    )


def designbundles_weekly():
    """디자인번들 '이번 주 무료' 4개 (화니의 자동다운로드 스크립트와 같은 목록 페이지)."""
    from bs4 import BeautifulSoup

    weekly_re = re.compile(r"(free-font-of-the-week|free-design-of-the-week)")
    r = S.get("https://designbundles.net/free-design-resources", timeout=20)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    seen, out = set(), []
    for a in soup.select("a[href]"):
        href = urljoin(r.url, a["href"])
        if not weekly_re.search(href) or href in seen:
            continue
        seen.add(href)
        box = a.find_parent(["div", "li", "article"]) or a.parent
        img = a.find("img") or (box.find("img") if box else None)
        title = clean(a.get_text(" ")) or (img.get("alt") if img else "") or ""
        title = re.sub(r"\s*[-–|]\s*free (font|design)s? of (the )?week\s*$", "", title, flags=re.I).strip()
        if not title:
            continue
        out.append(make_item("design", title, href, "디자인번들", None, "",
                             img.get("src") or img.get("data-src") or "" if img else "", ["이번 주 무료"]))
        if len(out) >= 4:
            break
    return out


# 2026-12-07 사용자 요청: 에픽게임즈 Fab 의 기간한정 무료(Limited-Time Free) 에셋도 모아요.
# Fab 은 상품 상세가 아니라 페이지에 박혀 있는 JSON(prefetch)으로 목록을 내려줘서
# requests 만으로도 제목·링크·썸네일·정가·할인 종료일을 그대로 읽을 수 있어요.
FAB_URL = "https://www.fab.com/limited-time-free"
FAB_TYPE_KO = {
    "3d-model": "3D 모델", "tool-and-plugin": "툴·플러그인", "game-template": "게임 템플릿",
    "audio": "사운드", "vfx": "VFX", "material": "머티리얼", "decal": "데칼",
    "brush": "브러시", "ui": "UI", "sprites-and-flipbooks": "스프라이트",
    "tutorials-examples": "튜토리얼", "character": "캐릭터", "environment": "환경",
}
FAB_MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june",
     "july", "august", "september", "october", "november", "december"], 1)}


def fab_deadline(text):
    """'Limited-Time Free (Until December 15 at 9:59 AM ET' → 한국 시간 마감일.

    Fab 은 미국 동부 시각으로 알려주니 그 시간대 그대로 만들어 두고, 저장할 때 KST 로 바꿔요.
    """
    m = re.search(r"Until\s+([A-Za-z]+)\s+(\d{1,2})\s+at\s+(\d{1,2}):(\d{2})\s*(AM|PM)\s*ET", text or "", re.I)
    if not m:
        return None
    mon = FAB_MONTHS.get(m.group(1).lower())
    if not mon:
        return None
    hour = int(m.group(3)) % 12 + (12 if m.group(5).upper() == "PM" else 0)
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("America/New_York")
    except Exception:  # tzdata 없는 환경이면 12월 기준 동부 표준시(-5)
        tz = timezone(timedelta(hours=-5))
    n = now()
    for year in (n.year, n.year + 1):
        try:
            due = datetime(year, mon, int(m.group(2)), hour, int(m.group(4)), tzinfo=tz)
        except ValueError:
            return None
        if due > n - timedelta(days=20):
            return due
    return None


def fab_items_from_json(html_text):
    """페이지에 박혀 있는 prefetch JSON 에서 기간한정 무료 목록을 꺼내요."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html_text, "html.parser")
    tag = soup.find("script", id="js-json-data-prefetched-data")
    if tag is None or not tag.string:
        return []
    try:
        data = json.loads(tag.string)
    except Exception:
        return []
    blade = (data or {}).get("/i/blades/free_content_blade") or {}
    tiles = blade.get("tiles") or []
    if not tiles:
        return []
    due = fab_deadline(blade.get("title") or "")
    out = []
    for tile in tiles:
        L = (tile or {}).get("listing") or {}
        uid, title = L.get("uid"), clean(L.get("title") or "")
        if not uid or not title:
            continue
        tier = ((L.get("licenses") or [{}])[0] or {}).get("priceTier") or {}
        dl = due
        iso = tier.get("discountEndDate")
        if iso:
            try:
                dl = datetime.fromisoformat(iso.replace("Z", "+00:00"))
            except ValueError:
                pass
        seller = ((L.get("user") or {}).get("sellerName") or "").strip()
        typ = (L.get("listingType") or L.get("productType") or "").strip()
        tags = ["기간한정 무료"]
        if typ:
            tags.append(FAB_TYPE_KO.get(typ, typ))
        low = tier.get("lowestPriorPrice")
        if isinstance(low, (int, float)) and low > 0:
            tags.append(f"원래 ${low:.2f}")
        image = ""
        for thumb in L.get("thumbnails") or []:
            imgs = thumb.get("images") or []
            pick = next((i for i in imgs if i.get("width") == 640), None) or (imgs[-1] if imgs else None)
            if pick and pick.get("url"):
                image = pick["url"]
                break
        out.append(make_item(
            "3d", title, f"https://www.fab.com/listings/{uid}", "Fab (Epic Games)", dl,
            " · ".join(x for x in (seller, tags[1] if len(tags) > 1 else "") if x), image, tags,
        ))
    return out


def fab_items_from_cards(html_text):
    """prefetch JSON 이 빠졌을 때를 위한 두 번째 길: 화면 카드에서 제목·링크·썸네일만 읽어요."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html_text, "html.parser")
    hd = next((t for t in soup.find_all(["h1", "h2"])
               if "Limited-Time Free" in t.get_text(" ", strip=True)), None)
    due = fab_deadline(hd.get_text(" ", strip=True)) if hd else None
    out, seen = [], set()
    for a in soup.select('a[href^="/listings/"]'):
        href = a["href"].split("?")[0]
        url = urljoin("https://www.fab.com", href)
        title = clean(a.get_text(" "))
        if not title or url in seen:
            continue
        seen.add(url)
        box = a.find_parent("div", class_="nTa5u2sc") or a.parent
        img = box.find("img") if box else None
        seller = ""
        if box:
            s = box.select_one('a[href^="/sellers/"]')
            seller = clean(s.get_text(" ")) if s else ""
        out.append(make_item("3d", title, url, "Fab (Epic Games)", due, seller, "", ["기간한정 무료"]))
        out[-1]["image"] = (img.get("src") or img.get("data-src") or "") if img else ""
    return out


def fab_items_from_reader():
    """Cloudflare 등으로 직접 요청이 막히면 r.jina.ai 가 받아 온 마크다운에서 꺼내요."""
    r = S.get("https://r.jina.ai/" + FAB_URL, timeout=60)
    r.raise_for_status()
    md = r.text
    due = fab_deadline(md)
    link_rx = re.compile(r"\[([^\[\]]{2,200})\]\((https://www\.fab\.com/listings/[0-9a-f-]+)\)")
    img_rx = re.compile(r"!\[[^\]]*\]\((https://media\.fab\.com/[^)\s]+)\)")
    price_rx = re.compile(r"~~\$([0-9.]+)~~")
    out, seen = [], set()
    for m in link_rx.finditer(md):
        title, url = clean(m.group(1)), m.group(2)
        if not title or url in seen:
            continue
        seen.add(url)
        nxt = link_rx.search(md, m.end())
        block = md[m.end(): nxt.start() if nxt else len(md)]
        imgs = img_rx.findall(block)
        prices = price_rx.findall(block)
        tags = ["기간한정 무료"] + ([f"원래 ${prices[0]}"] if prices else [])
        item = make_item("3d", title, url, "Fab (Epic Games)", due, "", imgs[0] if imgs else "", tags)
        out.append(item)
    return out


def fab_limited_free():
    """에픽게임즈 Fab 기간한정 무료 (상품 2~3개, 기간은 보통 매달 초~15일).

    한 출처가 막혀도 다른 출처와 기존 Fab 항목은 merge() 가 그대로 살려두니,
    여기서 실패해도 data/items.json 의 Fab 항목이 지워지지는 않아요.
    """
    try:
        r = S.get(FAB_URL, timeout=25)
        r.raise_for_status()
        items = fab_items_from_json(r.text) or fab_items_from_cards(r.text)
        if items:
            return items
        print("  (Fab 페이지에서 무료 항목을 못 찾음 → 읽기 프록시로 다시 시도)")
    except Exception as e:
        print(f"  (Fab 직접 요청 실패: {e} → 읽기 프록시로 다시 시도)")
    return fab_items_from_reader()


# 2026-12-06 사용자 요청으로 크리에이티브 마켓(Creative Market) 주간 무료 4개를 다시 수집해요.
# 다시 빼야 하면 아래 BUILTIN 에서 "creativemarket" 을 지우고, BANNED_SOURCES 에 "creative market",
# BANNED_HOSTS 에 "creativemarket.com" 을 넣으면 돼요.
BUILTIN = {"epic": epic, "gamerpower": gamerpower, "gov24": gov24,
           "creativefabrica": creativefabrica_daily, "designbundles": designbundles_weekly,
           "codester": codester_free, "creativemarket": creativemarket_free,
           "fab": fab_limited_free, "tumblbug": tumblbug_pre_experience}
CUSTOM = {"rss": crawl_rss, "html": crawl_html}


# ───────── 병합 · 알림 ─────────
def load_old():
    if OUT.exists():
        try:
            return {i["id"]: i for i in json.loads(OUT.read_text("utf-8"))["items"]}
        except Exception:
            pass
    return {}


# 화니의 허브(index.html)에서 빼는 출처. 예전 목록이나 다른 경로로 들어온 항목도 여기서 걸러져요.
# 2026-12-19 사용자 요청: 화니의 허브 = 정기적으로 무료를 뿌리는 사이트만, 포스타입·텀블벅·클립스튜디오처럼
# 반짝 하는 일회성은 한정무료 아카이브(시트·archive.html)에만 둬요. 크롤러가 다시 items.json에 넣지 않게 여기서도 거름.
BANNED_SOURCES = {"포스타입", "텀블벅", "텀블벅 체험단", "클립스튜디오", "돈드로우", "개인 블로그"}
BANNED_HOSTS = {"postype.com", "tumblbug.com", "assets.clip-studio.com", "dontdraw.com", "ddidddo.com"}


def is_banned(it):
    src = str(it.get("source", "")).strip().lower()
    url = str(it.get("url", "")).lower()
    return src in BANNED_SOURCES or any(h in url for h in BANNED_HOSTS)


def merge(old, fresh, t):
    for id_, it in fresh.items():
        if is_banned(it):
            continue
        prev = old.get(id_, {})
        it["first_seen"] = prev.get("first_seen", t)
        # 2026-12-19: 화니의 허브가 최근 48시간 안에 새로 올라온 항목(카드 빛남·NEW)을 판별할 수 있게
        # 새 항목이 처음 들어온 시각을 addedAt 으로도 남겨요. 이미 있던 항목은 원래 addedAt(없으면 first_seen)을 지켜요.
        it["addedAt"] = prev.get("addedAt") or prev.get("first_seen") or t
        it["last_seen"] = t
        it["notified"] = prev.get("notified", False)
        old[id_] = {**prev, **it}
    keep = []
    for it in old.values():
        if is_banned(it):
            continue  # 거르는 출처로 정한 항목은 예전 목록에 남아 있어도 걷어내요
        if not it.get("addedAt") and it.get("first_seen"):
            it["addedAt"] = it["first_seen"]  # 예전 데이터에도 addedAt 을 채워 둬요
        # 2026-12-17: 게임파워 큐레이션 규칙(에픽 제외·잡화 제외·장르 위주)에 안 맞는 예전 항목도 걷어내요.
        if str(it.get("source", "")).strip() == "GamePower":
            keep_ok, _, _ = gp_verdict(it.get("title", ""), " ".join(it.get("tags") or []),
                                       it.get("summary", ""), it.get("url", ""))
            if not keep_ok:
                continue
        dl = datetime.fromisoformat(it["deadline"]) if it.get("deadline") else None
        if it.get("pinned"):
            # 2026-12-12 사용자 요청: 마감이 있는 pinned 항목은 마감되면 정리해요(상시 항목은 deadline 이 없어요).
            if dl and dl < now():
                continue
            keep.append(it)  # 손으로 넣은 상시 항목은 크롤러가 지우지 않아요
            continue
        # 2026-12-12 사용자 요청: 마감이 지난 항목은 화면 어느 탭에도 안 보이게 해요(index.html 의 expired()).
        # 화면은 items.json 을 먼저 읽고 탭 피드(HUB_URL)는 없는 id 만 더해요. 그래서 마감된 항목을 바로 지우면
        # 같은 id 가 탭 피드에서 마감 없는(상시) 항목으로 되살아나요. 마감 뒤 14일은 데이터에 남겨 두고
        # (화면에서는 안 보여요) 탭 피드 쪽 사본을 가로채게 하고, 그 뒤에 데이터에서도 정리해요.
        if dl and dl < now() - timedelta(days=14):
            continue
        if not dl and datetime.fromisoformat(it["last_seen"]) < now() - timedelta(days=14):
            continue  # 2주간 안 보인 상시 항목 정리
        keep.append(it)
    far = datetime.max.replace(tzinfo=KST)
    keep.sort(key=lambda i: datetime.fromisoformat(i["deadline"]) if i.get("deadline") else far)
    return keep


def pick_notify(items, conf, t, allow_new=True):
    n = conf.get("notify", {})
    soon = now() + timedelta(days=n.get("within_days", 3))
    out = []
    for it in items:
        if it.get("notified"):
            continue
        dl = datetime.fromisoformat(it["deadline"]) if it.get("deadline") else None
        is_new = allow_new and it["first_seen"] == t and it["category"] in n.get("new_categories", [])
        if (dl and dl <= soon) or is_new:
            out.append(it)
    return out[: n.get("max_items", 30)]


def send_webhook(items):
    url, secret = os.environ.get("WEBHOOK_URL"), os.environ.get("WEBHOOK_SECRET")
    if not (url and secret and items):
        return False
    r = S.post(url, json={"secret": secret, "items": items}, timeout=30)
    return r.ok and r.text.strip() == "ok"


def main():
    conf = json.loads(CONF.read_text("utf-8"))
    tasks = [(n, BUILTIN[n]) for n in conf.get("builtin", [])]
    for s in conf.get("custom", []):
        if s.get("enabled") and s.get("url"):
            tasks.append((s["name"], lambda s=s: CUSTOM[s["type"]](s)))

    fresh = {}
    for name, fn in tasks:
        try:
            items = fn()
            print(f"✓ {name}: {len(items)}건")
        except Exception as e:  # 한 출처가 죽어도 나머지는 계속
            print(f"✗ {name}: {e}", file=sys.stderr)
            continue
        for it in items:
            fresh[it["id"]] = it

    t = now().isoformat()
    old = load_old()
    first_run = not old  # 첫 실행에서 수십 건이 한꺼번에 메일로 가지 않게
    keep = merge(old, fresh, t)

    # 마감이 지난 항목은 화면에서도 안 보이니 알림에서도 빼요
    live = [i for i in keep if not (i.get("deadline") and datetime.fromisoformat(i["deadline"]) < now())]
    targets = pick_notify(live, conf, t, allow_new=not first_run)
    if send_webhook(targets):
        ids = {i["id"] for i in targets}
        for it in keep:
            if it["id"] in ids:
                it["notified"] = True
        print(f"✉ 알림 {len(targets)}건 전송")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"updated": t, "items": keep}, ensure_ascii=False, indent=1), "utf-8")
    print(f"저장: {len(keep)}건 → {OUT}")


if __name__ == "__main__":
    main()
