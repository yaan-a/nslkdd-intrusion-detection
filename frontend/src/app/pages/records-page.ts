import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService, RecordPage, STATIC_DEMO, errorMessage } from '../api.service';
import { FAMILIES } from '../prediction.service';

/** Searchable catalogue of real KDDTest+ records. */
@Component({
  imports: [FormsModule, RouterLink],
  selector: 'app-records-page',
  template: `
    <header class="page-head">
      <h1>Record catalogue</h1>
      <p class="lede">Real connections from the NSL-KDD test set, 40 from each family.</p>
    </header>
    @if (staticDemo) {
      <p class="alert notice">This static demo has no backend, so the catalogue is not available here.</p>
    } @else {
      <form class="panel filters" (ngSubmit)="load(1)">
        <label class="field">
          <span class="field-label">Family</span>
          <select name="family" [(ngModel)]="family" (ngModelChange)="load(1)">
            <option value="">All families</option>
            @for (name of families; track name) {
              <option [value]="name">{{ name }}</option>
            }
          </select>
        </label>
        <label class="field">
          <span class="field-label">Attack type or service</span>
          <input type="search" name="search" [(ngModel)]="search" placeholder="for example neptune or http" />
        </label>
        <button class="button secondary" type="submit">Search</button>
      </form>
      @if (error()) {
        <p class="alert error" role="alert">{{ error() }}</p>
      }
      @if (result(); as data) {
        <div class="panel table-wrap">
          <table>
            <thead>
              <tr><th>Record</th><th>True label</th><th>Family</th><th>Protocol</th><th>Service</th></tr>
            </thead>
            <tbody>
              @for (record of data.items; track record.id) {
                <tr>
                  <td><a [routerLink]="['/records', record.id]">#{{ record.id }}</a></td>
                  <td>{{ record.attack_type }}</td>
                  <td>{{ record.family }}</td>
                  <td>{{ record.protocol_type }}</td>
                  <td>{{ record.service }}</td>
                </tr>
              } @empty {
                <tr><td colspan="5">No records match this search.</td></tr>
              }
            </tbody>
          </table>
        </div>
        <nav class="pager" aria-label="Catalogue pages">
          <button class="button secondary" type="button" [disabled]="data.page <= 1" (click)="load(data.page - 1)">
            Previous
          </button>
          <span>{{ data.total }} records, page {{ data.page }} of {{ pages(data) }}</span>
          <button
            class="button secondary"
            type="button"
            [disabled]="data.page >= pages(data)"
            (click)="load(data.page + 1)"
          >
            Next
          </button>
        </nav>
      }
    }
  `,
})
export class RecordsPage {
  private readonly api = inject(ApiService);

  readonly families = FAMILIES;
  readonly staticDemo = STATIC_DEMO;
  readonly result = signal<RecordPage | null>(null);
  readonly error = signal('');
  family = '';
  search = '';

  constructor() {
    if (!STATIC_DEMO) {
      this.load(1);
    }
  }

  load(page: number) {
    this.api.records(this.family, this.search, page).subscribe({
      next: result => {
        this.result.set(result);
        this.error.set('');
      },
      error: (error: unknown) => this.error.set(errorMessage(error)),
    });
  }

  pages(data: RecordPage) {
    return Math.max(1, Math.ceil(data.total / data.per_page));
  }
}
