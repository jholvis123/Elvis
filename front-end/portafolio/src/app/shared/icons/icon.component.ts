import { ChangeDetectionStrategy, Component, Input } from '@angular/core';
import { NgClass } from '@angular/common';
import { NgIcon, provideIcons } from '@ng-icons/core';
import { ICONS, IconName } from './icon.registry';

export { HIGHLIGHT_ICON_NAMES } from './icon.registry';
export type { IconName } from './icon.registry';

/** NgIcon busca los iconos por su nombre en camelCase. */
const toCamelCase = (name: string): string =>
  name.replace(/-(\w)/g, (_, char: string) => char.toUpperCase());

const REGISTERED_ICONS = Object.fromEntries(
  Object.entries(ICONS).map(([name, svg]) => [toCamelCase(name), svg])
);

@Component({
  selector: 'app-icon',
  standalone: true,
  imports: [NgClass, NgIcon],
  viewProviders: [provideIcons(REGISTERED_ICONS)],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <span
      class="block"
      [ngClass]="cssClass"
      [attr.aria-hidden]="ariaLabel ? null : true"
      [attr.aria-label]="ariaLabel || null"
      [attr.role]="ariaLabel ? 'img' : null">
      <ng-icon size="100%" [name]="name" [strokeWidth]="strokeWidth"></ng-icon>
    </span>
  `,
  // Un <span> "inline" ignora ancho y alto: sin esto el icono ocuparía todo el contenedor.
  styles: ['ng-icon { display: block; } span.inline { display: inline-block; vertical-align: middle; }'],
})
export class IconComponent {
  @Input({ required: true }) name!: IconName;
  @Input() cssClass = 'w-5 h-5';
  @Input() strokeWidth = 1.5;
  @Input() ariaLabel?: string;
}
