import { Component, Input, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
    selector: 'app-empty-state',
    standalone: true,
    imports: [CommonModule],
    templateUrl: './empty.state.component.html',
    changeDetection: ChangeDetectionStrategy.Eager,
    styleUrls: ['./empty.state.component.css']
})

export class EmptyStateComponent {
    @Input() visible: boolean = true;
    @Input() message: string = '';
}
