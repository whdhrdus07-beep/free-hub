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
 */

var SHEET_ID = '1iEG9fWRiv1Uc3Vv2Gaxqb0ZbTVnFoU6b20ze62sWdGk';
var SHEET_NAME = '시트1';
var HEADER_ROWS = 1;      // 1행은 머리글
var CHECK_COL = 8;        // H열
var CHECK_MARK = '확인';
var COLUMNS = 8;          // A:H

/** 전체 목록을 돌려줍니다. GET .../exec */
function doGet(e) {
  try {
    var action = (e && e.parameter && e.parameter.action) || 'list';
    if (action === 'ping') return json({ ok: true, pong: true, at: new Date().toISOString() });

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
 * 확인 상태를 씁니다.
 * 본문(JSON 문자열): { action: "markChecked", rows: [2, 3], checked: true, sheet: "시트1" }
 * checked 가 true 면 H열에 "확인", false 면 빈 값.
 */
function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(20000);
    var body = readBody_(e);
    var action = body.action || 'markChecked';
    if (action !== 'markChecked') return json({ ok: false, error: '알 수 없는 action: ' + action });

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
