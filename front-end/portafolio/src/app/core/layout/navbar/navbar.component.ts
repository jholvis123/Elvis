import { Component, HostListener, OnDestroy, OnInit, inject, ChangeDetectionStrategy } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterLink, RouterLinkActive } from '@angular/router';
import { AuthService } from '@core/services/auth.service';
import { ApiAvailabilityService } from '@core/services/api-availability.service';
import { SectionVisibilityService } from '@core/services/section-visibility.service';
import { IconComponent } from '@shared/icons/icon.component';

@Component({
  selector: 'app-navbar',
  imports: [CommonModule, RouterLink, RouterLinkActive, IconComponent],
  templateUrl: './navbar.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./navbar.component.scss']
})
export class NavbarComponent implements OnInit, OnDestroy {
  public readonly authService = inject(AuthService);
  public readonly apiAvailability = inject(ApiAvailabilityService);
  public readonly sections = inject(SectionVisibilityService);
  private readonly router = inject(Router);
  isMenuOpen = false;
  avatarSrc = 'assets/imagen.jpg';
  private readonly avatarFallback =
    'https://ui-avatars.com/api/?name=Elvis&background=0D8ABC&color=fff';

  ngOnInit(): void {
    this.sections.ensureLoaded();
  }

  onAvatarError(): void {
    if (this.avatarSrc !== this.avatarFallback) {
      this.avatarSrc = this.avatarFallback;
    }
  }

  /** El menú de administrador tiene más enlaces y necesita más ancho (xl en vez de lg). */
  private get desktopMenuWidth(): number {
    return this.authService.isAdmin ? 1280 : 1024;
  }

  /** Mostrar login/salir solo si la API está disponible. */
  get showAuthLinks(): boolean {
    return this.apiAvailability.isApiAvailable();
  }

  logout(): void {
    this.authService.logout().subscribe({
      next: () => {
        this.router.navigate(['/']);
        this.closeMenu();
      },
      error: () => {
        this.router.navigate(['/']);
        this.closeMenu();
      }
    });
  }

  toggleMenu(): void {
    this.isMenuOpen = !this.isMenuOpen;
    this.syncBodyScroll();
  }

  closeMenu(): void {
    this.isMenuOpen = false;
    this.syncBodyScroll();
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    if (this.isMenuOpen) {
      this.closeMenu();
    }
  }

  @HostListener('window:resize')
  onResize(): void {
    if (this.isMenuOpen && window.innerWidth >= this.desktopMenuWidth) {
      this.closeMenu();
    }
  }

  ngOnDestroy(): void {
    document.body.style.overflow = '';
  }

  private syncBodyScroll(): void {
    document.body.style.overflow = this.isMenuOpen ? 'hidden' : '';
  }
}
