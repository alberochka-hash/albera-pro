/**
 * Заявки с сайта albera.pro → Google-таблица + Telegram-бот @alberassist для проверки оплат.
 * Как установить — tools/booking/README.md.
 *
 * Один веб-адрес принимает:
 *  1) заявки из формы на сайте (обычная отправка формы);
 *  2) сообщения Telegram-бота (вебхук ...exec?tg=СЕКРЕТ).
 */

// ===== Настройки =====
const SHEET_NAME = 'Заявки';
const EVENT_NAME = 'Презентация альбома и DJ-сет · 20 декабря · Chaijaná';
const SUPPORT = '@alberochka';
// Сумма — за одного гостя. Должна совпадать с tools/event.py
const METHODS = {
  bybit: { label: 'Bybit', amount: 55, cur: 'USDT', req: 'Bybit UID: 145800505' },
  mp:    { label: 'Mercado Pago', amount: 90000, cur: 'ARS', req: 'Алиас Mercado Pago: alberochka' },
  sbp:   { label: 'СБП (рубли)', amount: 4600, cur: 'RUB', req: 'СБП по номеру: 89146014786' },
};

const HEADERS = ['Дата заявки', 'Номер', 'Имя', 'Телефон', 'Telegram', 'Email', 'Гостей', 'Язык',
  'Согласие на обработку ПД', 'Статус оплаты', 'Способ оплаты', 'Сумма к оплате',
  'Сумма на скриншоте', 'Telegram гостя', 'chat_id', 'Оплата подтверждена'];
const COL = {}; HEADERS.forEach((h, i) => COL[h] = i + 1);

const ST_WAIT = 'ожидает оплаты', ST_CHECK = 'скриншот на проверке',
      ST_PAID = 'оплачено ✅', ST_NO = 'оплата не найдена ❌';

const props = () => PropertiesService.getScriptProperties();

// ===== Первый запуск: создаёт лист и секретные коды =====
function setup() {
  const ss = SpreadsheetApp.getActive();
  let sh = ss.getSheetByName(SHEET_NAME) || ss.insertSheet(SHEET_NAME);
  sh.getRange(1, 1, 1, HEADERS.length).setValues([HEADERS]).setFontWeight('bold');
  sh.setFrozenRows(1);
  const p = props();
  if (!p.getProperty('WEBHOOK_SECRET')) p.setProperty('WEBHOOK_SECRET', Utilities.getUuid().replace(/-/g, ''));
  if (!p.getProperty('ADMIN_CODE')) p.setProperty('ADMIN_CODE', String(Math.floor(100000 + Math.random() * 900000)));
  Logger.log('Готово. Код администратора для бота: /admin ' + p.getProperty('ADMIN_CODE'));
}

// ===== После публикации веб-приложения: подключает бота =====
function setWebhook() {
  const url = props().getProperty('WEB_APP_URL') || ScriptApp.getService().getUrl();
  const r = tg('setWebhook', { url: url + '?tg=' + props().getProperty('WEBHOOK_SECRET'), allowed_updates: ['message', 'callback_query'] });
  Logger.log(r);
}

// ===== Входящие запросы =====
function doPost(e) {
  try {
    if (e.parameter && e.parameter.tg) {
      if (e.parameter.tg === props().getProperty('WEBHOOK_SECRET')) handleUpdate(JSON.parse(e.postData.contents));
      return out({ ok: true });
    }
    return out(handleBooking(e.parameter || {}));
  } catch (err) {
    console.error(err);
    return out({ ok: false });
  }
}
function doGet() { return out({ ok: true, service: 'albera booking' }); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }

// ===== Заявка с сайта =====
function handleBooking(p) {
  const clean = (v, n) => String(v || '').replace(/^[=+\-@]+/, '').trim().slice(0, n); // защита от формул в таблице
  const id = String(p.id || '').replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40);
  if (!id || !p.name || !p.phone) return { ok: false, error: 'missing' };
  if (p.consent !== 'yes') return { ok: false, error: 'consent' };
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    const sh = sheet();
    if (findRow(id)) return { ok: true, dup: true };
    const g = Math.max(1, Math.min(20, parseInt(p.guests, 10) || 1));
    const row = new Array(HEADERS.length).fill('');
    row[COL['Дата заявки'] - 1] = new Date();
    row[COL['Номер'] - 1] = id;
    row[COL['Имя'] - 1] = clean(p.name, 120);
    row[COL['Телефон'] - 1] = "'" + clean(p.phone, 40);
    row[COL['Telegram'] - 1] = clean(String(p.telegram || '').replace(/^@/, ''), 60);
    row[COL['Email'] - 1] = clean(p.email, 120);
    row[COL['Гостей'] - 1] = g;
    row[COL['Язык'] - 1] = clean(p.lang, 5);
    row[COL['Согласие на обработку ПД'] - 1] = 'да, ' + Utilities.formatDate(new Date(), 'America/Argentina/Buenos_Aires', 'dd.MM.yyyy HH:mm');
    row[COL['Статус оплаты'] - 1] = ST_WAIT;
    sh.appendRow(row);
  } finally { lock.releaseLock(); }
  notifyAdmin('🆕 Новая заявка ' + id + '\n' + p.name + ', ' + p.phone + (p.telegram ? ', ' + p.telegram : '') + '\nГостей: ' + (p.guests || 1));
  return { ok: true };
}

// ===== Telegram-бот =====
function handleUpdate(u) {
  const cache = CacheService.getScriptCache();          // Telegram иногда присылает одно и то же дважды
  if (cache.get('u' + u.update_id)) return;
  cache.put('u' + u.update_id, '1', 21600);
  if (u.callback_query) return handleCallback(u.callback_query);
  const m = u.message; if (!m) return;
  const chat = m.chat.id, text = (m.text || '').trim();

  if (text.indexOf('/admin') === 0) {
    if (text.split(/\s+/)[1] === props().getProperty('ADMIN_CODE')) {
      props().setProperty('ADMIN_CHAT_ID', String(chat));
      return send(chat, 'Готово, Альбера! Теперь я буду присылать вам новые заявки и скриншоты оплат на проверку.');
    }
    return send(chat, 'Неверный код.');
  }
  let id = '';
  if (text.indexOf('/start') === 0) id = (text.split(/\s+/)[1] || '');
  else if (/^AL[A-Z0-9]{4,}$/i.test(text)) id = text.toUpperCase();
  if (id || text.indexOf('/start') === 0) return start(m, id);

  if (m.photo || (m.document && /^(image\/|application\/pdf)/.test(m.document.mime_type || ''))) return screenshot(m);

  const cur = props().getProperty('chat_' + chat);
  send(chat, cur
    ? 'Пришлите, пожалуйста, скриншот перевода по заявке ' + cur + ' картинкой или PDF. Если есть вопрос — напишите ' + SUPPORT + '.'
    : 'Здравствуйте! Пришлите номер вашей заявки (он есть на странице оплаты, начинается с AL), и я помогу подтвердить оплату.');
}

function start(m, id) {
  const chat = m.chat.id;
  const r = id && findRow(id);
  if (!r) return send(chat, 'Здравствуйте! Я помощник Альберы. Пришлите, пожалуйста, номер вашей заявки — он есть на странице оплаты и начинается с AL.');
  props().setProperty('chat_' + chat, id);
  const sh = sheet();
  sh.getRange(r, COL['chat_id']).setValue(String(chat));
  sh.getRange(r, COL['Telegram гостя']).setValue(m.from.username ? '@' + m.from.username : (m.from.first_name || ''));
  const name = sh.getRange(r, COL['Имя']).getValue(), g = sh.getRange(r, COL['Гостей']).getValue();
  send(chat, 'Здравствуйте, ' + name + '! Это заявка ' + id + ' на вечер «' + EVENT_NAME + '», гостей: ' + g + '.\n\nКаким способом вы оплатили?', {
    inline_keyboard: Object.keys(METHODS).map(k => [{ text: METHODS[k].label + ' — ' + fmt(METHODS[k].amount * g) + ' ' + METHODS[k].cur, callback_data: 'm:' + k + ':' + id }]),
  });
}

function screenshot(m) {
  const chat = m.chat.id, id = props().getProperty('chat_' + chat);
  if (!id) return send(chat, 'Сначала пришлите номер заявки (начинается с AL), а потом скриншот.');
  const r = findRow(id); if (!r) return send(chat, 'Не нашла заявку ' + id + '. Напишите, пожалуйста, ' + SUPPORT + '.');
  const sh = sheet(), g = sh.getRange(r, COL['Гостей']).getValue();
  let method = sh.getRange(r, COL['Способ оплаты']).getValue();
  const fileId = m.photo ? m.photo[m.photo.length - 1].file_id : m.document.file_id;

  // Проверка суммы: распознаём текст на скриншоте и ищем ожидаемую сумму
  const text = ocr(fileId);
  const found = [];
  Object.keys(METHODS).forEach(k => { if (hasAmount(text, METHODS[k].amount * g)) found.push(k); });
  let check;
  if (text === null) check = 'не удалось распознать';
  else if (method && found.indexOf(methodKey(method)) >= 0) check = 'совпадает ✓';
  else if (found.length) { check = 'найдена сумма ' + found.map(k => fmt(METHODS[k].amount * g) + ' ' + METHODS[k].cur).join(', '); if (!method) method = METHODS[found[0]].label; }
  else check = 'сумма не найдена';

  sh.getRange(r, COL['Статус оплаты']).setValue(ST_CHECK);
  sh.getRange(r, COL['Сумма на скриншоте']).setValue(check);
  if (method) sh.getRange(r, COL['Способ оплаты']).setValue(method);

  send(chat, 'Спасибо! Скриншот получен. Альбера проверит оплату, и я сразу напишу вам здесь.');
  const name = sh.getRange(r, COL['Имя']).getValue(), expected = sh.getRange(r, COL['Сумма к оплате']).getValue();
  const admin = props().getProperty('ADMIN_CHAT_ID');
  if (!admin) return;
  const caption = '💳 Оплата на проверку\nЗаявка ' + id + ' · ' + name + ' · гостей: ' + g +
    '\nСпособ: ' + (method || 'не выбран') + (expected ? ' · ждём ' + expected : '') + '\nПроверка суммы: ' + check;
  const kb = { inline_keyboard: [[{ text: '✅ Подтвердить', callback_data: 'ok:' + id }, { text: '❌ Не нашла', callback_data: 'no:' + id }]] };
  tg(m.photo ? 'sendPhoto' : 'sendDocument', Object.assign({ chat_id: admin, caption: caption, reply_markup: kb }, m.photo ? { photo: fileId } : { document: fileId }));
}

function handleCallback(q) {
  const [act, a, b] = q.data.split(':');
  const chat = q.message.chat.id;
  if (act === 'm') {                       // гость выбрал способ оплаты
    const k = a, id = b, r = findRow(id); if (!r || !METHODS[k]) return answer(q);
    const sh = sheet(), g = sh.getRange(r, COL['Гостей']).getValue(), sum = fmt(METHODS[k].amount * g) + ' ' + METHODS[k].cur;
    sh.getRange(r, COL['Способ оплаты']).setValue(METHODS[k].label);
    sh.getRange(r, COL['Сумма к оплате']).setValue(sum);
    answer(q);
    return send(chat, 'Сумма к оплате: ' + sum + '\n' + METHODS[k].req + '\n\nПосле перевода пришлите сюда скриншот или PDF-чек.');
  }
  if (String(chat) !== props().getProperty('ADMIN_CHAT_ID')) return answer(q, 'Только для Альберы');
  const id = a, r = findRow(id); if (!r) return answer(q, 'Заявка не найдена');
  const sh = sheet(), guest = sh.getRange(r, COL['chat_id']).getValue();
  if (act === 'ok') {
    sh.getRange(r, COL['Статус оплаты']).setValue(ST_PAID);
    sh.getRange(r, COL['Оплата подтверждена']).setValue(new Date());
    if (guest) send(guest, '🎉 Оплата подтверждена! Ваше место на вечере «' + EVENT_NAME + '» забронировано. Номер заявки: ' + id + '. До встречи!');
    answer(q, 'Отмечено: оплачено');
  } else if (act === 'no') {
    sh.getRange(r, COL['Статус оплаты']).setValue(ST_NO);
    if (guest) send(guest, 'Пока не получилось найти вашу оплату по заявке ' + id + '. Пожалуйста, напишите ' + SUPPORT + ', разберёмся вместе.');
    answer(q, 'Отмечено: не найдена');
  }
  tg('editMessageCaption', { chat_id: chat, message_id: q.message.message_id,
    caption: (q.message.caption || '') + '\n\n' + (act === 'ok' ? ST_PAID : ST_NO) });
}

// ===== Распознавание текста на скриншоте (Google Drive OCR) =====
function ocr(fileId) {
  try {
    const f = tg('getFile', { file_id: fileId });
    if (!f.ok) return null;
    const blob = UrlFetchApp.fetch('https://api.telegram.org/file/bot' + token() + '/' + f.result.file_path).getBlob();
    const doc = Drive.Files.create({ name: 'ocr-' + fileId.slice(-8), mimeType: MimeType.GOOGLE_DOCS }, blob, { ocrLanguage: 'ru' });
    const text = DocumentApp.openById(doc.id).getBody().getText();
    Drive.Files.remove(doc.id);
    return text;
  } catch (err) { console.error(err); return null; }
}
function hasAmount(text, amount) {
  if (!text) return false;
  const t = text.replace(/[   ]/g, ' ')
    .replace(/(\d)[.,]00(?!\d)/g, '$1')                 // 4 600,00 → 4 600
    .replace(/(\d)[ .,'](?=\d{3}(?!\d))/g, '$1');        // 90 000 / 90.000 → 90000
  return (t.match(/\d+/g) || []).some(n => Number(n) === amount);
}

// ===== Вспомогательное =====
function sheet() { return SpreadsheetApp.getActive().getSheetByName(SHEET_NAME); }
function findRow(id) {
  const sh = sheet(), n = sh.getLastRow(); if (n < 2) return 0;
  const ids = sh.getRange(2, COL['Номер'], n - 1, 1).getValues();
  for (let i = 0; i < ids.length; i++) if (String(ids[i][0]) === id) return i + 2;
  return 0;
}
function methodKey(label) { return Object.keys(METHODS).filter(k => METHODS[k].label === label)[0]; }
function fmt(n) { return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' '); }
function token() { return props().getProperty('BOT_TOKEN'); }
function tg(method, payload) {
  const r = UrlFetchApp.fetch('https://api.telegram.org/bot' + token() + '/' + method, {
    method: 'post', contentType: 'application/json', payload: JSON.stringify(payload), muteHttpExceptions: true });
  return JSON.parse(r.getContentText());
}
function send(chat, text, kb) { return tg('sendMessage', Object.assign({ chat_id: chat, text: text }, kb ? { reply_markup: kb } : {})); }
function answer(q, text) { return tg('answerCallbackQuery', { callback_query_id: q.id, text: text || '' }); }
function notifyAdmin(text) { const a = props().getProperty('ADMIN_CHAT_ID'); if (a && token()) send(a, text); }
