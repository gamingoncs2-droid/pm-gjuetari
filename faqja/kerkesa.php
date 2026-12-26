<?php
/**
 * teknoservis.al — pranues i formularit të kontaktit.
 * Punon në cPanel me PHP standard, pa biblioteka.
 *
 * Konfigurimi: ndrysho $TO nëse do adresë tjetër marrëseje.
 */
declare(strict_types=1);

$TO      = 'Printertechn@gmail.com';
$SUBJECT = 'Kërkesë e re nga teknoservis.al';
$THANKS  = '/faleminderit/';
$FAILED  = '/kontakt/?gabim=1';

header('X-Content-Type-Options: nosniff');

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Location: /kontakt/', true, 303);
    exit;
}

/** Pastron tekstin dhe heq çdo përpjekje për header injection. */
function clean(string $v, int $max = 2000): string {
    $v = str_replace(["\r", "\n", "%0a", "%0d"], ' ', $v);
    $v = trim(strip_tags($v));
    return mb_substr($v, 0, $max);
}
function cleanMultiline(string $v, int $max = 4000): string {
    $v = trim(strip_tags($v));
    return mb_substr($v, 0, $max);
}

// --- grackë për robotët: fusha "faksi" është e fshehur dhe duhet bosh ---
if (!empty($_POST['faksi'] ?? '')) {
    header('Location: ' . $THANKS, true, 303);
    exit;
}

// --- dërgimi më i shpejtë se 3 sekonda pas hapjes = robot ---
$ts = (int) ($_POST['ts'] ?? 0);
if ($ts > 0 && (time() - $ts) < 3) {
    header('Location: ' . $THANKS, true, 303);
    exit;
}

$emri    = clean($_POST['emri'] ?? '', 120);
$tel     = clean($_POST['tel'] ?? '', 40);
$email   = clean($_POST['email'] ?? '', 160);
$pajisja = clean($_POST['pajisja'] ?? '', 160);
$mesazhi = cleanMultiline($_POST['mesazhi'] ?? '');
$nga     = clean($_POST['nga'] ?? 'kontakt', 120);

$gabime = [];
if ($emri === '')                      $gabime[] = 'emri';
if ($tel === '' && $email === '')      $gabime[] = 'kontakti';
if ($mesazhi === '')                   $gabime[] = 'mesazhi';
if ($email !== '' && !filter_var($email, FILTER_VALIDATE_EMAIL)) $gabime[] = 'email';

if ($gabime) {
    header('Location: ' . $FAILED . '#formulari', true, 303);
    exit;
}

$ip = $_SERVER['REMOTE_ADDR'] ?? '-';
$ua = clean($_SERVER['HTTP_USER_AGENT'] ?? '-', 200);

$trupi = "Kërkesë e re nga teknoservis.al\n"
       . str_repeat('-', 46) . "\n"
       . "Emri:     $emri\n"
       . "Telefon:  " . ($tel ?: '-') . "\n"
       . "Email:    " . ($email ?: '-') . "\n"
       . "Pajisja:  " . ($pajisja ?: '-') . "\n"
       . "Nga faqja: $nga\n"
       . str_repeat('-', 46) . "\n\n"
       . $mesazhi . "\n\n"
       . str_repeat('-', 46) . "\n"
       . "Data: " . date('Y-m-d H:i:s') . "\n"
       . "IP:   $ip\n"
       . "UA:   $ua\n";

$domain  = $_SERVER['HTTP_HOST'] ?? 'teknoservis.al';
$headers = [
    'From: Faqja teknoservis.al <no-reply@' . $domain . '>',
    'Content-Type: text/plain; charset=UTF-8',
    'X-Mailer: PHP/' . phpversion(),
];
if ($email !== '') {
    $headers[] = 'Reply-To: ' . $email;
}

$ok = @mail($TO, '=?UTF-8?B?' . base64_encode($SUBJECT) . '?=', $trupi, implode("\r\n", $headers));

// Kopje lokale, që asnjë kërkesë të mos humbasë edhe nëse mail() dështon.
$log = __DIR__ . '/kerkesa-log.txt';
@file_put_contents($log, $trupi . "\nSTATUSI: " . ($ok ? 'u dërgua' : 'DËSHTOI') . "\n\n\n", FILE_APPEND | LOCK_EX);

header('Location: ' . ($ok ? $THANKS : $THANKS) . '?ref=' . rawurlencode($nga), true, 303);
exit;
