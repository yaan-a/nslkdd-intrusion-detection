import { KeyValuePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ApiService, RecordDetail, SavedPredictionDetail, errorMessage } from '../api.service';
import { ResultPanel } from '../result-panel';

/** One catalogue record: its 34 model inputs, its true label and a classify action. */
@Component({
  imports: [KeyValuePipe, ResultPanel, RouterLink],
  selector: 'app-record-page',
  template: `
    <p><a routerLink="/records">Back to the catalogue</a></p>
    @if (error()) {
      <p class="alert error" role="alert">{{ error() }}</p>
    }
    @if (record(); as item) {
      <header class="page-head">
        <h1>Record #{{ item.id }}</h1>
        <p class="lede">
          True label: <strong>{{ item.attack_type }}</strong> ({{ item.family }}).
          {{ item.protocol_type }} connection to {{ item.service }}.
        </p>
      </header>
      <div class="workspace">
        <section class="panel feature-list">
          <h2>Model inputs</h2>
          <dl>
            @for (feature of item.features | keyvalue: keepOrder; track feature.key) {
              <div><dt>{{ feature.key }}</dt><dd>{{ feature.value }}</dd></div>
            }
          </dl>
        </section>
        <aside class="side-column">
          <section class="panel submit-panel">
            <h2>Classify this record</h2>
            <p>The PHP backend sends it to the research models and saves the result to your history.</p>
            <button class="button primary" type="button" [disabled]="busy()" (click)="classify(item)">
              {{ busy() ? 'Evaluating...' : 'Classify record' }}
            </button>
          </section>
          @if (saved(); as prediction) {
            <app-result-panel [prediction]="prediction.result" [truth]="item" />
          }
        </aside>
      </div>
    }
  `,
})
export class RecordPageComponent {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly record = signal<RecordDetail | null>(null);
  readonly saved = signal<SavedPredictionDetail | null>(null);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly keepOrder = () => 0;

  constructor() {
    this.api.record(Number(inject(ActivatedRoute).snapshot.paramMap.get('id'))).subscribe({
      next: record => this.record.set(record),
      error: (error: unknown) => this.error.set(errorMessage(error)),
    });
  }

  classify(record: RecordDetail) {
    if (!this.api.user()) {
      void this.router.navigate(['/login'], { queryParams: { returnUrl: this.router.url } });
      return;
    }
    this.busy.set(true);
    this.error.set('');
    this.api.predict({ record_id: record.id }).subscribe({
      next: saved => {
        this.saved.set(saved);
        this.busy.set(false);
      },
      error: (error: unknown) => {
        this.error.set(errorMessage(error));
        this.busy.set(false);
      },
    });
  }
}
