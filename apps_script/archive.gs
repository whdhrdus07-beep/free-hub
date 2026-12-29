/**
 * 한정무료 리소스 아카이브 - Apps Script 웹 앱
 *
 * free-hub 저장소의 archive.html 이 이 스크립트를 읽고(GET), 확인 상태를 씁니다(POST).
 *
 * 준비
 * 1. 시트(한정무료 리소스 아카이브)에서 확장 프로그램 > Apps Script 를 엽니다.
 * 2. 이 파일 내용을 그대로 붙여 넣고 저장합니다.
 * 3. 배포 > 새 배포 > 유형: 웹 앱
 *    - 설명: archive
 *    - 다음 사용자 인증 정보로 실행: 나
 *    - 액세스 권한이 있는 사용자: 모든 사용자
 * 4. 나온 웹 앱 주소(.../exec)를 archive.html 의 시트 연결 창에 붙여 넣습니다.
 *
 * 시트 구조 (시트1)
 *   A 발견일 | B 카테고리 | C 리소스명 | D 라이선스 · 조건 | E 파일/형태 | F 링크 | G 비고 | H 확인여부
 *   H 열은 이 스크립트가 "확인" 또는 빈 값으로 씁니다.
 *
 * 레퍼런스 제보 (references.html)
 *   같은 시트의 "레퍼런스_대기" 탭을 씁니다. 탭이 없으면 이 스크립트가 자동으로 만들고
 *   머리글 [등록일시, URL, 메모, 카테고리 힌트, 상태] 를 넣습니다.
 *   URL 만, 메모(한마디) 만, 또는 둘 다 있어도 저장돼요.
 *   GET  ?mode=refs            → 대기 목록
 *   POST { action: "addRef", url, memo, category }
 *   POST { action: "deleteRef", row }        → 한 줄 지우기
 *   POST { action: "markRefDone", row }      → 상태를 "반영완료" 로
 */

var SHEET_ID = '1iEG9fWRiv1Uc3Vv2Gaxqb0ZbTVnFoU6b20ze62sWdGk';
var SHEET_NAME = '시트1';
var HEADER_ROWS = 1;      // 1행은 머리글
var CHECK_COL = 8;        // H열
var CHECK_MARK = '확인';
var COLUMNS = 8;          // A:H

// ── 레퍼런스 제보용 탭 ──
var REF_SHEET = '레퍼런스_대기';
var REF_COLUMNS = 5;                       // A:E
var REF_HEADER = ['등록일시', 'URL', '메모', '카테고리 힌트', '상태'];
var REF_WAIT = '대기';
var REF_DONE = '반영완료';

/*  ▼▼▼  여기에만 비밀코드(핀번호)를 넣으면 됩니다  ▼▼▼
 *  아래 따옴표 안의 '여기에_원하는_핀번호' 를 지우고 원하는 숫자·글자로 바꾸세요. 예: '4821'
 *  이 칸이 그대로면 레퍼런스 제보 기능은 열리지 않아요 (pin_not_set).
 *  바꾼 뒤에는 꼭 배포 > 배포 관리 > 수정 > 버전: 새 버전 으로 다시 배포해 주세요.
 *  (같은 배포를 수정하면 /exec 주소가 그대로라 화면에 다시 넣을 필요가 없어요)
 *  스크립트 속성으로 따로 보관하고 싶으면 프로젝트 설정 > 스크립트 속성에
 *  이름 REF_PIN, 값 (핀번호) 을 넣으면 이 줄보다 우선해서 쓰여요.
 */
var REF_PIN = '여기에_원하는_핀번호';

/** 전체 목록을 돌려줍니다. GET .../exec */
function doGet(e) {
  try {
    var action = (e && e.parameter && e.parameter.action) || 'list';
    if (action === 'ping') return json({ ok: true, pong: true, at: new Date().toISOString() });
    // references.html 이 대기 목록을 읽어 갈 때 (?mode=refs 또는 ?action=refs) — 비밀코드 필요
    if (action === 'refs' || (e && e.parameter && e.parameter.mode === 'refs')) {
      var bad = pinCheck_(e && e.parameter && e.parameter.pin);
      if (bad) return json(bad);
      return json(refList_());
    }

    var sheet = sheet_();
    var last = sheet.getLastRow();
    var items = [];
    if (last > HEADER_ROWS) {
      var values = sheet.getRange(HEADER_ROWS + 1, 1, last - HEADER_ROWS, COLUMNS).getValues();
      for (var i = 0; i < values.length; i++) {
        var r = values[i];
        var item = {
          row: HEADER_ROWS + 1 + i,
          date: text_(r[0]),
          category: text_(r[1]),
          title: text_(r[2]),
          license: text_(r[3]),
          format: text_(r[4]),
          link: text_(r[5]),
          note: text_(r[6]),
          checked: text_(r[7]) !== ''
        };
        // 이름도 링크도 없는 빈 줄은 목록에서 뺍니다
        if (!item.title && !item.link) continue;
        items.push(item);
      }
    }
    return json({ ok: true, sheet: SHEET_NAME, items: items, count: items.length, updated: new Date().toISOString() });
  } catch (err) {
    return json({ ok: false, error: String(err && err.message ? err.message : err) });
  }
}

/**
 * 확인 상태를 씁니다. (운영자 PIN/비밀코드 필요 — pinCheck_)
 * 본문(JSON 문자열): { action: "markChecked", rows: [2, 3], checked: true, sheet: "시트1", pin: "<비밀코드>" }
 * checked 가 true 면 H열에 "확인", false 면 빈 값. pin 이 비었거나 다르면 pin_not_set / pin_mismatch 를 돌려줘요.
 *
 * 레퍼런스 제보: { action: "addRef", url, memo, category } / { action: "deleteRef", row } / { action: "markRefDone", row }
 */
function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    var body = readBody_(e);
    var action = body.action || 'markChecked';
    if (action === 'addRef') return json(pinChecked_(body, function () { return addRef_(body); }));
    if (action === 'deleteRef') return json(pinChecked_(body, function () { return deleteRef_(body); }));
    if (action === 'markRefDone') return json(pinChecked_(body, function () { return markRefDone_(body); }));
    if (action !== 'markChecked') return json({ ok: false, error: '알 수 없는 action: ' + action });

    // markChecked 도 다른 쓰기(addRef/deleteRef/markRefDone)처럼 비밀코드를 확인해요
    var badPin = pinCheck_(body.pin);
    if (badPin) return json(badPin);

    var rows = (body.rows || []).map(Number).filter(function (n) { return n > HEADER_ROWS && isFinite(n); });
    if (!rows.length) return json({ ok: false, error: 'rows 가 비어 있어요' });

    var sheet = sheet_(body.sheet);
    var last = sheet.getLastRow();
    var value = body.checked === true || body.checked === 'true' || body.checked === CHECK_MARK ? CHECK_MARK : '';
    var changed = 0;
    var skipped = [];

    for (var i = 0; i < rows.length; i++) {
      var row = rows[i];
      if (row > last) { skipped.push(row); continue; }
      sheet.getRange(row, CHECK_COL).setValue(value);
      changed++;
    }
    SpreadsheetApp.flush();
    return json({ ok: true, updated: changed, checked: value === CHECK_MARK, skipped: skipped, rows: rows });
  } catch (err) {
    return json({ ok: false, error: String(err && err.message ? err.message : err) });
  } finally {
    try { lock.releaseLock(); } catch (ignore) {}
  }
}

/** ───────── 레퍼런스_대기 ───────── */

/**
 * 비밀코드 확인.
 * 통과하면 null, 아니면 돌려줄 오류 JSON 을 만들어요.
 *   pin_not_set  : REF_PIN 을 아직 안 정했어요
 *   pin_mismatch : 적어 보낸 비밀코드가 달라요
 */
function pinCheck_(got) {
  var want = refPin_();
  if (!want) return { ok: false, error: 'pin_not_set' };
  if (String(got === null || got === undefined ? '' : got).trim() !== want) return { ok: false, error: 'pin_mismatch' };
  return null;
}

/** 스크립트 속성 REF_PIN 이 있으면 그걸, 없으면 위쪽 var REF_PIN 을 씀. 둘 다 비었으면 빈 문자열. */
function refPin_() {
  var fromProps = '';
  try { fromProps = PropertiesService.getScriptProperties().getProperty('REF_PIN') || ''; } catch (ignore) {}
  var pin = fromProps || REF_PIN || '';
  pin = String(pin).trim();
  if (pin === '여기에_원하는_핀번호') pin = '';   // 자리표시자 그대로면 아직 안 정한 것으로 봐요
  return pin;
}

/** 비밀코드를 확인한 뒤에만 실제 작업(fn)을 실행해요. */
function pinChecked_(body, fn) {
  var bad = pinCheck_(body && body.pin);
  if (bad) return bad;
  return fn();
}

/** "레퍼런스_대기" 탭을 찾고, 없으면 머리글과 함께 새로 만들어요. */
function refSheet_() {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sh = ss.getSheetByName(REF_SHEET);
  if (!sh) {
    sh = ss.insertSheet(REF_SHEET);
    sh.getRange(1, 1, 1, REF_COLUMNS).setValues([REF_HEADER]);
    sh.setFrozenRows(1);
    return sh;
  }
  // 탭은 있는데 비어 있으면 머리글을 넣어 둡니다.
  if (sh.getLastRow() === 0 || String(sh.getRange(1, 1).getValue()).trim() === '') {
    sh.getRange(1, 1, 1, REF_COLUMNS).setValues([REF_HEADER]);
    sh.setFrozenRows(1);
  }
  return sh;
}

function refList_() {
  var sh = refSheet_();
  var last = sh.getLastRow();
  var items = [];
  if (last > HEADER_ROWS) {
    var values = sh.getRange(HEADER_ROWS + 1, 1, last - HEADER_ROWS, REF_COLUMNS).getValues();
    for (var i = 0; i < values.length; i++) {
      var r = values[i];
      var url = text_(r[1]);
      var memo = text_(r[2]);
      if (!url && !memo) continue;   // 빈 줄은 빼요
      var status = text_(r[4]) || REF_WAIT;
      items.push({
        row: HEADER_ROWS + 1 + i,
        at: stamp_(r[0]),
        url: url,
        memo: memo,
        category: text_(r[3]),
        status: status
      });
    }
  }
  items.reverse();  // 최근 것이 위로
  return { ok: true, sheet: REF_SHEET, items: items, count: items.length, updated: new Date().toISOString() };
}

function addRef_(body) {
  var url = text_(body.url);
  var memo = text_(body.memo);
  var category = text_(body.category);
  // 링크만, 한마디만, 둘 다 — 하나라도 있으면 저장해요.
  if (!url && !memo) return { ok: false, error: '링크와 한마디가 모두 비어 있어요' };
  if (url && !/^https?:\/\/\S+/i.test(url)) return { ok: false, error: '링크는 http(s):// 로 시작해야 해요' };
  if (url.length > 2000) url = url.slice(0, 2000);
  if (memo.length > 1000) memo = memo.slice(0, 1000);

  var sh = refSheet_();
  sh.appendRow([new Date(), url, memo, category, REF_WAIT]);
  SpreadsheetApp.flush();
  return {
    ok: true,
    row: sh.getLastRow(),
    item: { row: sh.getLastRow(), at: stamp_(new Date()), url: url, memo: memo, category: category, status: REF_WAIT }
  };
}

function deleteRef_(body) {
  var row = Number(body.row);
  var sh = refSheet_();
  if (!row || row <= HEADER_ROWS || row > sh.getLastRow()) return { ok: false, error: '지울 줄을 찾지 못했어요' };
  sh.deleteRow(row);
  SpreadsheetApp.flush();
  return { ok: true, deleted: row };
}

function markRefDone_(body) {
  var row = Number(body.row);
  var sh = refSheet_();
  if (!row || row <= HEADER_ROWS || row > sh.getLastRow()) return { ok: false, error: '바꿀 줄을 찾지 못했어요' };
  sh.getRange(row, REF_COLUMNS).setValue(REF_DONE);
  SpreadsheetApp.flush();
  return { ok: true, row: row, status: REF_DONE };
}

/** CORS 사전 요청이 와도 막히지 않게 열어 둡니다. */
function doOptions(e) {
  return ContentService.createTextOutput('').setMimeType(ContentService.MimeType.TEXT);
}

function sheet_(name) {
  var ss = SpreadsheetApp.openById(SHEET_ID);
  var sheet = ss.getSheetByName(name || SHEET_NAME);
  if (!sheet) throw new Error('시트를 찾지 못했어요: ' + (name || SHEET_NAME));
  return sheet;
}

function readBody_(e) {
  if (e && e.postData && e.postData.contents) {
    var raw = e.postData.contents;
    try { return JSON.parse(raw); } catch (ignore) {}
    // 본문이 payload 필드로 온 경우도 받아 줍니다
    try {
      if (e.parameter && e.parameter.payload) return JSON.parse(e.parameter.payload);
    } catch (ignore2) {}
    throw new Error('본문을 읽지 못했어요');
  }
  if (e && e.parameter && e.parameter.payload) return JSON.parse(e.parameter.payload);
  return {};
}

/** 등록일시는 날짜+시각으로 보여 줘요 (예: 2026-12-07 14:05). */
function stamp_(v) {
  if (v === null || v === undefined || v === '') return '';
  if (Object.prototype.toString.call(v) === '[object Date]') {
    return Utilities.formatDate(v, Session.getScriptTimeZone(), 'yyyy-MM-dd HH:mm');
  }
  return String(v).trim();
}

function text_(v) {
  if (v === null || v === undefined) return '';
  if (Object.prototype.toString.call(v) === '[object Date]') {
    return Utilities.formatDate(v, Session.getScriptTimeZone(), 'yyyy-MM-dd');
  }
  return String(v).trim();
}

function json(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/** 편의용: 시트에 H열 머리글이 없으면 넣어 줍니다. 앱에서 한 번 실행해도 됩니다. */
function ensureHeader() {
  var sheet = sheet_();
  var cell = sheet.getRange(HEADER_ROWS, CHECK_COL);
  if (!String(cell.getValue()).trim()) cell.setValue('확인여부');
}
