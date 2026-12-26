import { Component, Input, ChangeDetectionStrategy } from '@angular/core';


@Component({
    selector: 'app-error-message',
    imports: [],
    template: `
    <div class="bg-red-500/20 border border-red-500/50 rounded-lg p-6 text-center" [class]="customClass">
      <p class="text-red-200">{{ message }}</p>
      <ng-content></ng-content>
    </div>
  `,
    changeDetection: ChangeDetectionStrategy.Eager,
    styles: []
})
export class ErrorMessageComponent {
    @Input() message = 'Ha ocurrido un error';
    @Input() customClass = '';
}
