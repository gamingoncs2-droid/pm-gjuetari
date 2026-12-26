/**
 * ROJA E GOOGLE BIZNESIT — P&M Servis (teknoservis.al)
 * Punon në serverat e Google. PC-ja mund të rrijë fikur.
 *
 * 1. Çdo 15 minuta shikon postën për njoftimet e Google Biznesit dhe të thotë
 *    menjëherë: vlerësim i ri, dikush preku profilin, profili në rrezik.
 *    Vlerësimet vijnë me një përgjigje gati për t'u ngjitur.
 * 2. Raportin mujor të Google ia nxjerr numrat dhe i krahason me muajin para.
 * 3. Çdo të hënë nxjerr raportin nga Search Console: çfarë kërkojnë njerëzit,
 *    çfarë fitove e humbe, dhe cilat kërkime janë afër faqes 1.
 *
 * Njoftimet shkojnë me email. Për Telegram, vendos te Project Settings →
 * Script Properties: TELEGRAM_TOKEN dhe TELEGRAM_CHAT.
 */

var FAQJA = 'sc-domain:teknoservis.al';
var EMAILI = 'printertechn@gmail.com';
var DERGUESIT = 'businessprofile-noreply@google.com OR businessprofile-noreply@google.com OR business-noreply@google.com OR maps-noreply@google.com';

// ───────────────────────────────── njoftimi ──────────────────────────────────

function njofto_(titulli, rreshtat) {
  var teksti = rreshtat.join('\n');
  var vetite = PropertiesService.getScriptProperties();
  var token = vetite.getProperty('TELEGRAM_TOKEN');
  var chat = vetite.getProperty('TELEGRAM_CHAT');

  if (token && chat) {
    try {
      var pergjigjja = UrlFetchApp.fetch('https://api.telegram.org/bot' + token + '/sendMessage', {
        method: 'post',
        payload: {
          chat_id: chat,
          text: '<b>' + titulli + '</b>\n\n' + teksti.substring(0, 3800),
          parse_mode: 'HTML',
          disable_web_page_preview: 'true'
        },
        muteHttpExceptions: true
      });
      if (pergjigjja.getResponseCode() === 200) return;
    } catch (gabimi) { /* bie te emaili */ }
  }

  MailApp.sendEmail({ to: EMAILI, subject: titulli, body: teksti });
}

// ──────────────────────────── 1. roja e profilit ─────────────────────────────

function rojaEBiznesit() {
  var vetite = PropertiesService.getScriptProperties();
  var te_para = JSON.parse(vetite.getProperty('TE_PARA') || '[]');
  var pare = {};
  te_para.forEach(function (id) { pare[id] = true; });

  var mesazhet = [];
  GmailApp.search('from:(' + DERGUESIT + ') newer_than:3d', 0, 30).forEach(function (biseda) {
    biseda.getMessages().forEach(function (m) {
      if (!pare[m.getId()]) mesazhet.push(m);
    });
  });

  // Nga e vjetra te e reja, qe njoftimet te vine me radhe.
  mesazhet.sort(function (a, b) { return a.getDate() - b.getDate(); });

  var sa = 0;
  mesazhet.forEach(function (m) {
    te_para.push(m.getId());
    var titulli = m.getSubject() || '';
    var trupi = (m.getPlainBody() || '').replace(/\s+/g, ' ').trim();
    var lloji = kuptoje_(titulli, trupi);

    if (lloji.heshtje) return;   // reklama e Google-it, nuk e zgjojme per to

    var rreshtat = [lloji.ikona + ' ' + lloji.emri, '', titulli];
    if (lloji.detaje) rreshtat.push('', lloji.detaje);
    if (lloji.veprimi) rreshtat.push('', '➜ ' + lloji.veprimi);
    if (lloji.pergjigjja) rreshtat.push('', 'Përgjigje gati:', '"' + lloji.pergjigjja + '"');
    rreshtat.push('', lloji.lidhja || 'https://business.google.com/');

    njofto_('Google Biznesi', rreshtat);
    sa++;
  });

  vetite.setProperty('TE_PARA', JSON.stringify(te_para.slice(-400)));
  Logger.log('Njoftime të reja: ' + sa + ' (nga ' + mesazhet.length + ' email)');
  return sa;
}

function kuptoje_(titulli, trupi) {
  var t = titulli.toLowerCase();

  // Vleresim i vetem: "Erion left a review for P&M Servis..."
  var vetem = titulli.match(/^(.+?)\s+left a review/i);
  if (vetem) {
    return {
      ikona: '⭐',
      emri: 'Vlerësim i ri nga ' + vetem[1],
      veprimi: 'Përgjigju sot. Google i jep peshë profilit që përgjigjet, dhe klienti i ardhshëm e lexon.',
      pergjigjja:
        'Faleminderit, ' + vetem[1] + '! Na gëzon që mbetët i kënaqur. ' +
        'Jemi këtu sa herë të keni nevojë për printerin apo fotokopjen. — P&M Servis',
      lidhja: 'https://business.google.com/'
    };
  }

  // Disa vleresime bashke: "...you got 2 new reviews"
  var shume = titulli.match(/you got (\d+) new reviews/i);
  if (shume) {
    return {
      ikona: '⭐',
      emri: shume[1] + ' vlerësime të reja',
      veprimi: 'Përgjigju të gjithave. Çdo përgjigje e mban profilin të gjallë te Google.',
      lidhja: 'https://business.google.com/'
    };
  }

  // Dikush ndryshoi profilin
  if (/review new changes to your business profile|changes to your business profile/i.test(t)) {
    return {
      ikona: '⚠️',
      emri: 'Dikush ndryshoi profilin',
      detaje: 'Google e ndryshon profilin edhe vetë, edhe nga sugjerimet e përdoruesve.',
      veprimi: 'Kontrollo tani orarin (08:30–20:30, e diel mbyllur), telefonin, adresën dhe faqen.',
      lidhja: 'https://business.google.com/'
    };
  }

  if (/confirm your business details|action required/i.test(t)) {
    return {
      ikona: '⚠️',
      emri: 'Google kërkon konfirmim',
      veprimi: 'Nëse nuk konfirmohet, Google mund t\'i ulë besimin profilit ose t\'i ndryshojë vetë të dhënat.',
      lidhja: 'https://business.google.com/'
    };
  }

  if (/suspend|disabled|removed|pezull|çaktivizuar|closed permanently/i.test(t)) {
    return {
      ikona: '🚨',
      emri: 'PROFILI NË RREZIK',
      veprimi: 'Hape profilin tani. Profil i pezulluar = zero klientë nga Google.',
      lidhja: 'https://business.google.com/'
    };
  }

  if (/performance report/i.test(t)) {
    return raportiMujor_(titulli, trupi);
  }

  if (/question|pyetje/i.test(t)) {
    return {
      ikona: '❓',
      emri: 'Pyetje te profili',
      veprimi: 'Përgjigju vetë para se të përgjigjet dikush tjetër — çdokush mund t\'u përgjigjet pyetjeve te profili yt.',
      lidhja: 'https://business.google.com/'
    };
  }

  // Edit i pranuar te Maps (p.sh. raportimi i dublikatës)
  if (/accepted.*place edit|your edit/i.test(t)) {
    return { ikona: '✅', emri: 'Google e pranoi ndryshimin te Maps', lidhja: 'https://business.google.com/' };
  }

  // Reklamat e Google-it — nuk e zgjojme per to
  if (/highlight sales|promotions|policies|tips|try |get more|boost|create a post|add photos/i.test(t)) {
    return { heshtje: true };
  }

  return { ikona: '📬', emri: 'Njoftim nga Google Biznesi', lidhja: 'https://business.google.com/' };
}

function raportiMujor_(titulli, trupi) {
  var vetite = PropertiesService.getScriptProperties();
  var numrat = {};
  var modelet = [
    ['shikime', /(\d[\d,.]*)\s*(?:profile views|people viewed)/i],
    ['kerkime', /(\d[\d,.]*)\s*searches/i],
    ['telefonata', /(\d[\d,.]*)\s*calls/i],
    ['udhezime', /(\d[\d,.]*)\s*(?:people asked for directions|direction requests)/i],
    ['bisedat', /(\d[\d,.]*)\s*chat clicks/i],
    ['nderveprime', /(\d[\d,.]*)\s*interactions/i]
  ];
  modelet.forEach(function (c) {
    var gj = trupi.match(c[1]);
    if (gj) numrat[c[0]] = parseInt(gj[1].replace(/[,.]/g, ''), 10);
  });

  var emrat = {
    shikime: 'E panë profilin',
    kerkime: 'Të gjetën me kërkim',
    telefonata: 'Të morën në telefon',
    udhezime: 'Kërkuan rrugën',
    bisedat: 'Të shkruan',
    nderveprime: 'Ndërveprime gjithsej'
  };

  var para = JSON.parse(vetite.getProperty('MUAJI_PARA') || '{}');
  var rreshtat = [];
  Object.keys(emrat).forEach(function (celesi) {
    if (numrat[celesi] === undefined) return;
    var rreshti = '• ' + emrat[celesi] + ': ' + numrat[celesi];
    if (para[celesi] !== undefined) {
      var d = numrat[celesi] - para[celesi];
      if (d !== 0) rreshti += ' (' + (d > 0 ? '+' : '') + d + ')';
    }
    rreshtat.push(rreshti);
  });
  if (Object.keys(numrat).length) vetite.setProperty('MUAJI_PARA', JSON.stringify(numrat));

  return {
    ikona: '📊',
    emri: 'Raporti mujor i Google',
    detaje: rreshtat.length ? rreshtat.join('\n') : '',
    veprimi: numrat.telefonata !== undefined && numrat.shikime
      ? 'Nga ' + numrat.shikime + ' që panë profilin, ' + (numrat.telefonata || 0) + ' morën telefon.'
      : '',
    lidhja: 'https://business.google.com/'
  };
}

// ─────────────────────── 2. raporti javor nga Google ─────────────────────────

function sc_(trupi) {
  // Projekti i fshehur i Apps Script-it nuk e lejon searchconsole.googleapis.com,
  // po adresa e vjeter www.googleapis.com punon. E provojme ate te paren.
  var adresat = [
    'https://www.googleapis.com/webmasters/v3/sites/',
    'https://searchconsole.googleapis.com/webmasters/v3/sites/'
  ];
  var i_fundit = '';
  for (var i = 0; i < adresat.length; i++) {
    var p = UrlFetchApp.fetch(
      adresat[i] + encodeURIComponent(FAQJA) + '/searchAnalytics/query',
      {
        method: 'post',
        contentType: 'application/json',
        headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() },
        payload: JSON.stringify(trupi),
        muteHttpExceptions: true
      }
    );
    if (p.getResponseCode() === 200) return JSON.parse(p.getContentText()).rows || [];
    i_fundit = 'Search Console ' + p.getResponseCode() + ': ' + p.getContentText().substring(0, 250);
  }
  throw new Error(i_fundit);
}

function dita_(sa) {
  var d = new Date();
  d.setDate(d.getDate() - sa);
  return Utilities.formatDate(d, 'Europe/Tirane', 'yyyy-MM-dd');
}

function raportiJavor() {
  var fundi = dita_(3), fillimi = dita_(9);
  var fundi_para = dita_(10), fillimi_para = dita_(16);

  var kerkimet, para_rreshtat, faqet;
  try {
    kerkimet = sc_({ startDate: fillimi, endDate: fundi, dimensions: ['query'], rowLimit: 250 });
    para_rreshtat = sc_({ startDate: fillimi_para, endDate: fundi_para, dimensions: ['query'], rowLimit: 250 });
    faqet = sc_({ startDate: fillimi, endDate: fundi, dimensions: ['page'], rowLimit: 50 });
  } catch (gabimi) {
    njofto_('Raporti javor nuk doli', [String(gabimi)]);
    return;
  }

  var tani = mbledh_(kerkimet), para = mbledh_(para_rreshtat);
  var r = [];
  r.push(fillimi + ' → ' + fundi);
  r.push('');
  r.push('Klikime: ' + tani.klikime + ' ' + krahaso_(tani.klikime, para.klikime));
  r.push('Shfaqje: ' + tani.shfaqje + ' ' + krahaso_(tani.shfaqje, para.shfaqje));
  r.push('Kërkime të ndryshme: ' + kerkimet.length);

  var me_klikime = kerkimet.filter(function (x) { return x.clicks > 0; })
    .sort(function (a, b) { return b.clicks - a.clicks; }).slice(0, 10);
  if (me_klikime.length) {
    r.push('', '── Çfarë shkruan njerëzit që të gjejnë ──');
    me_klikime.forEach(function (x) {
      r.push('• ' + x.keys[0] + ' — ' + x.clicks + ' klikime, vendi ' + x.position.toFixed(1));
    });
  }

  var afer = kerkimet
    .filter(function (x) { return x.position > 3.5 && x.position <= 15 && x.impressions >= 5; })
    .sort(function (a, b) { return b.impressions - a.impressions; }).slice(0, 8);
  if (afer.length) {
    r.push('', '── Afër faqes 1 — këtu ka fitim të shpejtë ──');
    afer.forEach(function (x) {
      r.push('• ' + x.keys[0] + ' — vendi ' + x.position.toFixed(1) +
        ', u shfaq ' + x.impressions + ' herë, ' + x.clicks + ' klikime');
    });
  }

  var vjeter = {};
  para_rreshtat.forEach(function (x) { vjeter[x.keys[0]] = x.position; });
  var te_reja = kerkimet
    .filter(function (x) { return vjeter[x.keys[0]] === undefined && x.impressions >= 3; })
    .sort(function (a, b) { return b.impressions - a.impressions; }).slice(0, 6);
  if (te_reja.length) {
    r.push('', '── Kërkime të reja këtë javë ──');
    te_reja.forEach(function (x) { r.push('• ' + x.keys[0] + ' — ' + x.impressions + ' shfaqje'); });
  }

  var rane = kerkimet
    .filter(function (x) {
      var p = vjeter[x.keys[0]];
      return p !== undefined && x.position - p >= 3 && x.impressions >= 5;
    })
    .sort(function (a, b) { return (b.position - vjeter[b.keys[0]]) - (a.position - vjeter[a.keys[0]]); })
    .slice(0, 5);
  if (rane.length) {
    r.push('', '── Ranë në renditje ──');
    rane.forEach(function (x) {
      r.push('• ' + x.keys[0] + ' — nga vendi ' + vjeter[x.keys[0]].toFixed(1) + ' në ' + x.position.toFixed(1));
    });
  }

  var faqet_mire = faqet.filter(function (x) { return x.clicks > 0; })
    .sort(function (a, b) { return b.clicks - a.clicks; }).slice(0, 6);
  if (faqet_mire.length) {
    r.push('', '── Faqet që sjellin klientë ──');
    faqet_mire.forEach(function (x) {
      r.push('• ' + x.keys[0].replace('https://teknoservis.al', '') + ' — ' + x.clicks + ' klikime');
    });
  }

  njofto_('Raporti javor nga Google', r);
  ruajNeFlete_(fundi, tani, kerkimet.length);
}

function mbledh_(rreshtat) {
  var k = 0, sh = 0;
  rreshtat.forEach(function (x) { k += x.clicks; sh += x.impressions; });
  return { klikime: k, shfaqje: sh };
}

function krahaso_(tani, para) {
  if (!para) return '';
  var d = tani - para;
  if (d === 0) return '(njëlloj)';
  return '(' + (d > 0 ? '+' : '') + d + ', ' + Math.round((d / para) * 100) + '%)';
}

function ruajNeFlete_(data, shuma, sa) {
  try {
    var vetite = PropertiesService.getScriptProperties();
    var id = vetite.getProperty('FLETA'), fleta;
    if (id) {
      fleta = SpreadsheetApp.openById(id).getSheets()[0];
    } else {
      var libri = SpreadsheetApp.create('Ditari i Google — teknoservis.al');
      vetite.setProperty('FLETA', libri.getId());
      fleta = libri.getSheets()[0];
      fleta.appendRow(['Data', 'Klikime', 'Shfaqje', 'Kërkime']);
      fleta.getRange(1, 1, 1, 4).setFontWeight('bold');
    }
    fleta.appendRow([data, shuma.klikime, shuma.shfaqje, sa]);
  } catch (gabimi) { /* ditari nuk eshte kritik */ }
}

// ──────────────────────────────── instalimi ──────────────────────────────────

function instalo() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });

  ScriptApp.newTrigger('rojaEBiznesit').timeBased().everyMinutes(15).create();
  ScriptApp.newTrigger('raportiJavor').timeBased()
    .onWeekDay(ScriptApp.WeekDay.MONDAY).atHour(8).inTimezone('Europe/Tirane').create();

  // Nuk e njoftojme per cdo email te vjeter — shenojme te deritanishmet si te pare.
  var te_para = [];
  GmailApp.search('from:(' + DERGUESIT + ') newer_than:3d', 0, 30).forEach(function (b) {
    b.getMessages().forEach(function (m) { te_para.push(m.getId()); });
  });
  PropertiesService.getScriptProperties().setProperty('TE_PARA', JSON.stringify(te_para));

  njofto_('Roja e Google Biznesit u ndez', [
    'Nga tani, pa prekur gjë:',
    '• çdo 15 minuta kontrollohet profili — vlerësim i ri, dikush që prek profilin, rrezik pezullimi',
    '• raporti mujor i Google të vjen me numrat e krahasuar me muajin para',
    '• çdo të hënë në 8:00 vjen raporti nga Search Console',
    '',
    'Punon në serverat e Google. PC-ja jote rri fikur.'
  ]);
}

function provo() {
  Logger.log('--- roja ---');
  rojaEBiznesit();
  Logger.log('--- raporti ---');
  raportiJavor();
}
