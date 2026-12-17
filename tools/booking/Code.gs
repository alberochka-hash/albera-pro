/**
 * Заявки с сайта albera.pro → Google-таблица.
 * Как установить — tools/booking/README.md.
 * Оплату Альбера отмечает сама: в столбце «Статус оплаты» выбирает значение из списка.
 */

// ===== Настройки =====
const SHEET_NAME = 'Заявки';
const NOTIFY_BY_EMAIL = true;   // присылать письмо о каждой новой заявке на почту владельца таблицы

const HEADERS = ['Дата заявки', 'Номер', 'Имя', 'Telegram', 'Телефон', 'Гостей', 'Язык',
  'Согласие на обработку ПД', 'Статус оплаты', 'Способ оплаты', 'Комментарий'];
const COL = {}; HEADERS.forEach((h, i) => COL[h] = i + 1);
const STATUSES = ['ожидает оплаты', 'чек получен', 'оплачено ✅', 'отмена', 'бесплатно'];
const METHODS = ['Bybit', 'Mercado Pago', 'СБП'];

// ===== Первый запуск: создаёт лист, заголовки и выпадающие списки =====
function setup() {
  const ss = SpreadsheetApp.getActive();
  const sh = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  sh.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]).setFontWeight('bold');
  sh.setFrozenRows(1);
  const n = sh.getMaxRows() - 1;
  sh.getRange(2, COL['Статус оплаты'], n).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(STATUSES, true).build());
  sh.getRange(2, COL['Способ оплаты'], n).setDataValidation(SpreadsheetApp.newDataValidation().requireValueInList(METHODS, true).build());
  const rng = sh.getRange(2, COL['Статус оплаты'], n);
  sh.setConditionalFormatRules([
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('оплачено ✅').setBackground('#DCEFD8').setRanges([rng]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('чек получен').setBackground('#FFF4D6').setRanges([rng]).build(),
    SpreadsheetApp.newConditionalFormatRule().whenTextEqualTo('отмена').setBackground('#EEEEEE').setRanges([rng]).build(),
  ]);
  Logger.log('Готово');
}

// ===== Приём заявки с сайта =====
function doPost(e) {
  try { return out(handleBooking(e.parameter || {})); }
  catch (err) { console.error(err); return out({ ok: false }); }
}
function doGet() { return out({ ok: true, service: 'albera booking' }); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

function handleBooking(p) {
  const clean = (v, n) => String(v || '').replace(/^[=+\-@]+/, '').trim().slice(0, n); // защита от формул в таблице
  const id = String(p.id || '').replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40);
  if (!id || !p.name || !p.telegram) return { ok: false, error: 'missing' };
  if (p.consent !== 'yes') return { ok: false, error: 'consent' };
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  let row;
  try {
    const sh = SpreadsheetApp.getActive().getSheetByName(SHEET_NAME);
    const last = sh.getLastRow();
    if (last > 1 && sh.getRange(2, COL['Номер'], last - 1, 1).getValues().some(r => r[0] === id)) return { ok: true, dup: true };
    row = new Array(HEADERS.length).fill('');
    row[COL['Дата заявки'] - 1] = new Date();
    row[COL['Номер'] - 1] = id;
    row[COL['Имя'] - 1] = clean(p.name, 120);
    row[COL['Telegram'] - 1] = '@' + clean(p.telegram, 60);
    row[COL['Телефон'] - 1] = p.phone ? "'" + clean(p.phone, 40) : '';
    row[COL['Гостей'] - 1] = Math.max(1, Math.min(20, parseInt(p.guests, 10) || 1));
    row[COL['Язык'] - 1] = clean(p.lang, 5);
    row[COL['Согласие на обработку ПД'] - 1] = 'да, ' + Utilities.formatDate(new Date(), 'America/Argentina/Buenos_Aires', 'dd.MM.yyyy HH:mm');
    row[COL['Статус оплаты'] - 1] = p.free === 'yes' ? 'бесплатно' : STATUSES[0];
    row[COL['Комментарий'] - 1] = clean(p.event, 80); // название события, например Coffee Rave
    sh.appendRow(row);
  } finally { lock.releaseLock(); }
  if (NOTIFY_BY_EMAIL) {
    try {
      MailApp.sendEmail(Session.getEffectiveUser().getEmail(), 'Новая заявка ' + id + (p.event ? ' · ' + clean(p.event, 80) : ''),
        row[COL['Имя'] - 1] + ', ' + row[COL['Telegram'] - 1] + (p.phone ? ', ' + p.phone : '') + '\nГостей: ' + row[COL['Гостей'] - 1] +
        '\n\nТаблица: ' + SpreadsheetApp.getActive().getUrl());
    } catch (err) { console.error(err); }
  }
  return { ok: true };
}
