import { Component, Input, ChangeDetectionStrategy } from '@angular/core';


@Component({
  selector: 'app-tech-badge',
  imports: [],
  templateUrl: './tech-badge.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./tech-badge.component.scss']
})
export class TechBadgeComponent {
  @Input({ required: true }) name!: string;
  @Input() variant: 'default' | 'primary' | 'outline' = 'default';
  @Input() size: 'sm' | 'md' = 'md';
}
