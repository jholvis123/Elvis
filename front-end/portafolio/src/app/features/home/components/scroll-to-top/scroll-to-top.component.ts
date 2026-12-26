import { Component, Input, Output, EventEmitter } from '@angular/core';

import { IconComponent } from '@shared/icons/icon.component';

@Component({
  selector: 'app-scroll-to-top',
  imports: [IconComponent],
  templateUrl: './scroll-to-top.component.html',
  styleUrls: ['./scroll-to-top.component.scss']
})
export class ScrollToTopComponent {
  @Input() show = false;
  @Output() scrollTop = new EventEmitter<void>();

  onClick(): void {
    this.scrollTop.emit();
  }
}
