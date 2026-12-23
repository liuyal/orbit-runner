import { Component, OnInit, OnDestroy, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { StatusTableComponent } from '../../component/status-table/status.table.component';

@Component({
  selector: 'app-status',
  standalone: true,
  imports: [
    CommonModule,
    StatusTableComponent
  ],
  styleUrls: ['./status.css'],
  changeDetection: ChangeDetectionStrategy.Eager,
  templateUrl: './status.html'
})

export class Status implements OnInit, OnDestroy {

  ngOnInit(): void {
  }

  ngOnDestroy(): void {
  }
}
