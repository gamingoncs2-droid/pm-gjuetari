// Kapja automatike e klientit te teknoservis.al
// E kthen çdo buton WhatsApp në një formë të vogël: modeli + numri.
// Klienti s'shkruan më shumë — thjesht e shkruan te faqja, jo te WhatsApp-i,
// dhe ne e dimë çfarë pajisjeje ka.

(function () {
  'use strict';

  var API = '/regjistri.php?veprim=ruaj';
  var NUMRI = '35569773 0230'.replace(/\s/g, '');

  function pajisjaENjesise() {
    var rr = location.pathname;
    if (/fotokopj|kopje|noteriz|diplom|karte-identiteti/.test(rr)) return 'fotokopje';
    if (/laptop|menteshe|tastier|ekran|bateri|macbook/.test(rr)) return 'laptop';
    if (/kompjuter|ssd|ram|windows|formatim|montim/.test(rr)) return 'kompjuter';
    if (/kamera|siguri/.test(rr)) return 'kamera';
    if (/skaner|skanim/.test(rr)) return 'skaner';
    return 'printer';
  }

  function emriFaqes() {
    var t = (document.title || '').split(' | ')[0];
    return t.split(' — ')[0].trim().slice(0, 80);
  }

  var stil = document.createElement('style');
  stil.textContent = [
    '.rg-mbi{position:fixed;inset:0;background:rgba(10,12,18,.55);display:flex;align-items:flex-end;',
    'justify-content:center;z-index:9999;padding:0}',
    '@media(min-width:640px){.rg-mbi{align-items:center;padding:1rem}}',
    '.rg-kuti{background:#fff;width:100%;max-width:420px;border-radius:18px 18px 0 0;padding:1.25rem;',
    'font-family:inherit;max-height:92vh;overflow:auto}',
    '@media(min-width:640px){.rg-kuti{border-radius:18px}}',
    '.rg-kuti h3{margin:0 0 .25rem;font-size:1.05rem}',
    '.rg-kuti p.rg-nen{margin:0 0 .9rem;font-size:.87rem;color:#6b7280;line-height:1.5}',
    '.rg-kuti label{display:block;font-size:.8rem;color:#6b7280;margin:.6rem 0 .25rem}',
    '.rg-kuti input{width:100%;padding:.7rem;border:1px solid #d6d9de;border-radius:10px;font-size:16px;',
    'box-sizing:border-box;font-family:inherit}',
    '.rg-kuti .rg-pranim{display:flex;gap:.5rem;align-items:flex-start;margin:.9rem 0 0;font-size:.85rem;color:#14161a;line-height:1.45}',
    '.rg-kuti .rg-pranim input{width:auto;margin-top:.15rem;flex:none}',
    '.rg-butonat{display:flex;gap:.5rem;margin-top:1rem}',
    '.rg-butonat button{flex:1;padding:.8rem;border:0;border-radius:10px;font-size:.95rem;font-weight:600;',
    'cursor:pointer;font-family:inherit}',
    '.rg-vazhdo{background:#25d366;color:#fff}',
    '.rg-gabim{color:#b3261e;font-size:.82rem;margin:.5rem 0 0;min-height:1.1em}'
  ].join('');
  document.head.appendChild(stil);


  var VAPID = null;  // merret nga serveri

  function nga64(b64) {
    var p = '='.repeat((4 - b64.length % 4) % 4);
    var r = (b64 + p).replace(/-/g, '+').replace(/_/g, '/');
    var q = atob(r), u = new Uint8Array(q.length);
    for (var i = 0; i < q.length; i++) u[i] = q.charCodeAt(i);
    return u;
  }

  function pajtoNjoftimet() {
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) return;
    if (!VAPID) {
      return fetch('/regjistri.php?veprim=celesi').then(function (r) { return r.json(); })
        .then(function (d) { if (d && d.celesi) { VAPID = d.celesi; pajtoNjoftimet(); } })
        .catch(function () {});
    }
    if (!window.isSecureContext) return;
    if (Notification.permission === 'denied') return;
    navigator.serviceWorker.register('/sw.js').then(function (reg) {
      return Notification.requestPermission().then(function (leja) {
        if (leja !== 'granted') return;
        return reg.pushManager.getSubscription().then(function (ekzistuese) {
          return ekzistuese || reg.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: nga64(VAPID)
          });
        });
      });
    }).then(function (pajtimi) {
      if (!pajtimi) return;
      return fetch('/regjistri.php?veprim=pajto', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ pajtimi: pajtimi.toJSON(), faqja: emriFaqes() })
      });
    }).catch(function () {});
  }

  function hapFormen(lidhjaFillestare) {
    var mbi = document.createElement('div');
    mbi.className = 'rg-mbi';
    mbi.setAttribute('role', 'dialog');
    mbi.setAttribute('aria-modal', 'true');
    mbi.setAttribute('aria-labelledby', 'rg-titulli');

    var kuti = document.createElement('div');
    kuti.className = 'rg-kuti';

    var h = document.createElement('h3');
    h.id = 'rg-titulli';
    h.textContent = 'Shkruani çfarë ka pajisja';

    var nen = document.createElement('p');
    nen.className = 'rg-nen';
    nen.textContent = 'Ky mesazh hapet te WhatsApp-i gati. Sa më saktë modeli, aq më i saktë çmimi që ju themi.';

    var lModeli = document.createElement('label');
    lModeli.setAttribute('for', 'rg-modeli');
    lModeli.textContent = 'Marka dhe modeli';
    var iModeli = document.createElement('input');
    iModeli.id = 'rg-modeli';
    iModeli.placeholder = 'p.sh. Brother DCP-L2552DW';
    iModeli.autocomplete = 'off';

    var lTel = document.createElement('label');
    lTel.setAttribute('for', 'rg-telefoni');
    lTel.textContent = 'Numri juaj';
    var iTel = document.createElement('input');
    iTel.id = 'rg-telefoni';
    iTel.inputMode = 'tel';
    iTel.placeholder = '069 xxx xxxx';
    iTel.autocomplete = 'tel';

    var pranim = document.createElement('label');
    pranim.className = 'rg-pranim';
    var cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.id = 'rg-oferta';
    cb.checked = true;
    var sp = document.createElement('span');
    sp.textContent = 'Dua të marr oferta për pajisjen time herë pas here.';
    pranim.append(cb, sp);

    var gabim = document.createElement('p');
    gabim.className = 'rg-gabim';
    gabim.setAttribute('aria-live', 'polite');
    gabim.setAttribute('aria-atomic', 'true');
    iModeli.setAttribute('aria-describedby', 'rg-gabimi');
    iTel.setAttribute('aria-describedby', 'rg-gabimi');
    gabim.id = 'rg-gabimi';

    var butonat = document.createElement('div');
    butonat.className = 'rg-butonat';
    var vazhdo = document.createElement('button');
    vazhdo.type = 'button';
    vazhdo.className = 'rg-vazhdo';
    vazhdo.textContent = 'Vazhdo te WhatsApp';
    butonat.append(vazhdo);

    kuti.append(h, nen, lModeli, iModeli, lTel, iTel, pranim, gabim, butonat);
    mbi.appendChild(kuti);
    document.body.appendChild(mbi);
    setTimeout(function () { iModeli.focus(); }, 50);

    function mbyll() {
      document.removeEventListener('keydown', nePerdorimTasti);
      mbi.remove();
    }
    function nePerdorimTasti(e) { if (e.key === 'Escape') { mbyll(); } }
    document.addEventListener('keydown', nePerdorimTasti);
    mbi.addEventListener('click', function (e) { if (e.target === mbi) mbyll(); });

    iModeli.oninput = iTel.oninput = function () { gabim.textContent = ''; };

    function shko(teksti) {
      var u = 'https://wa.me/' + NUMRI + (teksti ? '?text=' + encodeURIComponent(teksti) : '');
      window.open(u, '_blank', 'noopener');
      mbyll();
    }

    vazhdo.onclick = function () {
      var modeli = iModeli.value.trim();
      var tel = iTel.value.trim();
      if (!modeli) {
        gabim.textContent = 'Shkruani markën dhe modelin, që t’ju themi çmimin e saktë.';
        iModeli.focus();
        return;
      }
      if (tel.replace(/\D/g, '').length < 8) {
        gabim.textContent = 'Shkruani numrin tuaj që t’ju kthejmë përgjigje edhe nëse bie lidhja.';
        iTel.focus();
        return;
      }
      vazhdo.disabled = true;
      vazhdo.textContent = 'Po hapet…';
      var trup = JSON.stringify({
        telefoni: tel,
        modeli: modeli,
        pajisja: pajisjaENjesise(),
        faqja: emriFaqes(),
        oferta_ok: cb.checked ? 1 : 0
      });
      var mesazhi = 'Përshëndetje! Po shkruaj nga teknoservis.al (' + emriFaqes() + ').\n\n'
        + (modeli ? 'Pajisja: ' + modeli + '\n' : '') + 'Problemi: ';
      var u = API;
      var derguar = false;
      try {
        if (navigator.sendBeacon) {
          derguar = navigator.sendBeacon(u, new Blob([trup], { type: 'application/json' }));
        }
      } catch (e) { derguar = false; }
      if (!derguar) {
        fetch(u, { method: 'POST', headers: { 'content-type': 'application/json' }, body: trup,
          keepalive: true }).catch(function () {});
      }
      if (cb.checked) pajtoNjoftimet();
      setTimeout(function () { shko(mesazhi); }, 120);
    };
  }

  function lidh() {
    var lidhjet = document.querySelectorAll('a[href*="wa.me/"]:not([data-rg])');
    Array.prototype.forEach.call(lidhjet, function (a) {
      a.setAttribute('data-rg', '1');
      a.addEventListener('click', function (e) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
        e.preventDefault();
        hapFormen(a.getAttribute('href'));
      });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', lidh);
  } else {
    lidh();
  }
})();
