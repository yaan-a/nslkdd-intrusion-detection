import { Injectable } from '@angular/core';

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

export const FAMILIES: readonly Family[] = ['normal', 'DoS', 'Probe', 'R2L', 'U2R'];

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

/** Output of the research models, passed through unchanged by the PHP backend. */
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

/** Loads the form definition and example records bundled with the interface. */
@Injectable({ providedIn: 'root' })
export class PredictionService {
  async loadSchema(): Promise<Schema> {
    const schema = await this.asset<Schema>('schema.json');
    if (!Array.isArray(schema.features) || !Array.isArray(schema.groups)) {
      throw new Error('Schema response is missing features or groups.');
    }
    return schema;
  }

  async loadExamples(): Promise<Record<string, Record<string, string | number>>> {
    const [normal, attack] = await Promise.all([
      this.asset<Record<string, string | number>>('test_payload_normal.json'),
      this.asset<Record<string, string | number>>('test_payload.json'),
    ]);
    return { normal, attack };
  }

  private async asset<T>(filename: string): Promise<T> {
    const response = await fetch(new URL(`assets/${filename}`, document.baseURI));
    if (!response.ok) {
      throw new Error(`${filename} request failed (${response.status})`);
    }
    return response.json() as Promise<T>;
  }
}
