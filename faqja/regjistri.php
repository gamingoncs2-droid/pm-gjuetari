<?php
// Regjistri i klientëve — P&M Servis
// Të dhënat rrijnë JASHTË dosjes publike: /home/.../rg_data/regjistri.db
// Askush s'i shkarkon dot nga interneti.

declare(strict_types=1);
session_start();

// Hash-i i fjalëkalimit. Vetë fjalëkalimi nuk gjendet askund këtu.
const HASHI = '$argon2id$v=19$m=65536,t=4,p=1$VlZMWDhvMGJSVEYzMnVLbA$g1jGoA/FODhkUodCD91VQCqzvhLwZs8opNlufeBORhY';

const DOSJA = __DIR__ . '/../rg_data';
const BAZA  = DOSJA . '/regjistri.db';

const PAJISJET = ['printer', 'fotokopje', 'laptop', 'kompjuter', 'kamera', 'skaner', 'tjeter'];
const MARKAT = ['brother', 'hp', 'canon', 'epson', 'xerox', 'ricoh', 'kyocera', 'samsung',
  'lexmark', 'toshiba', 'sharp', 'konica', 'minolta', 'pantum', 'zebra', 'oki', 'lenovo',
  'dell', 'asus', 'acer', 'msi', 'apple', 'huawei', 'fujitsu'];

function baza(): PDO {
    if (!is_dir(DOSJA)) @mkdir(DOSJA, 0700, true);
    $b = new PDO('sqlite:' . BAZA, null, null, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    ]);
    $b->exec('PRAGMA journal_mode=WAL');
    $b->exec('CREATE TABLE IF NOT EXISTS klientet (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telefoni TEXT NOT NULL, pajisja TEXT NOT NULL DEFAULT "printer",
        marka TEXT NOT NULL DEFAULT "", modeli TEXT NOT NULL DEFAULT "",
        problemi TEXT NOT NULL DEFAULT "", faqja TEXT NOT NULL DEFAULT "",
        oferta_ok INTEGER NOT NULL DEFAULT 0, krijuar TEXT NOT NULL,
        shenime TEXT NOT NULL DEFAULT "", UNIQUE(telefoni, modeli))');
    $b->exec('CREATE INDEX IF NOT EXISTS idx_marka ON klientet(marka)');
    $b->exec('CREATE TABLE IF NOT EXISTS pajtimet (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        endpoint TEXT NOT NULL UNIQUE, p256dh TEXT NOT NULL, auth TEXT NOT NULL,
        faqja TEXT NOT NULL DEFAULT "", krijuar TEXT NOT NULL,
        deshtime INTEGER NOT NULL DEFAULT 0)');
    $b->exec('CREATE TABLE IF NOT EXISTS derguar (
        id INTEGER PRIMARY KEY AUTOINCREMENT, klienti INTEGER NOT NULL,
        teksti TEXT NOT NULL, kur TEXT NOT NULL)');
    return $b;
}

function celesiIDergesave(): string {
    $rr = DOSJA . '/celesi.txt';
    if (!is_dir(DOSJA)) @mkdir(DOSJA, 0700, true);
    if (!is_file($rr)) {
        @file_put_contents($rr, bin2hex(random_bytes(24)));
        @chmod($rr, 0600);
    }
    return trim((string)@file_get_contents($rr));
}

function pastro($v, int $gjat): string {
    $s = is_scalar($v) ? (string)$v : '';
    $s = preg_replace('/[\x00-\x1f\x7f]/u', ' ', $s) ?? '';
    return mb_substr(trim($s), 0, $gjat);
}

function normoTelefonin(string $t): string {
    $sh = preg_replace('/\D/', '', $t) ?? '';
    if (str_starts_with($sh, '00355')) $sh = substr($sh, 5);
    elseif (str_starts_with($sh, '355')) $sh = substr($sh, 3);
    if (str_starts_with($sh, '0')) $sh = substr($sh, 1);
    return '355' . $sh;
}

function telefoniOk(string $t): bool {
    $n = strlen(preg_replace('/\D/', '', $t) ?? '');
    return $n >= 8 && $n <= 15;
}

function markaNga(string $teksti): string {
    $t = mb_strtolower($teksti);
    if (str_contains($t, 'macbook')) return 'apple';
    foreach (MARKAT as $m) if (str_contains($t, $m)) return $m;
    return '';
}

function ilac(string $s): string { return htmlspecialchars($s, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }

function jep(array $d, int $kod = 200): never {
    http_response_code($kod);
    header('Content-Type: application/json; charset=utf-8');
    echo json_encode($d, JSON_UNESCAPED_UNICODE);
    exit;
}

function hyreBrenda(): bool { return !empty($_SESSION['rg_hyre']); }


// ---------------------------------------------------- dërgimi i njoftimeve
// RFC 8291 (aes128gcm) + VAPID. Çelësat prodhohen vetë dhe rrijnë te rg_data.

function b64u(string $s): string { return rtrim(strtr(base64_encode($s), '+/', '-_'), '='); }
function nga64u(string $s): string {
    return base64_decode(strtr($s, '-_', '+/') . str_repeat('=', (4 - strlen($s) % 4) % 4));
}

function vapidCelesat(): array {
    $rr = DOSJA . '/vapid.json';
    if (!is_dir(DOSJA)) @mkdir(DOSJA, 0700, true);
    if (is_file($rr)) {
        $d = json_decode((string)@file_get_contents($rr), true);
        if (is_array($d) && !empty($d['pub']) && !empty($d['priv'])) return $d;
    }
    $k = openssl_pkey_new(['curve_name' => 'prime256v1', 'private_key_type' => OPENSSL_KEYTYPE_EC]);
    $d = openssl_pkey_get_details($k);
    $pub = "\x04" . str_pad($d['ec']['x'], 32, "\0", STR_PAD_LEFT) . str_pad($d['ec']['y'], 32, "\0", STR_PAD_LEFT);
    $out = ['pub' => b64u($pub), 'priv' => b64u(str_pad($d['ec']['d'], 32, "\0", STR_PAD_LEFT))];
    @file_put_contents($rr, json_encode($out));
    @chmod($rr, 0600);
    return $out;
}

function celesiNgaVlerat(string $x, string $y, ?string $d = null) {
    $seq = "\x30\x59\x30\x13\x06\x07\x2a\x86\x48\xce\x3d\x02\x01"
         . "\x06\x08\x2a\x86\x48\xce\x3d\x03\x01\x07\x03\x42\x00\x04" . $x . $y;
    if ($d === null) {
        return openssl_pkey_get_public("-----BEGIN PUBLIC KEY-----\n"
            . chunk_split(base64_encode($seq), 64, "\n") . "-----END PUBLIC KEY-----\n");
    }
    $priv = "\x30\x77\x02\x01\x01\x04\x20" . $d
          . "\xa0\x0a\x06\x08\x2a\x86\x48\xce\x3d\x03\x01\x07"
          . "\xa1\x44\x03\x42\x00\x04" . $x . $y;
    return openssl_pkey_get_private("-----BEGIN EC PRIVATE KEY-----\n"
        . chunk_split(base64_encode($priv), 64, "\n") . "-----END EC PRIVATE KEY-----\n");
}

function nenshkrimiJose(string $der): string {
    // DER (r,s) -> 64 bajt të rrafshët, siç i do JWS-ja
    $o = 3 + (ord($der[3]) > 0x80 ? 1 : 0);
    $gjr = ord($der[$o]); $r = substr($der, $o + 1, $gjr);
    $o2 = $o + 1 + $gjr + 1; $gjs = ord($der[$o2]); $s = substr($der, $o2 + 1, $gjs);
    $r = str_pad(ltrim($r, "\0"), 32, "\0", STR_PAD_LEFT);
    $s = str_pad(ltrim($s, "\0"), 32, "\0", STR_PAD_LEFT);
    return $r . $s;
}

function vapidKoka(string $endpoint): string {
    $v = vapidCelesat();
    $u = parse_url($endpoint);
    $aud = $u['scheme'] . '://' . $u['host'];
    $koka = b64u(json_encode(['typ' => 'JWT', 'alg' => 'ES256']));
    $trupi = b64u(json_encode(['aud' => $aud, 'exp' => time() + 43200, 'sub' => 'mailto:printertechn@gmail.com']));
    $pub = nga64u($v['pub']);
    $k = celesiNgaVlerat(substr($pub, 1, 32), substr($pub, 33, 32), nga64u($v['priv']));
    openssl_sign("$koka.$trupi", $der, $k, OPENSSL_ALGO_SHA256);
    return 'vapid t=' . $koka . '.' . $trupi . '.' . b64u(nenshkrimiJose($der)) . ', k=' . $v['pub'];
}

function fshehTrupin(string $teksti, string $p256dh, string $auth): string {
    $klienti = nga64u($p256dh);
    $authS = nga64u($auth);
    $ef = openssl_pkey_new(['curve_name' => 'prime256v1', 'private_key_type' => OPENSSL_KEYTYPE_EC]);
    $ed = openssl_pkey_get_details($ef);
    $epub = "\x04" . str_pad($ed['ec']['x'], 32, "\0", STR_PAD_LEFT) . str_pad($ed['ec']['y'], 32, "\0", STR_PAD_LEFT);
    $kPub = celesiNgaVlerat(substr($klienti, 1, 32), substr($klienti, 33, 32));
    $ecdh = openssl_pkey_derive($kPub, $ef, 32);
    if ($ecdh === false) throw new RuntimeException('ecdh');

    $prk = hash_hkdf('sha256', $ecdh, 32, "WebPush: info\0" . $klienti . $epub, $authS);
    $kripa = random_bytes(16);
    $cek = hash_hkdf('sha256', $prk, 16, "Content-Encoding: aes128gcm\0", $kripa);
    $nonce = hash_hkdf('sha256', $prk, 12, "Content-Encoding: nonce\0", $kripa);

    $pt = $teksti . "\x02";
    $ct = openssl_encrypt($pt, 'aes-128-gcm', $cek, OPENSSL_RAW_DATA, $nonce, $tag);
    if ($ct === false) throw new RuntimeException('aes');
    return $kripa . pack('N', 4096) . chr(strlen($epub)) . $epub . $ct . $tag;
}

function dergoNjoftimin(string $endpoint, string $p256dh, string $auth, array $permbajtja): int {
    $trupi = fshehTrupin(json_encode($permbajtja, JSON_UNESCAPED_UNICODE), $p256dh, $auth);
    $c = curl_init($endpoint);
    curl_setopt_array($c, [
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => $trupi,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 20,
        CURLOPT_HTTPHEADER => [
            'Authorization: ' . vapidKoka($endpoint),
            'Content-Encoding: aes128gcm',
            'Content-Type: application/octet-stream',
            'TTL: 86400',
            'Urgency: normal',
        ],
    ]);
    curl_exec($c);
    $kod = (int)curl_getinfo($c, CURLINFO_HTTP_CODE);
    curl_close($c);
    return $kod;
}

// ---------------------------------------------------------------- ruajtja
// Thirret nga vetë sajti (origjinë e njëjtë), pa fjalëkalim.
if (($_GET['veprim'] ?? '') === 'ruaj' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $trup = json_decode(file_get_contents('php://input') ?: '', true);
    if (!is_array($trup)) jep(['gabim' => 'trup i pavlefshëm'], 400);

    $telefoni = pastro($trup['telefoni'] ?? '', 24);
    if (!telefoniOk($telefoni)) jep(['gabim' => 'numër i pavlefshëm'], 400);

    $modeli   = pastro($trup['modeli'] ?? '', 80);
    $pajisja  = in_array($trup['pajisja'] ?? '', PAJISJET, true) ? $trup['pajisja'] : 'printer';
    $problemi = pastro($trup['problemi'] ?? '', 300);
    $faqja    = pastro($trup['faqja'] ?? '', 120);
    $oferta   = !empty($trup['oferta_ok']) ? 1 : 0;

    try {
        $b = baza();
        $q = $b->prepare('INSERT INTO klientet
            (telefoni,pajisja,marka,modeli,problemi,faqja,oferta_ok,krijuar)
            VALUES (?,?,?,?,?,?,?,?)
            ON CONFLICT(telefoni,modeli) DO UPDATE SET
              problemi = excluded.problemi,
              faqja = excluded.faqja,
              oferta_ok = excluded.oferta_ok,
              marka = CASE WHEN excluded.marka <> "" THEN excluded.marka ELSE klientet.marka END');
        $q->execute([normoTelefonin($telefoni), $pajisja, markaNga($modeli . ' ' . $problemi),
            $modeli, $problemi, $faqja, $oferta, gmdate('c')]);
    } catch (Throwable $e) {
        jep(['gabim' => 'nuk u ruajt'], 500);
    }
    jep(['ok' => true]);
}

if (($_GET['veprim'] ?? '') === 'celesi') {
    jep(['celesi' => vapidCelesat()['pub']]);
}

// ------------------------------------------------------- njoftimet (pajtimi)
// Nga vetë sajti, pa fjalëkalim.
if (($_GET['veprim'] ?? '') === 'pajto' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $t = json_decode(file_get_contents('php://input') ?: '', true);
    $pj = is_array($t) ? ($t['pajtimi'] ?? null) : null;
    $ep = is_array($pj) ? (string)($pj['endpoint'] ?? '') : '';
    $k  = is_array($pj) ? ($pj['keys'] ?? []) : [];
    if (!$ep || !str_starts_with($ep, 'https://') || strlen($ep) > 600
        || empty($k['p256dh']) || empty($k['auth'])) {
        jep(['gabim' => 'pajtim i pavlefshëm'], 400);
    }
    try {
        $q = baza()->prepare('INSERT INTO pajtimet (endpoint,p256dh,auth,faqja,krijuar)
            VALUES (?,?,?,?,?) ON CONFLICT(endpoint) DO UPDATE SET
              p256dh = excluded.p256dh, auth = excluded.auth, deshtime = 0');
        $q->execute([$ep, pastro($k['p256dh'], 200), pastro($k['auth'], 80),
            pastro($t['faqja'] ?? '', 120), gmdate('c')]);
        jep(['ok' => true]);
    } catch (Throwable $e) { jep(['gabim' => 'nuk u ruajt'], 500); }
}

// Lexohet nga dërguesi automatik, me çelësin e vet. Nuk varet nga sesioni.
if (in_array($_GET['veprim'] ?? '', ['pajtimet', 'hiqpajtimin'], true)) {
    $celesi = celesiIDergesave();
    $dhene = (string)($_SERVER['HTTP_X_CELESI'] ?? '');
    if ($celesi === '' || strlen($dhene) !== strlen($celesi) || !hash_equals($celesi, $dhene)) {
        jep(['gabim' => 'pa çelës'], 401);
    }
    try {
        $b = baza();
        if (($_GET['veprim'] ?? '') === 'pajtimet') {
            jep(['pajtimet' => $b->query('SELECT id,endpoint,p256dh,auth FROM pajtimet WHERE deshtime < 3')->fetchAll()]);
        }
        $t = json_decode(file_get_contents('php://input') ?: '', true);
        $id = isset($t['id']) ? (int)$t['id'] : 0;
        if ($id < 1) jep(['gabim' => 'pa id'], 400);
        if (!empty($t['fshije'])) $b->prepare('DELETE FROM pajtimet WHERE id = ?')->execute([$id]);
        else $b->prepare('UPDATE pajtimet SET deshtime = deshtime + 1 WHERE id = ?')->execute([$id]);
        jep(['ok' => true]);
    } catch (Throwable $e) { jep(['gabim' => 'deshtoi'], 500); }
}

// ---------------------------------------------------------------- hyrja
if (($_POST['veprim'] ?? '') === 'hyr') {
    $fjala = (string)($_POST['fjalekalimi'] ?? '');
    usleep(400000); // e ngadalëson provën me radhë
    if (password_verify($fjala, HASHI)) {
        session_regenerate_id(true);
        $_SESSION['rg_hyre'] = true;
        header('Location: regjistri.php');
        exit;
    }
    $gabimHyrjeje = 'Fjalëkalim i gabuar.';
}

if (($_GET['veprim'] ?? '') === 'dil') {
    $_SESSION = [];
    session_destroy();
    header('Location: regjistri.php');
    exit;
}

if (!hyreBrenda()) {
    if (($_GET['veprim'] ?? '') !== '') jep(['gabim' => 'pa hyrje'], 401);
    http_response_code(401);
    header('Content-Type: text/html; charset=utf-8');
    ?><!doctype html><html lang="sq"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>Regjistri</title>
    <style>body{font-family:system-ui,sans-serif;background:#f6f7f9;margin:0;display:grid;place-items:center;
    min-height:100vh;padding:1rem}form{background:#fff;padding:1.5rem;border-radius:14px;width:100%;max-width:320px;
    box-shadow:0 2px 14px rgba(0,0,0,.07)}h1{font-size:1.05rem;margin:0 0 1rem}
    input{width:100%;padding:.7rem;border:1px solid #d6d9de;border-radius:9px;font-size:16px;box-sizing:border-box}
    button{width:100%;margin-top:.8rem;padding:.75rem;border:0;border-radius:9px;background:#111;color:#fff;
    font-size:1rem;font-weight:600}.g{color:#b3261e;font-size:.85rem;margin:.6rem 0 0}</style></head><body>
    <form method="post"><h1>Regjistri i klientëve</h1>
    <input type="hidden" name="veprim" value="hyr">
    <input type="password" name="fjalekalimi" placeholder="Fjalëkalimi" autocomplete="current-password" required autofocus>
    <button type="submit">Hyr</button>
    <?php if (!empty($gabimHyrjeje)) echo '<p class="g">' . ilac($gabimHyrjeje) . '</p>'; ?>
    </form></body></html><?php
    exit;
}

// ---------------------------------------------------------------- brenda
if (($_GET['veprim'] ?? '') === 'lista') {
    $kushte = []; $args = [];
    if ($m = pastro($_GET['marka'] ?? '', 30))   { $kushte[] = 'marka = ?';   $args[] = $m; }
    if ($p = pastro($_GET['pajisja'] ?? '', 20)) { $kushte[] = 'pajisja = ?'; $args[] = $p; }
    if ($k = pastro($_GET['kerko'] ?? '', 60)) {
        $kushte[] = '(modeli LIKE ? OR telefoni LIKE ? OR problemi LIKE ?)';
        array_push($args, "%$k%", "%$k%", "%$k%");
    }
    if (($_GET['oferta'] ?? '') === '1') $kushte[] = 'oferta_ok = 1';
    $ku = $kushte ? 'WHERE ' . implode(' AND ', $kushte) : '';
    try {
        $b = baza();
        $q = $b->prepare("SELECT * FROM klientet $ku ORDER BY krijuar DESC LIMIT 500");
        $q->execute($args);
        $klientet = $q->fetchAll();
        $markat = $b->query('SELECT marka, COUNT(*) sa FROM klientet WHERE marka <> "" GROUP BY marka ORDER BY sa DESC')->fetchAll();
        $pajtimtare = (int)$b->query('SELECT COUNT(*) FROM pajtimet WHERE deshtime < 3')->fetchColumn();
        jep(['klientet' => $klientet, 'markat' => $markat, 'pajtimtare' => $pajtimtare]);
    } catch (Throwable $e) { jep(['gabim' => 'nuk u lexua'], 500); }
}

if (($_GET['veprim'] ?? '') === 'shto' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $t = json_decode(file_get_contents('php://input') ?: '', true);
    if (!is_array($t) || !telefoniOk(pastro($t['telefoni'] ?? '', 24))) jep(['gabim' => 'numër i pavlefshëm'], 400);
    $modeli = pastro($t['modeli'] ?? '', 80);
    $pajisja = in_array($t['pajisja'] ?? '', PAJISJET, true) ? $t['pajisja'] : 'printer';
    try {
        $q = baza()->prepare('INSERT INTO klientet
            (telefoni,pajisja,marka,modeli,problemi,faqja,oferta_ok,krijuar,shenime)
            VALUES (?,?,?,?,?,?,?,?,?)
            ON CONFLICT(telefoni,modeli) DO UPDATE SET
              problemi = excluded.problemi, oferta_ok = excluded.oferta_ok');
        $q->execute([normoTelefonin(pastro($t['telefoni'] ?? '', 24)), $pajisja, markaNga($modeli),
            $modeli, pastro($t['problemi'] ?? '', 300), 'banak',
            !empty($t['oferta_ok']) ? 1 : 0, gmdate('c'), pastro($t['shenime'] ?? '', 200)]);
        jep(['ok' => true]);
    } catch (Throwable $e) { jep(['gabim' => 'nuk u ruajt'], 500); }
}

if (($_GET['veprim'] ?? '') === 'shenoderguar' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $t = json_decode(file_get_contents('php://input') ?: '', true);
    $id = isset($t['id']) ? (int)$t['id'] : 0;
    if ($id < 1) jep(['gabim' => 'pa id'], 400);
    try {
        $q = baza()->prepare('INSERT INTO derguar (klienti,teksti,kur) VALUES (?,?,?)');
        $q->execute([$id, pastro($t['teksti'] ?? '', 400), gmdate('c')]);
        jep(['ok' => true]);
    } catch (Throwable $e) { jep(['gabim' => 'nuk u shënua'], 500); }
}

if (($_GET['veprim'] ?? '') === 'njofto' && $_SERVER['REQUEST_METHOD'] === 'POST') {
    $t = json_decode(file_get_contents('php://input') ?: '', true);
    $titulli = pastro($t['titulli'] ?? 'P&M Servis', 60);
    $teksti  = pastro($t['teksti'] ?? '', 300);
    if ($teksti === '') jep(['gabim' => 'teksti është bosh'], 400);
    $lidhja  = pastro($t['lidhja'] ?? '/', 120);
    if (!str_starts_with($lidhja, '/')) $lidhja = '/';
    try {
        $b = baza();
        $lista = $b->query('SELECT id,endpoint,p256dh,auth FROM pajtimet WHERE deshtime < 3')->fetchAll();
        $ok = 0; $hequr = 0; $deshtuan = 0;
        foreach ($lista as $pj) {
            try {
                $kod = dergoNjoftimin($pj['endpoint'], $pj['p256dh'], $pj['auth'],
                    ['titulli' => $titulli, 'teksti' => $teksti, 'lidhja' => $lidhja]);
            } catch (Throwable $e) { $kod = 0; }
            if ($kod >= 200 && $kod < 300) { $ok++; }
            elseif ($kod === 404 || $kod === 410) {
                $b->prepare('DELETE FROM pajtimet WHERE id = ?')->execute([$pj['id']]); $hequr++;
            } else {
                $b->prepare('UPDATE pajtimet SET deshtime = deshtime + 1 WHERE id = ?')->execute([$pj['id']]);
                $deshtuan++;
            }
        }
        jep(['ok' => true, 'derguar' => $ok, 'hequr' => $hequr, 'deshtuan' => $deshtuan, 'gjithsej' => count($lista)]);
    } catch (Throwable $e) { jep(['gabim' => 'dërgimi dështoi'], 500); }
}

header('Content-Type: text/html; charset=utf-8');
?><!doctype html><html lang="sq"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Regjistri i klientëve</title>
<style>
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,sans-serif;background:#f6f7f9;margin:0;color:#14161a;font-size:15px}
header{background:#fff;padding:.9rem 1rem;border-bottom:1px solid #e6e8ec;display:flex;gap:.6rem;align-items:center;position:sticky;top:0;z-index:5}
header h1{font-size:1rem;margin:0;flex:1}
a.dil{font-size:.8rem;color:#6b7280;text-decoration:none}
main{padding:1rem;max-width:760px;margin:0 auto}
.kuti{background:#fff;border:1px solid #e6e8ec;border-radius:12px;padding:1rem;margin-bottom:1rem}
.kuti h2{font-size:.95rem;margin:0 0 .7rem}
label{display:block;font-size:.8rem;color:#6b7280;margin:.5rem 0 .2rem}
input,select,textarea{width:100%;padding:.6rem;border:1px solid #d6d9de;border-radius:9px;font-size:16px;font-family:inherit}
button{padding:.6rem 1rem;border:0;border-radius:9px;background:#111;color:#fff;font-size:.95rem;font-weight:600;cursor:pointer}
.marka{display:inline-block;padding:.35rem .7rem;border:1px solid #d6d9de;border-radius:999px;font-size:.85rem;background:#fff;cursor:pointer;margin:0 .35rem .35rem 0}
.marka[aria-pressed=true]{background:#111;color:#fff;border-color:#111}
.klient{border-top:1px solid #eef0f3;padding:.75rem 0;display:flex;gap:.6rem;align-items:flex-start}
.klient:first-of-type{border-top:0}
.klient .info{flex:1;min-width:0}.klient .m{font-weight:600}
.klient .v{color:#6b7280;font-size:.85rem;margin-top:.15rem;word-break:break-word}
.wa{background:#25d366;color:#fff;text-decoration:none;padding:.45rem .7rem;border-radius:9px;font-size:.85rem;font-weight:600;white-space:nowrap}
.njoftim{padding:.6rem .8rem;border-radius:9px;font-size:.88rem;margin-bottom:.7rem}
.ok{background:#e7f7ed;color:#0b6b33}.jo{background:#fdecea;color:#b3261e}
.bosh{color:#6b7280;padding:1rem 0;text-align:center;font-size:.9rem}
</style></head><body>
<header><h1>Regjistri i klientëve</h1><a class="dil" href="?veprim=dil">Dil</a></header>
<main>
<div id="njoftimi"></div>

<details class="kuti" style="padding:.7rem 1rem">
  <summary style="cursor:pointer;font-size:.88rem;color:#6b7280">Çelësi i dërguesit automatik</summary>
  <p style="font-size:.85rem;color:#14161a;margin:.7rem 0 .3rem">Ky çelës i lejon dërguesit automatik të lexojë kush pret njoftime. Mos ia jep askujt.</p>
  <code style="display:block;word-break:break-all;background:#f6f7f9;padding:.6rem;border-radius:8px;font-size:.8rem"><?= ilac(celesiIDergesave()) ?></code>
</details>

<div class="kuti">
  <h2>Shto klient nga banaku</h2>
  <label for="t">Telefoni</label><input id="t" inputmode="tel" placeholder="069 xxx xxxx">
  <label for="p">Pajisja</label>
  <select id="p"><option value="printer">Printer</option><option value="fotokopje">Fotokopje</option>
  <option value="laptop">Laptop</option><option value="kompjuter">Kompjuter</option>
  <option value="kamera">Kamera</option><option value="skaner">Skaner</option><option value="tjeter">Tjetër</option></select>
  <label for="m">Marka dhe modeli</label><input id="m" placeholder="Brother DCP-L2552DW">
  <label for="sh">Çfarë u bë</label><input id="sh" placeholder="Ndërrim drami">
  <div style="margin-top:.8rem"><button id="shto">Ruaj</button></div>
</div>

<div class="kuti">
  <h2>Kërko dhe dërgo ofertë</h2>
  <div id="markat" style="margin-bottom:.6rem"></div>
  <input id="kerko" placeholder="Kërko model, numër ose problem">
  <label style="display:flex;gap:.5rem;align-items:center;margin-top:.7rem;font-size:.88rem;color:#14161a">
    <input type="checkbox" id="vetemoferta" style="width:auto"> Vetëm ata që pranuan ofertat
  </label>
  <label for="gati">Mesazhe të gatshme</label>
  <select id="gati">
    <option value="">— zgjidh një —</option>
    <option value="arkiv">Dixhitalizim arkivash (zyra me letra)</option>
    <option value="itzyre">Mirëmbajtje IT për zyra</option>
    <option value="qera">Printer me qira — toneri e servisi brenda</option>
    <option value="kontrate">Kontratë mirëmbajtjeje printerash</option>
    <option value="cross">Nuk e dinë që ndreqim edhe PC e laptop</option>
    <option value="tedhena">Rikuperim të dhënash</option>
    <option value="kamera">Kamera sigurie</option>
    <option value="rrjet">Rrjet dhe internet për zyra</option>
    <option value="toner">Toner për modelin e tyre</option>
    <option value="dram">Drami i ka ardhur radha</option>
  </select>
  <label for="oferta">Teksti i ofertës</label>
  <textarea id="oferta" rows="5">Përshëndetje! Jemi P&amp;M Servis.

Nëse keni dhoma ose rafte me dosje letre — kontrata, praktika, arkiv i vjetër — ne i skanojmë, i emërtojmë dhe i bëjmë të kërkueshme, që të gjenden për dy sekonda nga kompjuteri.

Kemi bërë arkiva të mëdha institucionesh. Na shkruani sa dosje keni afërsisht dhe jua themi.

P&amp;M Servis, Rruga 5 Maji, Zogu i Zi.</textarea>
  <p style="font-size:.8rem;color:#6b7280;margin:.4rem 0 0">Nëse shkruan {MODELI}, zëvendësohet vetë me modelin e secilit klient.</p>
  <div style="margin-top:1rem;padding-top:1rem;border-top:1px solid #eef0f3">
    <button id="njofto" style="background:#4169F5">Dërgo njoftim në ekran te të gjithë</button>
    <p style="font-size:.8rem;color:#6b7280;margin:.5rem 0 0">Shkon vetë te kushdo që ka pranuar njoftimet, me një shtypje. Te njoftimi hyjnë dy rreshtat e parë — {MODELI} nuk zëvendësohet këtu.</p>
  </div>
</div>

<div class="kuti">
  <h2>Klientët <span id="sa" style="color:#6b7280;font-weight:400"></span></h2>
  <p style="font-size:.82rem;color:#6b7280;margin:0 0 .6rem" id="pajtimtaret"></p>
  <div id="lista"><p class="bosh">Po ngarkohet…</p></div>
</div>
</main>
<script>
const $ = s => document.querySelector(s);
let markaEZgjedhur = '';
function trego(t, ok) {
  const d = document.createElement('div');
  d.className = 'njoftim ' + (ok ? 'ok' : 'jo');
  d.textContent = t;
  $('#njoftimi').replaceChildren(d);
  setTimeout(() => $('#njoftimi').replaceChildren(), 4000);
}
async function ngarko() {
  const p = new URLSearchParams({ veprim: 'lista' });
  if (markaEZgjedhur) p.set('marka', markaEZgjedhur);
  if ($('#kerko').value.trim()) p.set('kerko', $('#kerko').value.trim());
  if ($('#vetemoferta').checked) p.set('oferta', '1');
  let d;
  try {
    const r = await fetch('regjistri.php?' + p);
    d = await r.json();
    if (d.gabim) throw new Error(d.gabim);
  } catch (e) {
    const x = document.createElement('p'); x.className = 'bosh';
    x.textContent = 'Nuk u lexuan dot: ' + e.message;
    $('#lista').replaceChildren(x); return;
  }
  vizatoMarkat(d.markat || []); vizatoKlientet(d.klientet || []);
  if (typeof d.pajtimtare === 'number') {
    $('#pajtimtaret').textContent = d.pajtimtare
      ? d.pajtimtare + ' veta marrin njoftime automatike në ekran.'
      : 'Askush s\'ka pranuar ende njoftimet në ekran.';
  }
}
function vizatoMarkat(markat) {
  const c = $('#markat'); c.replaceChildren();
  const tg = (emri, vlera, sa) => {
    const b = document.createElement('button');
    b.className = 'marka'; b.type = 'button';
    b.setAttribute('aria-pressed', String(markaEZgjedhur === vlera));
    b.textContent = sa == null ? emri : emri + ' (' + sa + ')';
    b.onclick = () => { markaEZgjedhur = markaEZgjedhur === vlera ? '' : vlera; ngarko(); };
    c.appendChild(b);
  };
  tg('Të gjitha', '');
  markat.forEach(m => tg(m.marka, m.marka, m.sa));
}
function vizatoKlientet(lista) {
  $('#sa').textContent = lista.length ? '· ' + lista.length : '';
  const c = $('#lista'); c.replaceChildren();
  if (!lista.length) {
    const p = document.createElement('p'); p.className = 'bosh';
    p.textContent = 'Asnjë klient këtu ende.'; c.appendChild(p); return;
  }
  for (const k of lista) {
    const rr = document.createElement('div'); rr.className = 'klient';
    const info = document.createElement('div'); info.className = 'info';
    const m = document.createElement('div'); m.className = 'm';
    m.textContent = k.modeli || '(pa model)';
    const v = document.createElement('div'); v.className = 'v';
    v.textContent = [k.telefoni, k.pajisja, k.problemi, (k.krijuar || '').slice(0, 10)]
      .filter(Boolean).join(' · ') + (Number(k.oferta_ok) ? ' · pranon oferta' : '');
    info.append(m, v);
    const a = document.createElement('a');
    a.className = 'wa'; a.textContent = 'Dërgo'; a.target = '_blank'; a.rel = 'noopener';
    a.href = 'https://wa.me/' + k.telefoni + '?text=' +
      encodeURIComponent($('#oferta').value.replaceAll('{MODELI}', k.modeli || 'pajisjen tuaj'));
    a.onclick = () => {
      fetch('regjistri.php?veprim=shenoderguar', { method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ id: Number(k.id), teksti: $('#oferta').value }) }).catch(() => {});
    };
    rr.append(info, a); c.appendChild(rr);
  }
}
$('#shto').onclick = async () => {
  const telefoni = $('#t').value.trim();
  if (telefoni.replace(/\D/g, '').length < 8) { trego('Numri duket i shkurtër.', false); return; }
  $('#shto').disabled = true;
  try {
    const r = await fetch('regjistri.php?veprim=shto', { method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ telefoni, pajisja: $('#p').value, modeli: $('#m').value.trim(),
        problemi: $('#sh').value.trim(), oferta_ok: 1 }) });
    const d = await r.json();
    if (d.gabim) throw new Error(d.gabim);
    trego('U ruajt.', true);
    $('#t').value = ''; $('#m').value = ''; $('#sh').value = '';
    ngarko();
  } catch (e) { trego('Nuk u ruajt: ' + e.message, false); }
  $('#shto').disabled = false;
};
const GATI = {
  arkiv: 'Përshëndetje! Jemi P&M Servis.\n\n'
    + 'Nëse keni dhoma ose rafte me dosje letre — kontrata, praktika, arkiv i vjetër — ne i skanojmë, '
    + 'i emërtojmë dhe i bëjmë të kërkueshme, që të gjenden për dy sekonda nga kompjuteri.\n\n'
    + 'Kemi bërë arkiva të mëdha institucionesh. Na shkruani sa dosje keni afërsisht dhe jua themi.\n\n'
    + 'P&M Servis, Rruga 5 Maji, Zogu i Zi.',
  itzyre: 'Përshëndetje! Për zyra, ne mbajmë gjithçka teknike në një dorë: kompjuterat, printerat, '
    + 'rrjetin, kamerat dhe kopjet rezervë.\n\n'
    + 'Në vend që të kërkoni dikë sa herë prishet diçka, keni një numër dhe një çmim të ditur.\n\n'
    + 'Na shkruani sa pajisje keni dhe jua themi sa ju del në muaj.\n\nP&M Servis, Rruga 5 Maji, Zogu i Zi.',
  qera: 'Përshëndetje! Kemi printera me qira për zyra: toneri, servisi dhe pjesët brenda një pagese mujore.\n\n'
    + 'Nuk blini makinë, nuk blini toner, nuk paguani riparime veç. Kur prishet, e ndërrojmë ne.\n\n'
    + 'Na shkruani sa printoni në muaj dhe jua themi sa ju del.\n\nP&M Servis, Rruga 5 Maji, Zogu i Zi.',
  kontrate: 'Përshëndetje! Për zyra me disa printera a fotokopje, kemi kontratë mirëmbajtjeje: kontroll i '
    + 'rregullt, ndërhyrje kur prishet, dhe çmim i ditur që në fillim — jo faturë surprizë çdo herë.\n\n'
    + 'Na shkruani sa pajisje keni dhe jua themi.\n\nP&M Servis, Rruga 5 Maji, Zogu i Zi.',
  cross: 'Përshëndetje! Jemi P&M Servis, te Rruga 5 Maji, Zogu i Zi.\n\n'
    + 'Shumë klientë na njohin vetëm për printera. Ne ndreqim edhe kompjutera e laptopë, montojmë kamera '
    + 'sigurie, ngremë rrjete zyrash dhe dixhitalizojmë arkiva.\n\n'
    + 'Nëse ju prishet ndonjë pajisje ose ju duhet ndonjë nga këto, na kujtoni. '
    + 'Hapur çdo ditë 08:30–20:30, edhe të dielën 09:00–17:00.',
  tedhena: 'Përshëndetje! Nëse ju ka ndodhur të humbisni dokumente — disku nuk lexohet, kompjuteri nuk ndizet, '
    + 'ose u fshinë pa dashje — mos e përdorni më atë pajisje dhe na sillni sa më shpejt.\n\n'
    + 'Sa më pak të punojë disku pas problemit, aq më shumë nxirret. E shohim dhe ju themi çfarë del.\n\n'
    + 'P&M Servis, Rruga 5 Maji, Zogu i Zi.',
  kamera: 'Përshëndetje! Montojmë kamera sigurie për shtëpi, dyqan, zyrë dhe magazinë, me shikim nga telefoni.\n\n'
    + 'Vijmë, e shohim vendin, ju themi sa kamera duhen dhe sa kushton. Pastaj vendosni ju.\n\n'
    + 'P&M Servis, Rruga 5 Maji, Zogu i Zi.',
  rrjet: 'Përshëndetje! Ngremë rrjete për zyra: kabllim, switch, Wi-Fi që mbulon gjithë ambientin, '
    + 'printim e skanim nga çdo kompjuter, dhe dosje të përbashkëta.\n\n'
    + 'Nëse interneti ju bie ose Wi-Fi nuk kap në një pjesë të zyrës, na shkruani.\n\n'
    + 'P&M Servis, Rruga 5 Maji, Zogu i Zi.',
  toner: 'Përshëndetje! Kemi toner dhe bojra për {MODELI}, me çmim më të mirë se dyqanet.\n\n'
    + 'Nëse ju ka mbaruar ose po mbaron, na shkruani dhe jua themi çmimin menjëherë.\n\n'
    + 'P&M Servis, Rruga 5 Maji, Zogu i Zi. Hapur edhe të dielën.',
  dram: 'Përshëndetje! Drami i {MODELI} harxhohet pas një numri faqesh, dhe juve po i vjen radha.\n\n'
    + 'Nëse kopjet kanë nisur të dalin me vija ose me sfond gri, është ai. E kemi gati dhe e ndërrojmë brenda ditës.\n\n'
    + 'P&M Servis, Rruga 5 Maji, Zogu i Zi.',
};
$('#gati').onchange = () => {
  const v = $('#gati').value;
  if (v && GATI[v]) $('#oferta').value = GATI[v];
};
$('#njofto').onclick = async () => {
  const teksti = $('#oferta').value.trim().split('\n').filter(Boolean).slice(0, 2).join(' ');
  if (!teksti) { trego('Shkruaj tekstin e ofertës së pari.', false); return; }
  if (teksti.includes('{MODELI}')) { trego('Hiq {MODELI} — te njoftimi nuk zëvendësohet.', false); return; }
  $('#njofto').disabled = true;
  const para = $('#njofto').textContent;
  $('#njofto').textContent = 'Po dërgohet…';
  try {
    const r = await fetch('regjistri.php?veprim=njofto', { method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ titulli: 'P&M Servis', teksti: teksti.slice(0, 300), lidhja: '/' }) });
    const d = await r.json();
    if (d.gabim) throw new Error(d.gabim);
    trego('U dërgua te ' + d.derguar + ' nga ' + d.gjithsej + '.' +
      (d.hequr ? ' ' + d.hequr + ' u hoqën se s\'ekzistojnë më.' : ''), true);
    ngarko();
  } catch (e) { trego('Nuk u dërgua: ' + e.message, false); }
  $('#njofto').disabled = false;
  $('#njofto').textContent = para;
};
let afati;
$('#kerko').oninput = () => { clearTimeout(afati); afati = setTimeout(ngarko, 300); };
$('#vetemoferta').onchange = ngarko;
ngarko();
</script></body></html>
