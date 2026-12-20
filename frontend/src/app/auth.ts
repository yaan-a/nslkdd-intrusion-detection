import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { ApiService, STATIC_DEMO } from './api.service';

/** Adds the session token to API calls and ends the session when it is rejected. */
export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const api = inject(ApiService);
  const token = api.token();
  if (!token || !request.url.startsWith(api.baseUrl)) {
    return next(request);
  }
  return next(request.clone({ setHeaders: { Authorization: `Bearer ${token}` } })).pipe(
    catchError((error: unknown) => {
      if (error instanceof HttpErrorResponse && error.status === 401 && api.token() === token) {
        api.setSession(null);
      }
      return throwError(() => error);
    }),
  );
};

/** Pages that save or show personal results need an account. */
export const signedIn: CanActivateFn = (_route, state) =>
  STATIC_DEMO || inject(ApiService).user() !== null ||
  inject(Router).createUrlTree(['/login'], { queryParams: { returnUrl: state.url } });
