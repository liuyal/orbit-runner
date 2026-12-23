import { Component, OnInit, OnDestroy, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RunnersStatusTableComponent } from '../../component/runners-status-table/runners.status.table.component';

@Component({
  selector: 'app-runners-status',
  standalone: true,
  imports: [
    CommonModule,
    RunnersStatusTableComponent
  ],
  styleUrls: ['./runners.status.css'],
  changeDetection: ChangeDetectionStrategy.Eager,
  templateUrl: './runners.status.html'
})

export class RunnersStatus implements OnInit, OnDestroy {

  ngOnInit(): void {
  }

  ngOnDestroy(): void {
  }
}
