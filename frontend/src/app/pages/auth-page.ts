import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { ApiService, STATIC_DEMO, errorMessage } from '../api.service';

/** Sign in and create account; the route data picks the mode. */
@Component({
  imports: [FormsModule, RouterLink],
  selector: 'app-auth-page',
  template: `
    <section class="panel auth">
      <h1>{{ registering ? 'Create an account' : 'Sign in' }}</h1>
      <p class="lede">An account lets you classify connections and keep your results.</p>
      @if (staticDemo) {
        <p class="alert notice">This static demo has no backend, so accounts are not available here.</p>
      }
      @if (error()) {
        <p class="alert error" role="alert">{{ error() }}</p>
      }
      <form (ngSubmit)="submit()">
        @if (registering) {
          <label class="field">
            <span class="field-label">Name</span>
            <input name="name" [(ngModel)]="name" autocomplete="name" maxlength="100" required />
          </label>
        }
        <label class="field">
          <span class="field-label">Email</span>
          <input type="email" name="email" [(ngModel)]="email" autocomplete="email" required />
        </label>
        <label class="field">
          <span class="field-label">Password</span>
          <input
            type="password"
            name="password"
            [(ngModel)]="password"
            [autocomplete]="registering ? 'new-password' : 'current-password'"
            required
          />
          @if (registering) {
            <span class="field-help">At least 8 characters.</span>
          }
        </label>
        <button class="button primary" type="submit" [disabled]="busy() || staticDemo">
          {{ registering ? 'Create account' : 'Sign in' }}
        </button>
      </form>
      <p class="switch">
        @if (registering) {
          Already registered? <a routerLink="/login" queryParamsHandling="preserve">Sign in</a>
        } @else {
          New here? <a routerLink="/register" queryParamsHandling="preserve">Create an account</a>
        }
      </p>
    </section>
  `,
})
export class AuthPage {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);

  readonly registering = this.route.snapshot.data['mode'] === 'register';
  readonly staticDemo = STATIC_DEMO;
  readonly busy = signal(false);
  readonly error = signal('');
  name = '';
  email = '';
  password = '';

  submit() {
    this.busy.set(true);
    this.error.set('');
    const request = this.registering
      ? this.api.register(this.name, this.email, this.password)
      : this.api.login(this.email, this.password);
    request.subscribe({
      next: () => void this.router.navigateByUrl(this.route.snapshot.queryParamMap.get('returnUrl') ?? '/records'),
      error: (error: unknown) => {
        this.error.set(errorMessage(error));
        this.busy.set(false);
      },
    });
  }
}
