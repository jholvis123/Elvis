import { Component, OnInit, inject, ChangeDetectionStrategy } from '@angular/core';

import { RouterLink } from '@angular/router';
import { ContactService } from '@core/services/contact.service';

@Component({
  selector: 'app-footer',
  imports: [RouterLink],
  templateUrl: './footer.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./footer.component.scss']
})
export class FooterComponent implements OnInit {
  private readonly contactService = inject(ContactService);

  currentYear = new Date().getFullYear();
  email = '';

  ngOnInit(): void {
    this.contactService.getContactInfo().subscribe({
      next: (items) => {
        this.email = items.find(item => item.type === 'email')?.value || '';
      }
    });
  }
}
