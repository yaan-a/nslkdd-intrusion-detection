<?php

declare(strict_types=1);

namespace App;

use PDO;

/** Read-only catalogue of real KDDTest+ connections. */
final readonly class RecordRepository
{
    public const array FAMILIES = ['normal', 'DoS', 'Probe', 'R2L', 'U2R'];
    private const int PER_PAGE = 20;

    public function __construct(private PDO $pdo)
    {
    }

    /**
     * @param array<mixed> $query family, search and page
     *
     * @return array{items: list<array<string, mixed>>, total: int, page: int, per_page: int}
     */
    public function search(array $query): array
    {
        $family = is_string($query['family'] ?? null) ? $query['family'] : '';
        $search = is_string($query['search'] ?? null) ? trim($query['search']) : '';
        $page = min(10_000, max(1, is_numeric($query['page'] ?? null) ? (int) $query['page'] : 1));

        $where = [];
        $values = [];
        if ($family !== '') {
            if (!in_array($family, self::FAMILIES, true)) {
                throw new ApiException(422, 'Invalid filter', ['family: must be one of ' . implode(', ', self::FAMILIES)]);
            }
            $where[] = 'family = ?';
            $values[] = $family;
        }
        if ($search !== '') {
            $where[] = '(attack_type LIKE ? OR service LIKE ?)';
            array_push($values, "%$search%", "%$search%");
        }
        $filter = $where === [] ? '' : ' WHERE ' . implode(' AND ', $where);

        $count = $this->pdo->prepare('SELECT COUNT(*) FROM records' . $filter);
        $count->execute($values);
        $items = $this->pdo->prepare(sprintf(
            'SELECT id, attack_type, family, protocol_type, service FROM records%s ORDER BY id LIMIT %d OFFSET %d',
            $filter,
            self::PER_PAGE,
            ($page - 1) * self::PER_PAGE,
        ));
        $items->execute($values);

        return [
            'items' => array_values(array_map(self::cast(...), $items->fetchAll())),
            'total' => (int) $count->fetchColumn(),
            'page' => $page,
            'per_page' => self::PER_PAGE,
        ];
    }

    /** @return array<string, mixed> */
    public function find(int $id): array
    {
        $query = $this->pdo->prepare('SELECT * FROM records WHERE id = ?');
        $query->execute([$id]);
        $row = $query->fetch();
        if (!is_array($row)) {
            throw new ApiException(404, 'Record not found.');
        }
        $row['features'] = json_decode($row['features'], true, 8, JSON_THROW_ON_ERROR);

        return self::cast($row);
    }

    /**
     * @param array<string, mixed> $row
     *
     * @return array<string, mixed>
     */
    private static function cast(array $row): array
    {
        return ['id' => (int) $row['id']] + $row;
    }
}
