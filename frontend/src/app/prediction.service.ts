import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface FeatureSpec {
  name: string;
  label: string;
  group: string;
  description: string;
  kind: 'number' | 'rate' | 'binary' | 'category';
  integer?: boolean;
  min_allowed?: number;
  max_allowed?: number;
  median?: number;
  options?: string[];
}

export interface Schema {
  schema_version: number;
  model: string;
  protocol: string;
  threshold: number;
  n_features: number;
  groups: string[];
  features: FeatureSpec[];
}

export type Family = 'normal' | 'DoS' | 'Probe' | 'R2L' | 'U2R';

export interface FamilyPrediction {
  prediction: Family;
  confidence: number;
  probabilities: Record<Family, number>;
  model: string;
  agrees_with_binary: boolean;
}

export interface Reference {
  title: string;
  url: string;
}

export interface Review {
  status: string;
  reviewed_by: string | null;
  review_date: string | null;
}

export interface GeneralGuidance {
  recommendations: string[];
  references: Reference[];
  reviewed: boolean;
  review: Review;
}

export interface Advisory {
  automated_action: 'none';
  notice: string;
  status: string;
  message: string;
  general: GeneralGuidance | null;
  family: Family | null;
  family_probability: number | null;
  low_confidence: boolean;
  description: string | null;
  act_now: string[];
  prevent: string[];
  references: Reference[];
  reviewed: boolean;
  review: Review | null;
}

export interface RandomSample {
  attack_type: string;
  family: Family;
  record: Record<string, string | number>;
}

export interface PredictionResponse {
  prediction: 'normal' | 'attack';
  label: number;
  probabilities: [number, number];
  threshold: number;
  warnings: string[];
  model?: string;
  disclaimer?: string;
  family?: FamilyPrediction | null;
  advisory?: Advisory;
}

@Injectable({ providedIn: 'root' })
export class PredictionService {
  private readonly http = inject(HttpClient);

  private assetUrl(filename: string) {
    return new URL(`assets/${filename}`, document.baseURI).toString();
  }

  loadSchema(): Observable<Schema> {
    return new Observable(subscriber => {
      fetch(this.assetUrl('schema.json'))
        .then(response => {
          if (!response.ok) {
            throw new Error(`Schema request failed (${response.status})`);
          }
          return response.json() as Promise<Schema>;
        })
        .then(schema => {
          if (!Array.isArray(schema.features) || !Array.isArray(schema.groups)) {
            throw new Error('Schema response is missing features or groups.');
          }
          subscriber.next(schema);
          subscriber.complete();
        })
        .catch(error => subscriber.error(error));
    });
  }

  loadExamples(): Observable<Record<string, Record<string, string | number>>> {
    return new Observable(subscriber => {
      Promise.all([
        fetch(this.assetUrl('test_payload_normal.json')).then(response => response.json()),
        fetch(this.assetUrl('test_payload.json')).then(response => response.json()),
      ]).then(([normal, attack]) => {
        subscriber.next({ normal, attack });
        subscriber.complete();
      }).catch(error => subscriber.error(error));
    });
  }

  loadRandomSamples(): Observable<RandomSample[]> {
    return new Observable(subscriber => {
      fetch(this.assetUrl('random_samples.json'))
        .then(response => response.json())
        .then((pool: { features: string[]; samples: { attack_type: string; family: Family; values: (string | number)[] }[] }) => {
          subscriber.next(pool.samples.map(sample => ({
            attack_type: sample.attack_type,
            family: sample.family,
            record: Object.fromEntries(pool.features.map((name, i) => [name, sample.values[i]])),
          })));
          subscriber.complete();
        })
        .catch(error => subscriber.error(error));
    });
  }

  predict(payload: Record<string, string | number>): Observable<PredictionResponse> {
    return this.http.post<PredictionResponse>('/api/predict', payload);
  }
}
