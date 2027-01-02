<?php
header('Content-Type: text/plain; charset=utf-8');
echo "php=" . PHP_VERSION . "\n";
echo "sqlite=" . (class_exists('SQLite3') ? 'po' : 'jo') . "\n";
echo "pdo_sqlite=" . (in_array('sqlite', PDO::getAvailableDrivers()) ? 'po' : 'jo') . "\n";
$jashte = __DIR__ . '/../rg_data';
echo "rruga_jashte=" . $jashte . "\n";
echo "mund_te_krijoj=" . (@mkdir($jashte, 0700, true) || is_dir($jashte) ? 'po' : 'jo') . "\n";
echo "shkruhet=" . (is_dir($jashte) && @file_put_contents($jashte . '/prove.txt', 'ok') ? 'po' : 'jo') . "\n";
@unlink($jashte . '/prove.txt');
