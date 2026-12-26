import { Component, Input, ChangeDetectionStrategy } from '@angular/core';

import { RouterLink } from '@angular/router';
import { ProjectSummary } from '@core/models';
import { ProjectCardComponent } from '../../components/project-card/project-card.component';
import { IconComponent } from '@shared/icons/icon.component';

@Component({
  selector: 'app-projects-section',
  imports: [RouterLink, ProjectCardComponent, IconComponent],
  templateUrl: './projects-section.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./projects-section.component.scss']
})
export class ProjectsSectionComponent {
  @Input() projects: ProjectSummary[] = [];
  @Input() loading = false;
  @Input() apiUnavailable = false;
}
