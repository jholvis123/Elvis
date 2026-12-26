import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ExperienceItem } from '@core/models';
import { ExperienceSectionComponent } from './experience-section.component';

const item = (id: string, extra: Partial<ExperienceItem> = {}): ExperienceItem => ({
  id, title: `Puesto ${id}`, organization: null, kind: 'project', location: null,
  start_date: '2025-12', end_date: null, current: true, summary: 'Resumen',
  highlights: [], technologies: [], links: {}, order: 1, ...extra,
} as ExperienceItem);

describe('ExperienceSectionComponent', () => {
  let fixture: ComponentFixture<ExperienceSectionComponent>;
  const cards = (): HTMLDetailsElement[] =>
    Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('details'));

  beforeEach(() => {
    TestBed.configureTestingModule({ imports: [ExperienceSectionComponent] });
    fixture = TestBed.createComponent(ExperienceSectionComponent);
    fixture.componentInstance.items = [item('1'), item('2')];
    fixture.detectChanges();
  });

  it('abre solo la primera experiencia', () => {
    expect(cards().map(c => c.open)).toEqual([true, false]);
  });

  it('respeta lo que abre o cierra el visitante', () => {
    cards()[0].open = false;
    cards()[1].open = true;
    fixture.detectChanges();
    expect(cards().map(c => c.open)).toEqual([false, true]);
  });

  it('no repite el mes cuando empieza y termina en el mismo', () => {
    const range = (extra: Partial<ExperienceItem>): string =>
      fixture.componentInstance.formatDateRange(item('x', { start_date: '2026-03', current: false, ...extra }));

    expect(range({ end_date: '2026-03' })).not.toContain('—');
    expect(range({ end_date: '2026-05' })).toContain('—');
  });
});
