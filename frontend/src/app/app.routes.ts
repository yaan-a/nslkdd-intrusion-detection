import { Routes } from '@angular/router';
import { signedIn } from './auth';
import { AuthPage } from './pages/auth-page';
import { ClassifyPage } from './pages/classify-page';
import { HistoryPage } from './pages/history-page';
import { RecordPageComponent } from './pages/record-page';
import { RecordsPage } from './pages/records-page';
import { STATIC_DEMO } from './api.service';

export const routes: Routes = [
  // The static demo has no catalogue, so it opens on the form.
  { path: '', pathMatch: 'full', redirectTo: STATIC_DEMO ? 'classify' : 'records' },
  { path: 'records', component: RecordsPage, title: 'Record catalogue' },
  { path: 'records/:id', component: RecordPageComponent, title: 'Record' },
  { path: 'classify', component: ClassifyPage, canActivate: [signedIn], title: 'Classify a connection' },
  { path: 'history', component: HistoryPage, canActivate: [signedIn], title: 'My results' },
  { path: 'login', component: AuthPage, data: { mode: 'login' }, title: 'Sign in' },
  { path: 'register', component: AuthPage, data: { mode: 'register' }, title: 'Create an account' },
  { path: '**', redirectTo: '' },
];
