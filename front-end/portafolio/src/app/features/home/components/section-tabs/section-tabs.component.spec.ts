import { ComponentFixture, TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { RouterTestingModule } from '@angular/router/testing';

import { SectionTabsComponent } from './section-tabs.component';

describe('SectionTabsComponent', () => {
  let fixture: ComponentFixture<SectionTabsComponent>;
  let targets: HTMLElement[];

  const addTarget = (id: string, top: number): HTMLElement => {
    const el = document.createElement('div');
    el.id = id;
    spyOn(el, 'getBoundingClientRect').and.returnValue({ top } as DOMRect);
    document.body.appendChild(el);
    targets.push(el);
    return el;
  };

  beforeEach(() => {
    targets = [];
    TestBed.configureTestingModule({ imports: [SectionTabsComponent, RouterTestingModule] });
    fixture = TestBed.createComponent(SectionTabsComponent);
    fixture.componentInstance.tabs = [
      { id: 'tab-a', label: 'A', icon: 'home' },
      { id: 'tab-b', label: 'B', icon: 'folder' },
      { id: 'tab-c', label: 'C', icon: 'envelope' },
    ];
    fixture.detectChanges();
  });

  afterEach(() => targets.forEach(el => el.remove()));

  it('marca la última sección que ya se alcanzó', () => {
    addTarget('tab-a', -500);
    addTarget('tab-b', 10);
    addTarget('tab-c', 5000);

    fixture.componentInstance.updateActive();
    fixture.detectChanges();

    const active = fixture.nativeElement.querySelectorAll('[aria-current="true"]');
    expect(active.length).toBe(1);
    expect(active[0].textContent).toContain('B');
  });

  it('vuelve a la sección aunque la URL ya apunte a ella', () => {
    const el = addTarget('tab-b', 0);
    const scroll = spyOn(el, 'scrollIntoView');
    spyOnProperty(TestBed.inject(Router), 'url').and.returnValue('/#tab-b');

    fixture.componentInstance.onTabClick('tab-b');
    fixture.componentInstance.onTabClick('tab-c');

    expect(scroll).toHaveBeenCalledTimes(1);
  });

  it('reserva espacio en la página y lo libera al salir', () => {
    expect(document.body.classList).toContain('has-section-tabs');
    fixture.destroy();
    expect(document.body.classList).not.toContain('has-section-tabs');
  });
});
