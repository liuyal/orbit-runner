import { Routes } from '@angular/router';
import { Status } from './view/status/status';

export const routes: Routes = [
  { path: '', redirectTo: 'status', pathMatch: 'full' },
  { path: 'status', component: Status },
  {
    path: 'dashboard',
    loadComponent: () => import('./view/dashboard/dashboard').then((m) => m.Dashboard)
  }
];
