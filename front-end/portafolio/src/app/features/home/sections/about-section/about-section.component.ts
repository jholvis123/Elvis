import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

import { Highlight } from '@core/models';
import { IconComponent } from '@shared/icons/icon.component';
import { StatCardComponent } from '../../components/stat-card/stat-card.component';

@Component({
  selector: 'app-about-section',
  standalone: true,
  imports: [CommonModule, IconComponent, StatCardComponent],
  templateUrl: './about-section.component.html',
  styleUrls: ['./about-section.component.scss']
})
export class AboutSectionComponent {
  @Input() aboutPoints: string[] = [];
  @Input() highlights: Highlight[] = [];
}
