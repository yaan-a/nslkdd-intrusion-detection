<?php

declare(strict_types=1);

namespace App;

use GuzzleHttp\ClientInterface;
use GuzzleHttp\Exception\GuzzleException;
use JsonException;

/** Client for the internal Python inference service. */
final readonly class MlClient
{
    public function __construct(private ClientInterface $http)
    {
    }

    /** @return array<string, mixed> */
    public function health(): array
    {
        return $this->request('GET', 'health');
    }

    /** @return array<string, mixed> */
    public function schema(): array
    {
        return $this->request('GET', 'schema');
    }

    /**
     * @param array<string, mixed> $features
     *
     * @return array<string, mixed>
     */
    public function predict(array $features): array
    {
        // Cast: an empty PHP array would otherwise be encoded as [] instead of {}.
        return $this->request('POST', 'predict', ['json' => (object) $features]);
    }

    /**
     * @param array<string, mixed> $options
     *
     * @return array<string, mixed>
     */
    private function request(string $method, string $path, array $options = []): array
    {
        try {
            $response = $this->http->request($method, $path, $options + ['http_errors' => false]);
            $body = json_decode((string) $response->getBody(), true, 64, JSON_THROW_ON_ERROR);
        } catch (GuzzleException | JsonException $e) {
            error_log('ML service error: ' . $e->getMessage());
            throw new ApiException(503, 'The inference service is unavailable.');
        }

        if (!is_array($body)) {
            throw new ApiException(503, 'The inference service is unavailable.');
        }
        if ($response->getStatusCode() === 400) {
            throw new ApiException(
                422,
                (string) ($body['error'] ?? 'Invalid input'),
                array_map(strval(...), array_values((array) ($body['problems'] ?? []))),
            );
        }
        if ($response->getStatusCode() !== 200) {
            throw new ApiException(502, 'The inference service could not process the request.');
        }

        return $body;
    }
}
