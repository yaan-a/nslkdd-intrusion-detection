<?php

declare(strict_types=1);

namespace App;

use PDO;

/** Stored prediction results. Every query is scoped to one user. */
final readonly class PredictionRepository
{
    public function __construct(private PDO $pdo)
    {
    }

    /**
     * @param array<string, mixed> $features
     * @param array<string, mixed> $result   response of the inference service
     *
     * @return array<string, mixed>
     */
    public function save(int $userId, ?int $recordId, array $features, array $result): array
    {
        $this->pdo->prepare(
            'INSERT INTO predictions
                (user_id, record_id, prediction, attack_probability, family, features, result, created_at)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?)'
        )->execute([
            $userId,
            $recordId,
            $result['prediction'],
            $result['probabilities'][1],
            $result['family']['prediction'] ?? null,
            json_encode($features, JSON_THROW_ON_ERROR),
            json_encode($result, JSON_THROW_ON_ERROR),
            gmdate('c'),
        ]);

        return $this->find($userId, (int) $this->pdo->lastInsertId());
    }

    /** @return list<array<string, mixed>> the user's 100 most recent predictions */
    public function recent(int $userId): array
    {
        $query = $this->pdo->prepare(
            'SELECT p.id, p.record_id, p.prediction, p.attack_probability, p.family, p.created_at,
                    r.attack_type AS true_attack_type, r.family AS true_family
             FROM predictions p LEFT JOIN records r ON r.id = p.record_id
             WHERE p.user_id = ? ORDER BY p.id DESC LIMIT 100'
        );
        $query->execute([$userId]);

        return array_values(array_map(self::cast(...), $query->fetchAll()));
    }

    /** @return array<string, mixed> */
    public function find(int $userId, int $id): array
    {
        $query = $this->pdo->prepare(
            'SELECT p.id, p.record_id, p.prediction, p.attack_probability, p.family, p.created_at,
                    p.features, p.result, r.attack_type AS true_attack_type, r.family AS true_family
             FROM predictions p LEFT JOIN records r ON r.id = p.record_id
             WHERE p.id = ? AND p.user_id = ?'
        );
        $query->execute([$id, $userId]);
        $row = $query->fetch();
        if (!is_array($row)) {
            throw new ApiException(404, 'Prediction not found.');
        }
        $row['features'] = json_decode($row['features'], true, 8, JSON_THROW_ON_ERROR);
        $row['result'] = json_decode($row['result'], true, 64, JSON_THROW_ON_ERROR);

        return self::cast($row);
    }

    /**
     * @param array<string, mixed> $row
     *
     * @return array<string, mixed>
     */
    private static function cast(array $row): array
    {
        return [
            'id' => (int) $row['id'],
            'record_id' => $row['record_id'] === null ? null : (int) $row['record_id'],
            'attack_probability' => (float) $row['attack_probability'],
        ] + $row;
    }
}
