import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';
import { IconComponent } from '@shared/icons/icon.component';

/** Acceso desde la portada a los retos CTF y los writeups publicados. */
@Component({
  selector: 'app-lab-section',
  standalone: true,
  imports: [CommonModule, RouterLink, IconComponent],
  templateUrl: './lab-section.component.html',
  styleUrls: ['./lab-section.component.scss']
})
export class LabSectionComponent {
  @Input() showCtf = false;
  @Input() showWriteups = false;
}
