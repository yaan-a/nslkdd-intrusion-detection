<?php

declare(strict_types=1);

namespace App\Tests;

use App\ApiFactory;
use App\Config;
use App\Database;
use App\MlClient;
use GuzzleHttp\Client;
use GuzzleHttp\Exception\ConnectException;
use GuzzleHttp\Handler\MockHandler;
use GuzzleHttp\HandlerStack;
use GuzzleHttp\Middleware;
use GuzzleHttp\Psr7\Request as MlRequest;
use GuzzleHttp\Psr7\Response as MlResponse;
use PDO;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use Psr\Container\ContainerInterface;
use Psr\Http\Message\ResponseInterface;
use Slim\App;
use Slim\Psr7\Factory\ServerRequestFactory;

/** Runs the real routes against in-memory SQLite and a fake inference service. */
final class ApiTest extends TestCase
{
    private const string ORIGIN = 'http://localhost:4200';

    private PDO $pdo;
    private MockHandler $ml;

    /** @var array<int, array{request: MlRequest}> */
    private array $mlRequests = [];

    /** @var App<ContainerInterface|null> */
    private App $app;

    protected function setUp(): void
    {
        $config = new Config('sqlite::memory:', '', '', 'http://ml', [self::ORIGIN]);
        $this->pdo = Database::connect($config);
        Database::migrate($this->pdo);
        Database::seedRecords($this->pdo, __DIR__ . '/../data/records.json');

        $this->ml = new MockHandler();
        $stack = HandlerStack::create($this->ml);
        $stack->push(Middleware::history($this->mlRequests));
        $client = new Client(['handler' => $stack, 'base_uri' => 'http://ml/']);
        $this->app = ApiFactory::create($config, $this->pdo, new MlClient($client));
    }

    /**
     * @param array<mixed>|null     $body
     * @param array<string, string> $headers
     */
    private function call(string $method, string $path, ?array $body = null, array $headers = []): ResponseInterface
    {
        $request = (new ServerRequestFactory())->createServerRequest($method, $path);
        foreach ($headers as $name => $value) {
            $request = $request->withHeader($name, $value);
        }
        if ($body !== null) {
            $request->getBody()->write(json_encode($body, JSON_THROW_ON_ERROR));
        }

        return $this->app->handle($request);
    }

    /** @return array<string, mixed> */
    private static function decode(ResponseInterface $response): array
    {
        return json_decode((string) $response->getBody(), true, 64, JSON_THROW_ON_ERROR);
    }

    /** @return array<string, string> */
    private function signIn(string $email = 'a@example.com'): array
    {
        $response = $this->call('POST', '/api/auth/register', [
            'name' => 'Test', 'email' => $email, 'password' => 'correct horse',
        ]);
        self::assertSame(201, $response->getStatusCode());

        return ['Authorization' => 'Bearer ' . self::decode($response)['token']];
    }

    private function queuePrediction(string $label = 'attack'): void
    {
        $this->ml->append(new MlResponse(200, [], json_encode([
            'prediction' => $label,
            'probabilities' => [0.1, 0.9],
            'family' => ['prediction' => 'DoS'],
        ], JSON_THROW_ON_ERROR)));
    }

    public function testHealthReportsEveryDependency(): void
    {
        $this->ml->append(new MlResponse(200, [], '{"model":"Stacking"}'));
        $ok = $this->call('GET', '/api/health');
        self::assertSame(200, $ok->getStatusCode());
        self::assertSame('Stacking', self::decode($ok)['model']);

        $this->ml->append(new ConnectException('down', new MlRequest('GET', 'health')));
        $down = $this->call('GET', '/api/health');
        self::assertSame(503, $down->getStatusCode());
        self::assertSame(['database' => 'ok', 'ml_service' => 'unavailable'], self::decode($down)['checks']);
    }

    public function testRegisterLoginAndLogout(): void
    {
        $this->signIn('User@Example.com');
        $login = $this->call('POST', '/api/auth/login', ['email' => 'user@example.com', 'password' => 'correct horse']);
        self::assertSame(200, $login->getStatusCode());
        $headers = ['Authorization' => 'Bearer ' . self::decode($login)['token']];

        self::assertSame('user@example.com', self::decode($this->call('GET', '/api/auth/me', null, $headers))['email']);
        self::assertSame(204, $this->call('POST', '/api/auth/logout', null, $headers)->getStatusCode());
        self::assertSame(401, $this->call('GET', '/api/auth/me', null, $headers)->getStatusCode());
    }

    public function testPasswordsAndTokensAreStoredHashed(): void
    {
        $token = substr($this->signIn()['Authorization'], 7);
        $user = $this->pdo->query('SELECT password_hash FROM users');
        $stored = $this->pdo->query('SELECT token_hash FROM tokens');
        self::assertNotFalse($user);
        self::assertNotFalse($stored);
        self::assertTrue(password_verify('correct horse', (string) $user->fetchColumn()));
        self::assertSame(hash('sha256', $token), $stored->fetchColumn());
    }

    public function testLoginFailuresLookTheSame(): void
    {
        $this->signIn();
        $wrong = $this->call('POST', '/api/auth/login', ['email' => 'a@example.com', 'password' => 'nope']);
        $unknown = $this->call('POST', '/api/auth/login', ['email' => 'b@example.com', 'password' => 'nope']);
        self::assertSame(401, $wrong->getStatusCode());
        self::assertSame(401, $unknown->getStatusCode());
        self::assertSame((string) $wrong->getBody(), (string) $unknown->getBody());
    }

    public function testDuplicateEmailIsRejected(): void
    {
        $this->signIn();
        $again = $this->call('POST', '/api/auth/register', [
            'name' => 'X', 'email' => 'A@example.com', 'password' => 'long enough',
        ]);
        self::assertSame(409, $again->getStatusCode());
    }

    public function testInvalidRegistrationListsEveryProblem(): void
    {
        $response = $this->call('POST', '/api/auth/register', ['name' => '', 'email' => 'no', 'password' => 'short']);
        self::assertSame(422, $response->getStatusCode());
        self::assertCount(3, self::decode($response)['problems']);
    }

    public function testExpiredTokenIsRejected(): void
    {
        $headers = $this->signIn();
        $this->pdo->exec("UPDATE tokens SET expires_at = '2000-01-01T00:00:00+00:00'");
        self::assertSame(401, $this->call('GET', '/api/auth/me', null, $headers)->getStatusCode());
    }

    public function testCatalogueListFiltersAndDetails(): void
    {
        $all = self::decode($this->call('GET', '/api/records'));
        self::assertSame(200, $all['total']);
        self::assertCount(20, $all['items']);

        $dos = self::decode($this->call('GET', '/api/records?family=DoS&search=neptune&page=1'));
        self::assertGreaterThan(0, $dos['total']);
        foreach ($dos['items'] as $item) {
            self::assertSame('DoS', $item['family']);
        }

        $detail = self::decode($this->call('GET', '/api/records/1'));
        self::assertCount(34, $detail['features']);
        self::assertSame(404, $this->call('GET', '/api/records/99999')->getStatusCode());
        self::assertSame(422, $this->call('GET', '/api/records?family=bogus')->getStatusCode());
    }

    public function testSeedingTwiceAddsNothing(): void
    {
        self::assertSame(0, Database::seedRecords($this->pdo, __DIR__ . '/../data/records.json'));
    }

    public function testPredictionFromCatalogueRecordIsSaved(): void
    {
        $headers = $this->signIn();
        $this->queuePrediction();
        $response = $this->call('POST', '/api/predictions', ['record_id' => 1], $headers);
        self::assertSame(201, $response->getStatusCode());
        $saved = self::decode($response);
        self::assertSame(0.9, $saved['attack_probability']);
        self::assertSame('DoS', $saved['family']);

        $sent = json_decode((string) $this->mlRequests[0]['request']->getBody(), true);
        self::assertSame($saved['features'], $sent);

        $history = self::decode($this->call('GET', '/api/predictions', null, $headers))['items'];
        self::assertSame([$saved['id']], array_column($history, 'id'));
    }

    public function testPredictionsArePrivateToTheirOwner(): void
    {
        $this->queuePrediction();
        $owner = $this->signIn();
        $id = self::decode($this->call('POST', '/api/predictions', ['record_id' => 1], $owner))['id'];
        $other = $this->signIn('other@example.com');

        self::assertSame(200, $this->call('GET', "/api/predictions/$id", null, $owner)->getStatusCode());
        self::assertSame(404, $this->call('GET', "/api/predictions/$id", null, $other)->getStatusCode());
        self::assertSame([], self::decode($this->call('GET', '/api/predictions', null, $other))['items']);
    }

    public function testPredictionRequiresSignIn(): void
    {
        self::assertSame(401, $this->call('POST', '/api/predictions', ['record_id' => 1])->getStatusCode());
        self::assertSame([], $this->mlRequests);
    }

    public function testModelValidationProblemsReachTheClient(): void
    {
        $headers = $this->signIn();
        $this->ml->append(new MlResponse(400, [], '{"error":"Input schema mismatch","problems":["duration: missing"]}'));
        $response = $this->call('POST', '/api/predictions', ['features' => ['x' => 1]], $headers);
        self::assertSame(422, $response->getStatusCode());
        self::assertSame(['duration: missing'], self::decode($response)['problems']);
    }

    public function testInferenceOutageIsReportedAndNothingIsSaved(): void
    {
        $headers = $this->signIn();
        $this->ml->append(new ConnectException('secret host', new MlRequest('POST', 'predict')));
        $response = $this->call('POST', '/api/predictions', ['record_id' => 1], $headers);
        self::assertSame(503, $response->getStatusCode());
        self::assertStringNotContainsString('secret', (string) $response->getBody());
        self::assertSame([], self::decode($this->call('GET', '/api/predictions', null, $headers))['items']);
    }

    /** @param array<mixed> $body */
    #[DataProvider('badPredictionBodies')]
    public function testBadPredictionRequests(array $body): void
    {
        self::assertSame(422, $this->call('POST', '/api/predictions', $body, $this->signIn())->getStatusCode());
    }

    /** @return array<string, array{array<mixed>}> */
    public static function badPredictionBodies(): array
    {
        return [
            'empty' => [[]],
            'record id as text' => [['record_id' => '1']],
            'features as text' => [['features' => 'x']],
        ];
    }

    public function testCorsAllowsOnlyConfiguredOrigins(): void
    {
        $preflight = $this->call('OPTIONS', '/api/predictions', null, ['Origin' => self::ORIGIN]);
        self::assertSame(204, $preflight->getStatusCode());
        self::assertSame(self::ORIGIN, $preflight->getHeaderLine('Access-Control-Allow-Origin'));
        self::assertStringContainsString('Authorization', $preflight->getHeaderLine('Access-Control-Allow-Headers'));

        $error = $this->call('GET', '/api/auth/me', null, ['Origin' => self::ORIGIN]);
        self::assertSame(401, $error->getStatusCode());
        self::assertSame(self::ORIGIN, $error->getHeaderLine('Access-Control-Allow-Origin'));

        $other = $this->call('GET', '/api/records', null, ['Origin' => 'https://evil.example']);
        self::assertFalse($other->hasHeader('Access-Control-Allow-Origin'));
    }

    public function testUnknownRouteAndInvalidJson(): void
    {
        $missing = $this->call('GET', '/api/nothing');
        self::assertSame(404, $missing->getStatusCode());
        self::assertSame('application/json', $missing->getHeaderLine('Content-Type'));
        self::assertSame(400, $this->call('POST', '/api/auth/login')->getStatusCode());
    }
}
