import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ApiService, STATIC_DEMO, SavedPrediction, SavedPredictionDetail, errorMessage } from '../api.service';
import { ResultPanel } from '../result-panel';

/** The signed-in user's saved predictions. */
@Component({
  imports: [DatePipe, DecimalPipe, ResultPanel, RouterLink],
  selector: 'app-history-page',
  template: `
    <header class="page-head">
      <h1>My results</h1>
      <p class="lede">Your 100 most recent classifications, newest first.</p>
    </header>
    @if (staticDemo) {
      <p class="alert notice">This static demo has no backend, so saved results are not available here.</p>
    }
    @if (error()) {
      <p class="alert error" role="alert">{{ error() }}</p>
    }
    @if (items(); as predictions) {
      <div class="workspace">
        <div class="panel table-wrap">
          <table>
            <thead>
              <tr><th>When</th><th>Input</th><th>Prediction</th><th>P(attack)</th><th>Family</th><th></th></tr>
            </thead>
            <tbody>
              @for (item of predictions; track item.id) {
                <tr>
                  <td>{{ item.created_at | date: 'medium' }}</td>
                  <td>
                    @if (item.record_id) {
                      <a [routerLink]="['/records', item.record_id]">#{{ item.record_id }}</a>
                      {{ item.true_attack_type }}
                    } @else {
                      Manual entry
                    }
                  </td>
                  <td>{{ item.prediction }}</td>
                  <td>{{ item.attack_probability * 100 | number: '1.1-1' }}%</td>
                  <td>{{ item.family }}</td>
                  <td><button class="button secondary" type="button" (click)="open(item.id)">View</button></td>
                </tr>
              } @empty {
                <tr>
                  <td colspan="6">
                    Nothing saved yet. Open a record in the <a routerLink="/records">catalogue</a> to classify it.
                  </td>
                </tr>
              }
            </tbody>
          </table>
        </div>
        <aside class="side-column">
          @if (selected(); as detail) {
            <app-result-panel [prediction]="detail.result" [truth]="truth(detail)" />
          }
        </aside>
      </div>
    }
  `,
})
export class HistoryPage {
  private readonly api = inject(ApiService);

  readonly staticDemo = STATIC_DEMO;
  readonly items = signal<SavedPrediction[] | null>(null);
  readonly selected = signal<SavedPredictionDetail | null>(null);
  readonly error = signal('');

  constructor() {
    if (!STATIC_DEMO) {
      this.api.predictions().subscribe({
        next: items => this.items.set(items),
        error: (error: unknown) => this.error.set(errorMessage(error)),
      });
    }
  }

  open(id: number) {
    this.api.prediction(id).subscribe({
      next: detail => this.selected.set(detail),
      error: (error: unknown) => this.error.set(errorMessage(error)),
    });
  }

  truth(detail: SavedPredictionDetail) {
    return detail.true_attack_type && detail.true_family
      ? { attack_type: detail.true_attack_type, family: detail.true_family }
      : null;
  }
}
