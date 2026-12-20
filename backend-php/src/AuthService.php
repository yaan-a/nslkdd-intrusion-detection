<?php

declare(strict_types=1);

namespace App;

use PDO;
use PDOException;

/** Registration, login and bearer-token sessions. Only token hashes are stored. */
final readonly class AuthService
{
    public function __construct(private PDO $pdo, private int $ttlHours)
    {
    }

    /**
     * @param array<mixed> $input
     *
     * @return array{id: int, name: string, email: string}
     */
    public function register(array $input): array
    {
        $name = self::text($input, 'name');
        $email = strtolower(self::text($input, 'email'));
        $password = is_string($input['password'] ?? null) ? $input['password'] : '';

        $problems = [];
        if ($name === '' || mb_strlen($name) > 100) {
            $problems[] = 'name: required, at most 100 characters';
        }
        if (filter_var($email, FILTER_VALIDATE_EMAIL) === false || strlen($email) > 190) {
            $problems[] = 'email: must be a valid email address';
        }
        // bcrypt ignores everything after 72 bytes.
        if (mb_strlen($password) < 8 || strlen($password) > 72) {
            $problems[] = 'password: must be 8 to 72 characters';
        }
        if ($problems !== []) {
            throw new ApiException(422, 'Invalid registration', $problems);
        }

        try {
            $this->pdo->prepare('INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)')
                ->execute([$name, $email, password_hash($password, PASSWORD_BCRYPT), gmdate('c')]);
        } catch (PDOException $e) {
            if (str_starts_with((string) $e->getCode(), '23')) {
                throw new ApiException(409, 'This email is already registered.');
            }
            throw $e;
        }

        return ['id' => (int) $this->pdo->lastInsertId(), 'name' => $name, 'email' => $email];
    }

    /**
     * @param array<mixed> $input
     *
     * @return array{token: string, expires_at: string, user: array{id: int, name: string, email: string}}
     */
    public function login(array $input): array
    {
        $password = is_string($input['password'] ?? null) ? $input['password'] : '';
        $query = $this->pdo->prepare('SELECT id, name, email, password_hash FROM users WHERE email = ?');
        $query->execute([strtolower(self::text($input, 'email'))]);
        $user = $query->fetch();

        if (!is_array($user) || !password_verify($password, $user['password_hash'])) {
            throw new ApiException(401, 'Wrong email or password.');
        }

        return $this->issueToken(['id' => (int) $user['id'], 'name' => $user['name'], 'email' => $user['email']]);
    }

    /**
     * @param array{id: int, name: string, email: string} $user
     *
     * @return array{token: string, expires_at: string, user: array{id: int, name: string, email: string}}
     */
    public function issueToken(array $user): array
    {
        $this->pdo->prepare('DELETE FROM tokens WHERE expires_at < ?')->execute([gmdate('c')]);

        $token = bin2hex(random_bytes(32));
        $expires = gmdate('c', time() + $this->ttlHours * 3600);
        $this->pdo->prepare('INSERT INTO tokens (token_hash, user_id, expires_at) VALUES (?, ?, ?)')
            ->execute([hash('sha256', $token), $user['id'], $expires]);

        return ['token' => $token, 'expires_at' => $expires, 'user' => $user];
    }

    /** @return array{id: int, name: string, email: string} */
    public function authenticate(string $authorizationHeader): array
    {
        $query = $this->pdo->prepare(
            'SELECT u.id, u.name, u.email FROM tokens t JOIN users u ON u.id = t.user_id
             WHERE t.token_hash = ? AND t.expires_at > ?'
        );
        $query->execute([hash('sha256', self::bearer($authorizationHeader)), gmdate('c')]);
        $user = $query->fetch();
        if (!is_array($user)) {
            throw new ApiException(401, 'Sign in to continue.');
        }

        return ['id' => (int) $user['id'], 'name' => $user['name'], 'email' => $user['email']];
    }

    public function logout(string $authorizationHeader): void
    {
        $this->pdo->prepare('DELETE FROM tokens WHERE token_hash = ?')
            ->execute([hash('sha256', self::bearer($authorizationHeader))]);
    }

    private static function bearer(string $header): string
    {
        return preg_match('/^Bearer\s+([a-f0-9]{64})$/i', $header, $match) === 1 ? $match[1] : '';
    }

    /** @param array<mixed> $input */
    private static function text(array $input, string $key): string
    {
        return is_string($input[$key] ?? null) ? trim($input[$key]) : '';
    }
}
