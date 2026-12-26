import { DOCUMENT, CommonModule } from '@angular/common';
import { Component, HostListener, Input, OnDestroy, OnInit, inject } from '@angular/core';
import { Router, RouterLink } from '@angular/router';

import { IconComponent } from '@shared/icons/icon.component';
import { IconName } from '@shared/icons/icon.registry';

export interface SectionTab {
  /** id del título (o sección) al que lleva la pestaña. */
  id: string;
  label: string;
  icon: IconName;
}

const BODY_CLASS = 'has-section-tabs';

/** Barra inferior de la portada en celular y tablet. */
@Component({
  selector: 'app-section-tabs',
  standalone: true,
  imports: [CommonModule, RouterLink, IconComponent],
  templateUrl: './section-tabs.component.html',
  styleUrls: ['./section-tabs.component.scss']
})
export class SectionTabsComponent implements OnInit, OnDestroy {
  @Input() tabs: SectionTab[] = [];
  activeId = 'hero';

  private readonly document = inject(DOCUMENT);
  private readonly router = inject(Router);

  ngOnInit(): void {
    // Reserva espacio bajo el pie de página, que está fuera de este componente.
    this.document.body.classList.add(BODY_CLASS);
  }

  ngOnDestroy(): void {
    this.document.body.classList.remove(BODY_CLASS);
  }

  @HostListener('window:scroll')
  @HostListener('window:resize')
  updateActive(): void {
    const limit = window.innerHeight * 0.45;
    let active = this.tabs[0]?.id ?? '';
    for (const tab of this.tabs) {
      const el = this.document.getElementById(tab.id);
      if (el && el.getBoundingClientRect().top <= limit) {
        active = tab.id;
      }
    }
    this.activeId = active;
  }

  /** El router ignora un enlace a la URL actual: se vuelve a la sección a mano. */
  onTabClick(id: string): void {
    if (this.router.url.split('#')[1] === id) {
      this.document.getElementById(id)?.scrollIntoView();
    }
  }

  trackById(_: number, tab: SectionTab): string {
    return tab.id;
  }
}
