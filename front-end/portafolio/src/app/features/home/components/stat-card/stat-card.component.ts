import { Component, Input, ChangeDetectionStrategy } from '@angular/core';


@Component({
  selector: 'app-stat-card',
  imports: [],
  templateUrl: './stat-card.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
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
