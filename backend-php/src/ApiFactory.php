<?php

declare(strict_types=1);

namespace App;

use PDO;
use Psr\Container\ContainerInterface;
use Psr\Http\Message\ResponseInterface as Response;
use Psr\Http\Message\ServerRequestInterface as Request;
use Slim\App;
use Slim\Exception\HttpException;
use Slim\Factory\AppFactory;
use Slim\Routing\RouteCollectorProxy;
use Throwable;

/** Builds the Slim application: routes, CORS and JSON errors. */
final class ApiFactory
{
    /** @return App<ContainerInterface|null> */
    public static function create(Config $config, PDO $pdo, MlClient $ml): App
    {
        $auth = new AuthService($pdo, $config->tokenTtlHours);
        $records = new RecordRepository($pdo);
        $predictions = new PredictionRepository($pdo);

        $app = AppFactory::create();

        $app->group('/api', static function (RouteCollectorProxy $api) use ($auth, $records, $predictions, $pdo, $ml): void {
            $api->get('/health', static function (Request $request, Response $response) use ($pdo, $ml): Response {
                $checks = ['database' => 'ok', 'ml_service' => 'ok'];
                $model = [];
                try {
                    $pdo->query('SELECT 1');
                } catch (Throwable) {
                    $checks['database'] = 'unavailable';
                }
                try {
                    $model = $ml->health();
                } catch (ApiException) {
                    $checks['ml_service'] = 'unavailable';
                }
                $healthy = !in_array('unavailable', $checks, true);

                return self::json($response, [
                    'status' => $healthy ? 'ok' : 'degraded',
                    'checks' => $checks,
                    'model' => $model['model'] ?? null,
                    'family_model' => $model['family_model'] ?? null,
                ], $healthy ? 200 : 503);
            });

            $api->post('/auth/register', static function (Request $request, Response $response) use ($auth): Response {
                return self::json($response, $auth->issueToken($auth->register(self::body($request))), 201);
            });
            $api->post('/auth/login', static function (Request $request, Response $response) use ($auth): Response {
                return self::json($response, $auth->login(self::body($request)));
            });
            $api->post('/auth/logout', static function (Request $request, Response $response) use ($auth): Response {
                $auth->logout($request->getHeaderLine('Authorization'));

                return $response->withStatus(204);
            });
            $api->get('/auth/me', static function (Request $request, Response $response) use ($auth): Response {
                return self::json($response, $auth->authenticate($request->getHeaderLine('Authorization')));
            });

            $api->get('/schema', static function (Request $request, Response $response) use ($ml): Response {
                return self::json($response, $ml->schema());
            });
            $api->get('/records', static function (Request $request, Response $response) use ($records): Response {
                return self::json($response, $records->search($request->getQueryParams()));
            });
            $api->get('/records/{id:[0-9]{1,9}}', static function (Request $request, Response $response, array $args) use ($records): Response {
                return self::json($response, $records->find((int) $args['id']));
            });

            // Body: {"record_id": 12} or {"features": {...34 values...}}
            $api->post('/predictions', static function (Request $request, Response $response) use ($auth, $records, $predictions, $ml): Response {
                $user = $auth->authenticate($request->getHeaderLine('Authorization'));
                $body = self::body($request);
                $recordId = $body['record_id'] ?? null;

                if (is_int($recordId)) {
                    $features = $records->find($recordId)['features'];
                } elseif ($recordId === null && is_array($body['features'] ?? null)) {
                    $features = $body['features'];
                } else {
                    throw new ApiException(422, 'Invalid prediction request', [
                        'Send either an integer record_id or a features object',
                    ]);
                }

                $saved = $predictions->save($user['id'], $recordId, $features, $ml->predict($features));

                return self::json($response, $saved, 201);
            });
            $api->get('/predictions', static function (Request $request, Response $response) use ($auth, $predictions): Response {
                $user = $auth->authenticate($request->getHeaderLine('Authorization'));

                return self::json($response, ['items' => $predictions->recent($user['id'])]);
            });
            $api->get('/predictions/{id:[0-9]{1,9}}', static function (Request $request, Response $response, array $args) use ($auth, $predictions): Response {
                $user = $auth->authenticate($request->getHeaderLine('Authorization'));

                return self::json($response, $predictions->find($user['id'], (int) $args['id']));
            });
        });

        $app->addRoutingMiddleware();
        $factory = $app->getResponseFactory();
        $errors = $app->addErrorMiddleware(false, false, false);
        $errors->setDefaultErrorHandler(static function (Request $request, Throwable $error) use ($factory): Response {
            [$status, $payload] = match (true) {
                $error instanceof ApiException => [
                    $error->status,
                    ['error' => $error->getMessage()] + ($error->problems === [] ? [] : ['problems' => $error->problems]),
                ],
                $error instanceof HttpException => [$error->getCode(), ['error' => $error->getMessage()]],
                default => [500, ['error' => 'Internal server error']],
            };
            if ($status === 500) {
                error_log((string) $error);
            }

            return self::json($factory->createResponse(), $payload, $status);
        });
        // Added last so it is outermost: error responses get CORS headers too.
        $app->add(new CorsMiddleware($config->corsOrigins));

        return $app;
    }

    /** @return array<mixed> */
    private static function body(Request $request): array
    {
        $body = json_decode((string) $request->getBody(), true, 16);
        if (!is_array($body)) {
            throw new ApiException(400, 'Expected a JSON object');
        }

        return $body;
    }

    /** @param array<mixed> $data */
    private static function json(Response $response, array $data, int $status = 200): Response
    {
        $response->getBody()->write(json_encode($data, JSON_THROW_ON_ERROR | JSON_UNESCAPED_SLASHES));

        return $response->withStatus($status)->withHeader('Content-Type', 'application/json');
    }
}
