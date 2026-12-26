import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ProjectSummary } from '@core/models';
import { IconComponent } from '@shared/icons/icon.component';
import { TechBadgeComponent } from '@shared/ui/tech-badge/tech-badge.component';

@Component({
  selector: 'app-project-card',
  standalone: true,
  imports: [CommonModule, RouterLink, IconComponent, TechBadgeComponent],
  templateUrl: './project-card.component.html',
  styleUrls: ['./project-card.component.scss']
})
export class ProjectCardComponent {
  @Input({ required: true }) project!: ProjectSummary;

  get tags(): string[] {
    return (this.project?.technologies ?? []).slice(0, 3);
  }
}
