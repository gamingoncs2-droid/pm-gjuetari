// Pret njoftimet e P&M Servis dhe i shfaq në ekran.
self.addEventListener('install', e => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));

self.addEventListener('push', function (e) {
  var d = { titulli: 'P&M Servis', teksti: '', lidhja: '/' };
  try { if (e.data) d = Object.assign(d, e.data.json()); } catch (x) {
    try { d.teksti = e.data ? e.data.text() : ''; } catch (y) {}
  }
  e.waitUntil(self.registration.showNotification(d.titulli, {
    body: d.teksti,
    icon: '/logo.png',
    badge: '/logo.png',
    tag: d.tag || 'pm-oferta',
    data: { lidhja: d.lidhja || '/' },
    requireInteraction: false
  }));
});

self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  var u = (e.notification.data && e.notification.data.lidhja) || '/';
  e.waitUntil(clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (lista) {
    for (var i = 0; i < lista.length; i++) {
      if (lista[i].url.indexOf(self.location.origin) === 0 && 'focus' in lista[i]) {
        lista[i].navigate(u); return lista[i].focus();
      }
    }
    return clients.openWindow(u);
  }));
});
