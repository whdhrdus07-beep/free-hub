# 무료 정보 허브

무료 정보를 한 페이지에 모아 보는 개인용 웹사이트예요.

```
[GitHub Actions, 6시간마다]  crawler/crawl.py ──> data/items.json ─┐
  (Epic, GamePower, Codester, 텀블벅, 보조금24)                       ├──> index.html (GitHub Pages)
[내 브라우저, 페이지 열 때]  userscripts/*.user.js ──> Apps Script ─┘
  (Creative Fabrica, 디자인번들, Creative Market)     (hub.gs, 저장·내보내기)
                                       └─ 임박·신규 항목 ──> 내 Gmail
```

Creative Fabrica·디자인번들·Creative Market은 GitHub 서버의 요청을 403으로 막아서, 내 브라우저에서 도는 탬퍼몽키 스크립트가 찾은 항목을 Apps Script로 직접 보내요.

## 설정 순서

1. **Apps Script**: `apps_script/hub.gs` 내용으로 통째로 교체 → 스크립트 속성 `SECRET` 설정 → 웹 앱으로 배포(액세스: 모든 사용자) → `…/exec` 주소 복사
2. **탬퍼몽키 스크립트 3개**(`userscripts/`): 설치하고 각 파일 위쪽의 `HUB_URL`, `HUB_SECRET` 채우기
3. **index.html**: `HUB_URL`에 같은 주소 넣고 저장소에 업로드
4. `crawler/crawl.py`, `crawler/sources.json`도 저장소에 업로드
5. Creative Fabrica / 디자인번들 목록 / Creative Market 무료 페이지를 브라우저로 한 번씩 열기 → 화면 왼쪽 아래에 "📤 허브로 N개 전송 완료"가 뜨면 성공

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

## 알아둘 점

- 탬퍼몽키가 보낸 항목은 일정 기간 안 보내면 대시보드에서 사라져요 (Creative Fabrica 2일, 디자인번들·Creative Market 10일).
- 크롤링 전에 각 사이트의 이용약관과 robots.txt를 확인하세요.
- index.html의 저장(★)과 확인 표시는 브라우저 localStorage에만 저장돼요. archive.html의 확인 상태는 시트 H열에 저장돼요.
- GitHub 쪽 출처 추가는 `crawler/sources.json`에서 해요 (rss / html).
