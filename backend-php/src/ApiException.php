<?php

declare(strict_types=1);

namespace App;

use RuntimeException;

/** An error that is safe to show to the client. */
final class ApiException extends RuntimeException
{
    /** @param list<string> $problems */
    public function __construct(
        public readonly int $status,
        string $message,
        public readonly array $problems = [],
    ) {
        parent::__construct($message);
    }
}
