import { Component, Input, ChangeDetectionStrategy } from '@angular/core';


import { ContactInfo } from '@core/models';
import { ContactLinkComponent } from '../../components/contact-link/contact-link.component';
import { ContactFormComponent } from '../../components/contact-form/contact-form.component';

@Component({
  selector: 'app-contact-section',
  imports: [ContactLinkComponent, ContactFormComponent],
  templateUrl: './contact-section.component.html',
  changeDetection: ChangeDetectionStrategy.Eager,
  styleUrls: ['./contact-section.component.scss']
})
export class ContactSectionComponent {
  @Input() contactInfo: ContactInfo[] = [];
  @Input() projectTypes: { value: string; label: string }[] = [];
  @Input() apiUnavailable = false;
}
