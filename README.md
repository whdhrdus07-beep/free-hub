# 화니의 허브 — 정기 무료 사이트

무료 정보를 한 페이지에 모아 보는 개인용 웹사이트예요.

- **화니의 허브 (`index.html`)**: 매일·매주·매월 정기적으로 무료를 뿌리는 사이트와 상시 고정 소스만 모아요. 사이트 디렉터리는 `data/items.json`의 `kind: "site"`·`cadence`(매일·매주·격주·매월·수시·상시) 항목이고, 아래 피드에는 그 사이트들의 현재 무료 항목만 보여요.
- **새 항목 빛남·NEW**: 피드 항목의 `addedAt`(없으면 `first_seen`)이 최근 48시간 안이면 '새 항목'으로 보고, 그 사이트의 디렉터리 카드가 빛나며 `✨ NEW N건` 배지가 붙어 맨 위로 모여요. 아래 카드 영역에는 에픽게임즈처럼 사이트별 새 항목 카드가 먼저 뜨고(NEW를 누르면 그 사이트만 필터해 스크롤), 확인함으로 옮기면 빛남이 풀려요. 크롤러는 새 항목이 처음 들어온 시각을 `addedAt`으로 남겨요(`crawler/crawl.py`의 `merge`).
- **Creative Fabrica 하루 1회 최우선**: 오늘(Asia/Seoul 날짜) 아직 안 열었으면 Creative Fabrica Daily Gifts 카드가 디렉터리 맨 앞에서 빛나고 아래 카드 영역 맨 위에도 `🎁 지금 확인하기` 배너가 떠요. 열면 `localStorage`의 `fih.cf_visited_YYYY-MM-DD`에 기록되고 `✅ 오늘 확인 완료`로 바뀌며, 날짜가 바뀌면 다시 유도해요 (`fih.` 접두사라 패밀리 동기화에도 포함).
- **한정무료 아카이브 (`archive.html`)**: 포스타입·텀블벅·클립스튜디오처럼 반짝 하고 사라지는 일회성 한정무료만 시트에서 읽어 보여 줘요. 정기 소스 행(Creative Market·Fab·Envato·혜주디자인 등)과 체험단 모집은 화면에서 걸러 화니의 허브로 안내해요.
- **Creative Fabrica**: 사용자가 지정한 `https://www.creativefabrica.com/daily-gifts/` 한 링크(사이트 카드)로만 둬요. 개별 데일리 기프트 상품 카드는 두지 않아요.

```
[GitHub Actions, 6시간마다]  crawler/crawl.py ──> data/items.json ─┐
  (Epic, GamePower, Codester, Creative Market, 텀블벅, 보조금24)                       ├──> index.html (GitHub Pages)
[내 브라우저, 페이지 열 때]  userscripts/*.user.js ──> Apps Script ─┘
  (Creative Fabrica, 디자인번들)                      (hub.gs, 저장·내보내기)
                                       └─ 임박·신규 항목 ──> 내 Gmail
```

Creative Fabrica·디자인번들은 GitHub 서버의 요청을 403으로 막아서, 내 브라우저에서 도는 탬퍼몽키 스크립트가 찾은 항목을 Apps Script로 직접 보내요.

크리에이티브 마켓(Creative Market) 주간 무료 4개도 함께 모아요 (`crawler/crawl.py` 의 `creativemarket_free`, `crawler/sources.json` 의 `creativemarket`). Cloudflare 가 서버 요청을 403 으로 막아서, 막히면 공개 읽기 서비스 r.jina.ai 가 대신 받아 온 페이지에서 같은 4개를 찾아요. 다시 빼고 싶으면 `crawl.py` 의 `BANNED_SOURCES`·`BANNED_HOSTS` 와 `index.html` 의 같은 이름 목록에 각각 `creative market`, `creativemarket.com` 을 넣으면 돼요.

## 설정 순서

1. **Apps Script**: `apps_script/hub.gs` 내용으로 통째로 교체 → 스크립트 속성 `SECRET` 설정 → 웹 앱으로 배포(액세스: 모든 사용자) → `…/exec` 주소 복사
2. **탬퍼몽키 스크립트 3개**(`userscripts/`): 설치하고 각 파일 위쪽의 `HUB_URL`, `HUB_SECRET` 채우기
3. **index.html**: `HUB_URL`에 같은 주소 넣고 저장소에 업로드
4. `crawler/crawl.py`, `crawler/sources.json`도 저장소에 업로드
5. Creative Fabrica / 디자인번들 목록을 브라우저로 한 번씩 열기 → 화면 왼쪽 아래에 "📤 허브로 N개 전송 완료"가 뜨면 성공

## 한정무료 아카이브 (archive.html)

한정무료 리소스 아카이브 구글 시트(`1iEG9fWRiv1Uc3Vv2Gaxqb0ZbTVnFoU6b20ze62sWdGk`)를 읽어서 미확인 항목만 보여 주고, 확인한 항목은 시트 H열(확인여부)에 바로 적어 두는 페이지예요.

```
[브라우저] archive.html ──fetch GET──> Apps Script doGet (apps_script/archive.gs) ──> 시트1!A2:H
                       └──fetch POST─> doPost (markChecked) ──> 시트1!H(확인여부)
```

1. 시트에서 확장 프로그램 > Apps Script를 열고 `apps_script/archive.gs` 내용을 붙여 넣은 뒤 저장해요.
2. 배포 > 새 배포 > 웹 앱, 실행 계정은 나, 액세스는 모든 사용자로 배포하고 주소(`.../exec`)를 복사해요.
3. `https://whdhrdus07-beep.github.io/free-hub/archive.html` 을 열고 오른쪽 위 시트 연결에 주소를 붙여 넣으면 끝이에요. 주소는 그 브라우저 localStorage에만 저장돼요.

자주 쓰는 기능: 카테고리 칩과 검색, 미확인/아카이브/전체 탭, 항목 체크 후 일괄 열기(팝업 차단 안내 포함)와 일괄 확인, 링크 복사.

## 레퍼런스 (references.html)

디자이너용 레퍼런스 사이트·팁을 모아 두는 탭이에요. 데이터는 `data/references.json` 한 파일에서 관리해요.

```
[브라우저] references.html ──fetch GET──> data/references.json ──> 카드로 표시
```

유튜브·스레드·인스타에서 좋은 링크를 보면 `data/references.json` 의 `items` 배열에 항목 하나를 추가하고 커밋하면 바로 화면에 떠요.

```json
{
  "id": "my-link",
  "name": "사이트 이름",
  "desc": "한 줄 핵심 용도/특징",
  "url": "https://example.com/",
  "category": "이미지·무드보드",
  "source": "YouTube · 채널명",
  "tags": ["태그1", "태그2"],
  "added": "2026-12-03"
}
```

- 카테고리는 `AI·프롬프트`, `디자인 팁`, `이미지·무드보드`, `UI·웹`, `국내 아카이브` 를 쓰고 있어요. 새 카테고리를 넣으면 필터 칩이 자동으로 생겨요.
- `"prompt"` 필드에 텍스트를 넣으면 카드에 `프롬프트 복사` 버튼과 `내용 미리보기`가 붙어요.
- 카드를 누르면 크게 보기 모달이 열려요. 모달에서 제목·이미지·설명·태그·프롬프트 전문을 한 번에 보고 `프롬프트 복사`·`링크 복사`·`원본 열기`·저장(★)까지 할 수 있어요. 닫기는 `×`, 배경 클릭, `Esc` 모두 돼요.
- 모달 큰 이미지는 `"image"`(주소 한 개) 또는 `"images"`(주소 배열)에 넣으면 그걸 쓰고, 없으면 유튜브 영상 썸네일을 자동으로 가져와요. 이미지가 없으면 그냥 글만 크게 보여요.
- 팁 항목은 `"kind": "tip"` 을 넣으면 버튼이 `쇼츠 보기` 로 바뀌어요. 유튜브 링크는 자동으로 `영상 보기` 가 돼요.
- 영상에서 알게 된 사이트는 `"video"` 에 쇼츠 주소를 넣으면 출처 옆에 `쇼츠 보기` 링크가 붙어요.
- 즐겨찾기(★)와 선택은 브라우저 localStorage 에만 저장돼요.

## 알아둘 점

- 탬퍼몽키가 보낸 항목은 일정 기간 안 보내면 대시보드에서 사라져요 (Creative Fabrica 2일, 디자인번들 10일).
- 크롤링 전에 각 사이트의 이용약관과 robots.txt를 확인하세요.
- index.html의 저장(★)과 확인 표시는 브라우저 localStorage에만 저장돼요. archive.html의 확인 상태는 시트 H열에 저장돼요.
- GitHub 쪽 출처 추가는 `crawler/sources.json`에서 해요 (rss / html).
