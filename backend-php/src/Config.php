<?php

declare(strict_types=1);

namespace App;

/** Runtime configuration. Every value comes from environment variables. */
final readonly class Config
{
    /** @param list<string> $corsOrigins */
    public function __construct(
        public string $dbDsn,
        public string $dbUser,
        public string $dbPassword,
        public string $mlServiceUrl,
        public array $corsOrigins,
        public int $tokenTtlHours = 24,
    ) {
    }

    public static function fromEnv(): self
    {
        $dsn = sprintf(
            'mysql:host=%s;port=%s;dbname=%s;charset=utf8mb4',
            self::env('DB_HOST', 'db'),
            self::env('DB_PORT', '3306'),
            self::env('DB_NAME', 'nslkdd'),
        );

        return new self(
            $dsn,
            self::env('DB_USER', 'nslkdd'),
            self::env('DB_PASSWORD'),
            rtrim(self::env('ML_SERVICE_URL', 'http://ml-service:5000'), '/'),
            array_values(array_filter(array_map(trim(...), explode(',', self::env('CORS_ALLOWED_ORIGINS'))))),
            max(1, (int) self::env('TOKEN_TTL_HOURS', '24')),
        );
    }

    private static function env(string $name, string $default = ''): string
    {
        $value = getenv($name);

        return $value === false || $value === '' ? $default : $value;
    }
}
