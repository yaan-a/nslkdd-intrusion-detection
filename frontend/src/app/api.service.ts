import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, map, switchMap, tap } from 'rxjs';
import { Family, PredictionResponse } from './prediction.service';

export type FeatureValues = Record<string, string | number>;

export interface User {
  id: number;
  name: string;
  email: string;
}

export interface Session {
  token: string;
  expires_at: string;
  user: User;
}

export interface RecordSummary {
  id: number;
  attack_type: string;
  family: Family;
  protocol_type: string;
  service: string;
}

export interface RecordDetail extends RecordSummary {
  features: FeatureValues;
}

export interface RecordPage {
  items: RecordSummary[];
  total: number;
  page: number;
  per_page: number;
}

export interface SavedPrediction {
  id: number;
  record_id: number | null;
  prediction: 'normal' | 'attack';
  attack_probability: number;
  family: Family | null;
  created_at: string;
  true_attack_type: string | null;
  true_family: Family | null;
}

export interface SavedPredictionDetail extends SavedPrediction {
  features: FeatureValues;
  result: PredictionResponse;
}

const SESSION_KEY = 'nslkdd-session';

/** GitHub Pages serves the interface only; it has no backend to call. */
export const STATIC_DEMO = window.location.hostname.endsWith('github.io');

/** The message to show for a failed API call. */
export function errorMessage(error: unknown): string {
  const body = error instanceof HttpErrorResponse ? error.error : null;
  return body?.problems?.join(' ') || body?.error || 'The API could not be reached. Try again.';
}

/** Client for the PHP backend, including the signed-in session. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  /** Base URL of the PHP API; replaced at start-up from assets/config.json. */
  baseUrl = '/api';

  private readonly session = signal<Session | null>(readSession());
  readonly user = computed(() => this.session()?.user ?? null);
  readonly token = computed(() => this.session()?.token ?? null);

  async loadConfig(): Promise<void> {
    try {
      const response = await fetch(new URL('assets/config.json', document.baseURI));
      const config = await response.json() as { apiUrl?: string };
      this.baseUrl = config.apiUrl || this.baseUrl;
    } catch {
      // Keep the default: the API on the same origin.
    }
  }

  register(name: string, email: string, password: string): Observable<Session> {
    return this.http.post<Session>(`${this.baseUrl}/auth/register`, { name, email, password })
      .pipe(tap(session => this.setSession(session)));
  }

  login(email: string, password: string): Observable<Session> {
    return this.http.post<Session>(`${this.baseUrl}/auth/login`, { email, password })
      .pipe(tap(session => this.setSession(session)));
  }

  /** Ends the session here at once, then revokes the token on the server. */
  logout(): void {
    const token = this.token();
    this.setSession(null);
    if (token) {
      const headers = { Authorization: `Bearer ${token}` };
      this.http.post(`${this.baseUrl}/auth/logout`, null, { headers }).subscribe({ error: () => undefined });
    }
  }

  setSession(session: Session | null): void {
    this.session.set(session);
    if (session) {
      sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
    } else {
      sessionStorage.removeItem(SESSION_KEY);
    }
  }

  records(family = '', search = '', page = 1): Observable<RecordPage> {
    return this.http.get<RecordPage>(`${this.baseUrl}/records`, { params: { family, search, page } });
  }

  record(id: number): Observable<RecordDetail> {
    return this.http.get<RecordDetail>(`${this.baseUrl}/records/${id}`);
  }

  /** Catalogue ids run from 1 to the total. */
  randomRecord(): Observable<RecordDetail> {
    return this.records().pipe(
      switchMap(page => this.record(1 + Math.floor(Math.random() * page.total))),
    );
  }

  predict(input: { record_id: number } | { features: FeatureValues }): Observable<SavedPredictionDetail> {
    return this.http.post<SavedPredictionDetail>(`${this.baseUrl}/predictions`, input);
  }

  predictions(): Observable<SavedPrediction[]> {
    return this.http.get<{ items: SavedPrediction[] }>(`${this.baseUrl}/predictions`)
      .pipe(map(response => response.items));
  }

  prediction(id: number): Observable<SavedPredictionDetail> {
    return this.http.get<SavedPredictionDetail>(`${this.baseUrl}/predictions/${id}`);
  }
}

function readSession(): Session | null {
  try {
    const session = JSON.parse(sessionStorage.getItem(SESSION_KEY) ?? 'null') as Session | null;
    return session && Date.parse(session.expires_at) > Date.now() ? session : null;
  } catch {
    return null;
  }
}
