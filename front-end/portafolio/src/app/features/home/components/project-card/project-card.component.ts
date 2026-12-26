import { Component, Input, ChangeDetectionStrategy } from '@angular/core';

import { RouterLink } from '@angular/router';
import { ProjectSummary } from '@core/models';
import { IconComponent } from '@shared/icons/icon.component';
import { TechBadgeComponent } from '@shared/ui/tech-badge/tech-badge.component';

@Component({
  selector: 'app-project-card',
  imports: [RouterLink, IconComponent, TechBadgeComponent],
  templateUrl: './project-card.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./project-card.component.scss']
})
export class ProjectCardComponent {
  @Input({ required: true }) project!: ProjectSummary;

  get tags(): string[] {
    return (this.project?.technologies ?? []).slice(0, 3);
  }
}
