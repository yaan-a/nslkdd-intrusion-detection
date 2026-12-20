import { APIRequestContext, expect, test } from '@playwright/test';
import attack from '../../frontend/public/assets/test_payload.json' with { type: 'json' };
import normal from '../../frontend/public/assets/test_payload_normal.json' with { type: 'json' };

const BACKEND = process.env['BACKEND_URL'] ?? 'http://localhost:8080';
const ORIGIN = 'http://localhost:4200';
const PASSWORD = 'e2e-password-1';

const uniqueEmail = () => `e2e-${Date.now()}-${Math.floor(Math.random() * 1e6)}@example.com`;

async function signUp(request: APIRequestContext) {
  const response = await request.post('/api/auth/register', {
    data: { name: 'E2E User', email: uniqueEmail(), password: PASSWORD },
  });
  expect(response.status()).toBe(201);
  return { Authorization: `Bearer ${(await response.json()).token}` };
}

test.describe('API across containers', () => {
  test('nginx reaches PHP, and PHP reaches the database and the models', async ({ request }) => {
    const response = await request.get('/api/health');
    expect(response.status()).toBe(200);
    expect(await response.json()).toMatchObject({
      status: 'ok',
      checks: { database: 'ok', ml_service: 'ok' },
    });
  });

  test('CORS allows the configured frontend origin only', async ({ request }) => {
    const preflight = (origin: string) => request.fetch(`${BACKEND}/api/predictions`, {
      method: 'OPTIONS',
      headers: { Origin: origin, 'Access-Control-Request-Method': 'POST' },
    });
    const allowed = await preflight(ORIGIN);
    expect(allowed.status()).toBe(204);
    expect(allowed.headers()['access-control-allow-origin']).toBe(ORIGIN);
    expect((await preflight('https://evil.example')).headers()['access-control-allow-origin']).toBeUndefined();
  });

  test('the research models classify known records correctly', async ({ request }) => {
    const headers = await signUp(request);
    for (const [features, label, family] of [[normal, 'normal', 'normal'], [attack, 'attack', 'DoS']] as const) {
      const response = await request.post('/api/predictions', { headers, data: { features } });
      expect(response.status()).toBe(201);
      const saved = await response.json();
      expect(saved).toMatchObject({ prediction: label, family });
      expect(saved.result.advisory.automated_action).toBe('none');
    }
    const history = await (await request.get('/api/predictions', { headers })).json();
    expect(history.items).toHaveLength(2);
  });

  test('incomplete model input is rejected with reasons', async ({ request }) => {
    const headers = await signUp(request);
    const response = await request.post('/api/predictions', { headers, data: { features: { duration: 0 } } });
    expect(response.status()).toBe(422);
    expect((await response.json()).problems.length).toBeGreaterThan(0);
  });

  test('predictions need an account', async ({ request }) => {
    expect((await request.post('/api/predictions', { data: { record_id: 1 } })).status()).toBe(401);
  });
});

test('a user registers, classifies a catalogue record and finds it after signing in again', async ({ page }) => {
  const email = uniqueEmail();

  await page.goto('/');
  await page.getByRole('link', { name: 'Register' }).click();
  // Angular fills in the heading when it connects the form fields; typing
  // before that would be overwritten.
  await expect(page.getByRole('heading', { name: 'Create an account' })).toBeVisible();
  await page.getByLabel('Name').fill('E2E User');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Create account' }).click();
  await expect(page.getByTestId('user-name')).toHaveText('E2E User');

  await expect(page.getByRole('heading', { name: 'Record catalogue' })).toBeVisible();
  await expect(page.locator('tbody tr')).toHaveCount(20);
  await page.getByLabel('Attack type or service').fill('neptune');
  await page.getByRole('button', { name: 'Search' }).click();
  await expect(page.locator('tbody tr').first()).toContainText('neptune');
  await page.locator('tbody a').first().click();

  await expect(page.getByText('True label: neptune (DoS)')).toBeVisible();
  await page.getByRole('button', { name: 'Classify record' }).click();
  await expect(page.getByRole('heading', { name: 'Likely attack' })).toBeVisible();
  await expect(page.getByText('binary correct')).toBeVisible();
  await expect(page.getByText('No automated action.')).toBeVisible();

  await page.getByRole('button', { name: 'Sign out' }).click();
  await page.getByRole('link', { name: 'My results' }).click();
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible();
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(PASSWORD);
  await page.getByRole('button', { name: 'Sign in' }).click();

  await expect(page.getByRole('heading', { name: 'My results' })).toBeVisible();
  await expect(page.locator('tbody tr')).toHaveCount(1);
  await page.getByRole('button', { name: 'View' }).click();
  await expect(page.getByRole('heading', { name: 'Likely attack' })).toBeVisible();
});

test('a user fills the form from a random record and classifies it', async ({ page, request }) => {
  const response = await request.post('/api/auth/register', {
    data: { name: 'E2E User', email: uniqueEmail(), password: PASSWORD },
  });
  const session = JSON.stringify(await response.json());
  await page.addInitScript(value => sessionStorage.setItem('nslkdd-session', value), session);

  await page.goto('/#/classify');
  await page.getByRole('button', { name: 'Load random record' }).click();
  await expect(page.getByText(/True label in the dataset/)).toBeVisible();
  await page.getByRole('button', { name: 'Classify connection' }).click();
  await expect(page.getByRole('heading', { name: /Likely (attack|normal)/ })).toBeVisible();
  await expect(page.getByText(/binary (correct|wrong)/)).toBeVisible();
});
