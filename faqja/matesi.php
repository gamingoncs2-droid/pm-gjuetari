<?php
/**
 * teknoservis.al — matësi i klikimeve "Telefono" dhe "WhatsApp".
 *
 * Pse këtu e jo te Cloudflare: serveri ynë e mban PHP-në, ndaj matja
 * bëhet pa çelësa, pa palë të tretë dhe pa asgjë që mund të skadojë.
 *
 * Çfarë ruan: ngjarjen (telefon apo WhatsApp), cilën faqe e bëri njeriun
 * të klikojë, dhe nga cili vend i faqes. Asgjë për personin — pa IP,
 * pa emër, pa gjurmë. Ne duam të dimë cila faqe sjell punë, jo kush është.
 *
 * Skedari i të dhënave rri NJË NIVEL MBI rrënjën e faqes, që të mos
 * hapet dot nga interneti.
 *
 * Raporti:  /matesi.php?raport=ÇELËSI
 */
declare(strict_types=1);

const CELESI_I_RAPORTIT = 'pm7k3q9x2vhtm4';   // vetëm për të parë numrat
const NGJARJET_E_LEJUARA = ['klik_telefon', 'klik_whatsapp'];
const MADHESIA_MAX = 5242880;                  // 5 MB, që të mos rritet pa fund

header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');

function skedari(): ?string
{
    // Mbi rrënjën e faqes: i paarritshëm nga interneti.
    $lart = dirname(__DIR__) . '/pm-klikimet.csv';
    if (@is_writable(dirname($lart))) {
        return $lart;
    }
    // Nëse s'bëhet, matja thjesht nuk ndodh. S'prishim asgjë për këtë.
    return null;
}

function pastro(string $x, int $gjatesia): string
{
    $x = preg_replace('/[^a-zA-Z0-9\/\-_\.]/', '', $x) ?? '';
    return substr($x, 0, $gjatesia);
}

// ───────────────────────── Raporti ─────────────────────────
if (($_GET['raport'] ?? '') !== '') {
    if (!hash_equals(CELESI_I_RAPORTIT, (string) $_GET['raport'])) {
        http_response_code(404);
        exit;
    }
    header('Content-Type: text/plain; charset=utf-8');

    $f = skedari();
    if ($f === null || !is_file($f)) {
        echo "Ende asnjë klikim i regjistruar.\n";
        exit;
    }

    $sipas_faqes = [];
    $sipas_dites = [];
    $sipas_llojit = [];
    $gjithsej = 0;

    $fh = fopen($f, 'r');
    while (($rresht = fgetcsv($fh)) !== false) {
        if (count($rresht) < 4) {
            continue;
        }
        [$koha, $ngjarja, $faqja, $vendi] = $rresht;
        $dita = substr((string) $koha, 0, 10);
        $sipas_faqes[$faqja] = ($sipas_faqes[$faqja] ?? 0) + 1;
        $sipas_dites[$dita] = ($sipas_dites[$dita] ?? 0) + 1;
        $sipas_llojit[$ngjarja] = ($sipas_llojit[$ngjarja] ?? 0) + 1;
        $gjithsej++;
    }
    fclose($fh);

    echo "MATËSI I KLIKIMEVE — teknoservis.al\n";
    echo str_repeat('=', 46) . "\n\n";
    echo "Klikime gjithsej: {$gjithsej}\n\n";

    echo "── Sipas llojit ──\n";
    arsort($sipas_llojit);
    foreach ($sipas_llojit as $k => $v) {
        $emri = $k === 'klik_telefon' ? 'Telefono' : 'WhatsApp';
        echo sprintf("  %-10s %5d\n", $emri, $v);
    }

    echo "\n── Cila faqe e bën njeriun të marrë në telefon ──\n";
    arsort($sipas_faqes);
    $n = 0;
    foreach ($sipas_faqes as $k => $v) {
        echo sprintf("  %5d   %s\n", $v, $k === '' ? '/' : $k);
        if (++$n >= 30) {
            break;
        }
    }

    echo "\n── 14 ditët e fundit ──\n";
    krsort($sipas_dites);
    $n = 0;
    foreach ($sipas_dites as $k => $v) {
        echo sprintf("  %s  %4d\n", $k, $v);
        if (++$n >= 14) {
            break;
        }
    }
    exit;
}

// ───────────────────────── Regjistrimi ─────────────────────────
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    http_response_code(405);
    exit;
}

// Vetëm nga faqja jonë. Nuk është mur i pakalueshëm, po i heq zhurmat.
$origjina = $_SERVER['HTTP_ORIGIN'] ?? '';
$referuesi = $_SERVER['HTTP_REFERER'] ?? '';
$e_jona = static function (string $u): bool {
    return $u === '' || str_contains($u, 'teknoservis.al');
};
if (!$e_jona($origjina) || !$e_jona($referuesi)) {
    http_response_code(204);
    exit;
}

$trupi = file_get_contents('php://input', false, null, 0, 2048);
$te_dhenat = json_decode((string) $trupi, true);
if (!is_array($te_dhenat)) {
    http_response_code(204);
    exit;
}

$ngjarja = (string) ($te_dhenat['ngjarja'] ?? '');
if (!in_array($ngjarja, NGJARJET_E_LEJUARA, true)) {
    http_response_code(204);
    exit;
}

$faqja = pastro((string) ($te_dhenat['faqja'] ?? ''), 120);
$vendi = pastro((string) ($te_dhenat['vendi'] ?? ''), 40);

$f = skedari();
if ($f !== null && (!is_file($f) || filesize($f) < MADHESIA_MAX)) {
    $fh = @fopen($f, 'a');
    if ($fh) {
        if (flock($fh, LOCK_EX)) {
            fputcsv($fh, [gmdate('Y-m-d H:i:s'), $ngjarja, $faqja, $vendi]);
            flock($fh, LOCK_UN);
        }
        fclose($fh);
    }
}

http_response_code(204);
