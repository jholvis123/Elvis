import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-stat-card',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './stat-card.component.html',
  styleUrls: ['./stat-card.component.scss']
})
export class StatCardComponent {
  @Input({ required: true }) value!: string;
  @Input({ required: true }) label!: string;
  @Input() delay = 0;

  /** Permite cortar la línea después de + / & y no a mitad de palabra. */
  get displayValue(): string {
    return this.value.replace(/([+/&])/g, '$1\u200b');
  }
}
