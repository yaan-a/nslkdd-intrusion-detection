<?php

declare(strict_types=1);

namespace App;

use PDO;

/** PDO connection, schema and catalogue seeding. Works on MariaDB and SQLite (tests). */
final class Database
{
    public static function connect(Config $config): PDO
    {
        return new PDO($config->dbDsn, $config->dbUser, $config->dbPassword, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
        ]);
    }

    /** Create missing tables. Safe to run on every container start. */
    public static function migrate(PDO $pdo): void
    {
        $id = $pdo->getAttribute(PDO::ATTR_DRIVER_NAME) === 'sqlite'
            ? 'INTEGER PRIMARY KEY AUTOINCREMENT'
            : 'INTEGER PRIMARY KEY AUTO_INCREMENT';

        $pdo->exec("CREATE TABLE IF NOT EXISTS users (
            id $id,
            name VARCHAR(100) NOT NULL,
            email VARCHAR(190) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            created_at VARCHAR(25) NOT NULL
        )");
        $pdo->exec('CREATE TABLE IF NOT EXISTS tokens (
            token_hash CHAR(64) PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at VARCHAR(25) NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )');
        $pdo->exec('CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY,
            attack_type VARCHAR(40) NOT NULL,
            family VARCHAR(10) NOT NULL,
            protocol_type VARCHAR(10) NOT NULL,
            service VARCHAR(30) NOT NULL,
            features TEXT NOT NULL
        )');
        $pdo->exec("CREATE TABLE IF NOT EXISTS predictions (
            id $id,
            user_id INTEGER NOT NULL,
            record_id INTEGER NULL,
            prediction VARCHAR(10) NOT NULL,
            attack_probability DOUBLE PRECISION NOT NULL,
            family VARCHAR(10) NULL,
            features TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at VARCHAR(25) NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
        )");
    }

    /**
     * Load the KDDTest+ sample pool into the catalogue if it is empty.
     *
     * @return int number of rows inserted
     */
    public static function seedRecords(PDO $pdo, string $poolFile): int
    {
        $count = $pdo->query('SELECT COUNT(*) FROM records');
        if ($count !== false && (int) $count->fetchColumn() > 0) {
            return 0;
        }

        /** @var array{features: list<string>, samples: list<array{attack_type: string, family: string, values: list<string|int|float>}>} $pool */
        $pool = json_decode((string) file_get_contents($poolFile), true, 64, JSON_THROW_ON_ERROR);
        $insert = $pdo->prepare(
            'INSERT INTO records (id, attack_type, family, protocol_type, service, features)
             VALUES (?, ?, ?, ?, ?, ?)'
        );

        $pdo->beginTransaction();
        foreach ($pool['samples'] as $index => $sample) {
            $features = array_combine($pool['features'], $sample['values']);
            $insert->execute([
                $index + 1,
                $sample['attack_type'],
                $sample['family'],
                $features['protocol_type'],
                $features['service'],
                json_encode($features, JSON_THROW_ON_ERROR),
            ]);
        }
        $pdo->commit();

        return count($pool['samples']);
    }
}
