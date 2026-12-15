import { Routes } from '@angular/router';
import { RunnersStatus } from './view/runners-status/runners.status';

export const routes: Routes = [
  { path: '', redirectTo: 'runner-status', pathMatch: 'full' },
  { path: 'runner-status', component: RunnersStatus },
];
