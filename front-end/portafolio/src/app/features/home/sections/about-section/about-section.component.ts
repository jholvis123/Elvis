import { Component, Input, ChangeDetectionStrategy } from '@angular/core';


import { Highlight } from '@core/models';
import { IconComponent } from '@shared/icons/icon.component';
import { StatCardComponent } from '../../components/stat-card/stat-card.component';

@Component({
  selector: 'app-about-section',
  imports: [IconComponent, StatCardComponent],
  templateUrl: './about-section.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./about-section.component.scss']
})
export class AboutSectionComponent {
  @Input() aboutPoints: string[] = [];
  @Input() highlights: Highlight[] = [];
}
