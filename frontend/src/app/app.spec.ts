import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { RouterTestingHarness } from '@angular/router/testing';
import { ApiService, Session } from './api.service';
import { App } from './app';
import { routes } from './app.routes';
import { authInterceptor } from './auth';
import { PredictionResponse } from './prediction.service';
import { ResultPanel } from './result-panel';

const session: Session = {
  token: 'abc',
  expires_at: new Date(Date.now() + 60_000).toISOString(),
  user: { id: 1, name: 'Test User', email: 'test@example.com' },
};

describe('App', () => {
  let http: HttpTestingController;
  let api: ApiService;

  beforeEach(() => {
    sessionStorage.clear();
    TestBed.configureTestingModule({
      providers: [
        provideRouter(routes),
        provideHttpClient(withInterceptors([authInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpTestingController);
    api = TestBed.inject(ApiService);
  });

  afterEach(() => http.verify());

  it('shows the user name only while signed in', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const page = fixture.nativeElement as HTMLElement;
    expect(page.querySelector('.account')?.textContent).toContain('Sign in');

    api.setSession(session);
    await fixture.whenStable();
    expect(page.querySelector('.account')?.textContent).toContain('Test User');
  });

  it('sends visitors to sign in before classifying, then back', async () => {
    const harness = await RouterTestingHarness.create('/classify');
    expect(TestBed.inject(Router).url).toBe('/login?returnUrl=%2Fclassify');

    const page = harness.routeNativeElement as HTMLElement;
    (page.querySelector('form') as HTMLFormElement).dispatchEvent(new Event('submit'));
    http.expectOne('/api/auth/login').flush({ error: 'Wrong email or password.' }, { status: 401, statusText: '' });
    await harness.fixture.whenStable();
    expect(page.querySelector('[role=alert]')?.textContent).toContain('Wrong email or password.');
  });

  it('lists catalogue records from the PHP API', async () => {
    const harness = await RouterTestingHarness.create('/records');
    http.expectOne(request => request.url === '/api/records').flush({
      items: [{ id: 7, attack_type: 'neptune', family: 'DoS', protocol_type: 'tcp', service: 'http' }],
      total: 1,
      page: 1,
      per_page: 20,
    });
    await harness.fixture.whenStable();
    expect(harness.routeNativeElement?.querySelector('tbody')?.textContent).toContain('neptune');
  });

  it('adds the token to API calls and signs out when it is rejected', () => {
    api.setSession(session);
    api.predictions().subscribe({ error: () => undefined });
    const request = http.expectOne('/api/predictions');
    expect(request.request.headers.get('Authorization')).toBe('Bearer abc');
    request.flush({ error: 'Sign in to continue.' }, { status: 401, statusText: '' });
    expect(api.user()).toBeNull();
  });

  it('ends the session at once on sign-out and revokes the token', () => {
    api.setSession(session);
    api.logout();
    expect(api.user()).toBeNull();
    const request = http.expectOne('/api/auth/logout');
    expect(request.request.headers.get('Authorization')).toBe('Bearer abc');
    request.flush(null);
  });

  it('marks a wrong binary prediction when the true label is known', async () => {
    const prediction: PredictionResponse = {
      prediction: 'normal', label: 0, probabilities: [0.9, 0.1], threshold: 0.5, warnings: [],
    };
    const fixture = TestBed.createComponent(ResultPanel);
    fixture.componentRef.setInput('prediction', prediction);
    fixture.componentRef.setInput('truth', { attack_type: 'snmpguess', family: 'R2L' });
    await fixture.whenStable();
    const text = (fixture.nativeElement as HTMLElement).textContent;
    expect(text).toContain('Likely normal');
    expect(text).toContain('binary wrong');
  });
});
