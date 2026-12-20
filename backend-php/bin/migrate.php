<?php

/** Waits for the database, creates missing tables and seeds the record catalogue. */

declare(strict_types=1);

use App\Config;
use App\Database;

require __DIR__ . '/../vendor/autoload.php';

$config = Config::fromEnv();
$pdo = null;
for ($attempt = 1; $pdo === null; $attempt++) {
    try {
        $pdo = Database::connect($config);
    } catch (PDOException $e) {
        if ($attempt >= 30) {
            fwrite(STDERR, 'Database unavailable: ' . $e->getMessage() . PHP_EOL);
            exit(1);
        }
        sleep(2);
    }
}

Database::migrate($pdo);
$added = Database::seedRecords($pdo, __DIR__ . '/../data/records.json');
echo "Database ready; $added catalogue records added.", PHP_EOL;
