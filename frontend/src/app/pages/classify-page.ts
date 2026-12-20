import { DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ApiService, FeatureValues, RecordDetail, STATIC_DEMO, errorMessage } from '../api.service';
import { FeatureSpec, PredictionResponse, PredictionService, Schema } from '../prediction.service';
import { ResultPanel } from '../result-panel';

/** Form with the 34 model inputs, filled by hand, from an example or from the catalogue. */
@Component({
  imports: [DecimalPipe, FormsModule, ResultPanel],
  selector: 'app-classify-page',
  templateUrl: './classify-page.html',
})
export class ClassifyPage {
  private readonly api = inject(ApiService);
  private readonly assets = inject(PredictionService);

  readonly staticDemo = STATIC_DEMO;
  readonly schema = signal<Schema | null>(null);
  readonly examples = signal<Record<string, FeatureValues>>({});
  readonly loadedRecord = signal<RecordDetail | null>(null);
  readonly submitting = signal(false);
  readonly error = signal('');
  readonly result = signal<PredictionResponse | null>(null);
  readonly resultTruth = signal<RecordDetail | null>(null);
  values: Record<string, string | number | null> = {};
  serviceSearch = '';

  constructor() {
    void this.loadAssets();
  }

  private async loadAssets() {
    try {
      const schema = await this.assets.loadSchema();
      this.values = Object.fromEntries(schema.features.map(feature => [
        feature.name,
        feature.kind === 'category' ? feature.options?.[0] ?? '' : feature.median ?? 0,
      ]));
      this.schema.set(schema);
      this.examples.set(await this.assets.loadExamples());
    } catch {
      this.error.set('Could not load the model input form.');
    }
  }

  groupedFeatures(schema: Schema, group: string) {
    return schema.features.filter(feature => feature.group === group);
  }

  serviceOptions(feature: FeatureSpec) {
    const options = feature.options ?? [];
    const query = this.serviceSearch.trim().toLowerCase();
    if (feature.name !== 'service' || !query) {
      return options;
    }
    return options.filter(option => option.toLowerCase().includes(query));
  }

  loadExample(name: string) {
    const example = this.examples()[name];
    if (example) {
      this.fill(example, null);
    }
  }

  loadRandom() {
    this.api.randomRecord().subscribe({
      next: record => this.fill(record.features, record),
      error: (error: unknown) => this.error.set(errorMessage(error)),
    });
  }

  private fill(values: FeatureValues, record: RecordDetail | null) {
    this.values = { ...values };
    this.loadedRecord.set(record);
    this.result.set(null);
    this.error.set('');
  }

  submit() {
    const schema = this.schema();
    if (!schema || this.submitting()) {
      return;
    }
    this.error.set('');
    this.result.set(null);
    const features: FeatureValues = {};
    for (const feature of schema.features) {
      const value = this.values[feature.name];
      if (value === null || value === undefined || value === '') {
        this.error.set(`Enter a value for ${feature.label}.`);
        return;
      }
      features[feature.name] = feature.kind === 'category' ? String(value) : Number(value);
    }

    // An edited catalogue record no longer has a known true label.
    const record = this.loadedRecord();
    const unchanged = record !== null &&
      Object.entries(features).every(([name, value]) => record.features[name] === value);
    this.submitting.set(true);
    this.api.predict(unchanged ? { record_id: record.id } : { features }).subscribe({
      next: saved => {
        this.resultTruth.set(unchanged ? record : null);
        this.result.set(saved.result);
        this.submitting.set(false);
      },
      error: (error: unknown) => {
        this.error.set(errorMessage(error));
        this.submitting.set(false);
      },
    });
  }
}
