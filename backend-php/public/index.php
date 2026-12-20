<?php

declare(strict_types=1);

use App\ApiFactory;
use App\Config;
use App\Database;
use App\MlClient;
use GuzzleHttp\Client;

require __DIR__ . '/../vendor/autoload.php';

$config = Config::fromEnv();
$http = new Client(['base_uri' => $config->mlServiceUrl . '/', 'connect_timeout' => 3, 'timeout' => 30]);

try {
    $pdo = Database::connect($config);
} catch (PDOException $e) {
    error_log('Database unavailable: ' . $e->getMessage());
    http_response_code(503);
    header('Content-Type: application/json');
    echo '{"error":"The database is unavailable."}';
    exit;
}

ApiFactory::create($config, $pdo, new MlClient($http))->run();
