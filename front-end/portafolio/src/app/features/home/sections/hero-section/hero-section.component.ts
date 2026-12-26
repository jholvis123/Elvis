import { Component, Input, OnInit, OnDestroy, OnChanges, SimpleChanges, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';

import { TechBadgeComponent } from '@shared/ui/tech-badge/tech-badge.component';
import { CodeBlockComponent } from '../../components/code-block/code-block.component';
import { IconComponent } from '@shared/icons/icon.component';

@Component({
  selector: 'app-hero-section',
  imports: [
    CommonModule,
    RouterLink,
    TechBadgeComponent,
    CodeBlockComponent,
    IconComponent
  ],
  templateUrl: './hero-section.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./hero-section.component.scss']
})
export class HeroSectionComponent implements OnInit, OnDestroy, OnChanges {
  @Input() technologies: string[] = [];
  @Input() roles: string[] = [];
  /** Absolute resolved avatar URL (or null). */
  @Input() avatarUrl: string | null = null;
  /** Hide the projects CTA when nothing is published. */
  @Input() showProjectsCta = false;

  currentRole = '';
  prefersReducedMotion = false;
  avatarBroken = false;

  private roleIndex = 0;
  private charIndex = 0;
  private isDeleting = false;
  private readonly typingSpeed = 100;
  private typingInterval: ReturnType<typeof setTimeout> | null = null;
  private typingStarted = false;

  ngOnInit(): void {
    this.prefersReducedMotion =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    this.tryStartTyping();
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['roles'] && !changes['roles'].firstChange) {
      this.resetTyping();
      this.tryStartTyping();
    }
    if (changes['avatarUrl']) {
      this.avatarBroken = false;
    }
  }

  ngOnDestroy(): void {
    this.clearTyping();
  }

  /** Avatar del perfil; si falta o falla, el logo del sitio. */
  get avatarSrc(): string {
    return this.avatarUrl && !this.avatarBroken ? this.avatarUrl : 'assets/imagen.jpg';
  }

  onAvatarError(): void {
    this.avatarBroken = true;
  }

  private tryStartTyping(): void {
    if (!this.roles.length || this.typingStarted) {
      return;
    }
    this.typingStarted = true;
    if (this.prefersReducedMotion) {
      this.currentRole = this.roles[0];
      return;
    }
    this.startTyping();
  }

  private resetTyping(): void {
    this.clearTyping();
    this.typingStarted = false;
    this.currentRole = '';
    this.roleIndex = 0;
    this.charIndex = 0;
    this.isDeleting = false;
  }

  private clearTyping(): void {
    if (this.typingInterval) {
      clearTimeout(this.typingInterval);
      this.typingInterval = null;
    }
  }

  private startTyping(): void {
    const type = (): void => {
      if (!this.roles.length) {
        return;
      }
      const currentText = this.roles[this.roleIndex];

      if (this.isDeleting) {
        this.currentRole = currentText.substring(0, this.charIndex - 1);
        this.charIndex--;
      } else {
        this.currentRole = currentText.substring(0, this.charIndex + 1);
        this.charIndex++;
      }

      let speed = this.isDeleting ? 50 : this.typingSpeed;

      if (!this.isDeleting && this.charIndex === currentText.length) {
        speed = 2000;
        this.isDeleting = true;
      } else if (this.isDeleting && this.charIndex === 0) {
        this.isDeleting = false;
        this.roleIndex = (this.roleIndex + 1) % this.roles.length;
        speed = 500;
      }

      this.typingInterval = setTimeout(type, speed);
    };

    type();
  }
}
