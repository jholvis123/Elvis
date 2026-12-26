import {
    ChangeDetectionStrategy,
    ChangeDetectorRef,
    Component,
    ElementRef,
    HostListener,
    Input,
    OnChanges,
    OnDestroy,
    Renderer2,
    SecurityContext,
    SimpleChanges,
    ViewChild,
    inject,
    signal,
} from '@angular/core';
import { CommonModule } from '@angular/common';
import { DomSanitizer } from '@angular/platform-browser';
import { MarkdownService } from 'ngx-markdown';
import { IconComponent } from '@shared/icons/icon.component';
import { ICONS, IconName } from '@shared/icons/icon.registry';
import { Subscription, catchError, from, map, of } from 'rxjs';
import { WriteupsService } from '@features/writeups/services/writeups.service';

/** Icono de cada aviso, según la clase que genera el backend (callout-xxx). */
const CALLOUT_ICONS: Record<string, IconName> = {
    info: 'information-circle',
    warning: 'exclamation-triangle',
    danger: 'exclamation-triangle',
    tip: 'light-bulb',
    note: 'pencil-square',
    success: 'check-circle',
    question: 'question-mark-circle',
    quote: 'chat-bubble',
    example: 'clipboard-document',
    bug: 'bug-ant',
    abstract: 'document-text',
    todo: 'list-bullet',
    flag: 'flag',
    shell: 'command-line',
    exploit: 'lock-open',
};

@Component({
    selector: 'app-markdown-viewer',
    standalone: true,
    imports: [CommonModule, IconComponent],
    templateUrl: './markdown-viewer.component.html',
    styleUrls: ['./markdown-viewer.component.scss'],
    changeDetection: ChangeDetectionStrategy.OnPush,
})
export class MarkdownViewerComponent implements OnChanges, OnDestroy {
    private readonly writeupsService = inject(WriteupsService);
    private readonly markdownService = inject(MarkdownService);
    private readonly sanitizer = inject(DomSanitizer);
    private readonly renderer = inject(Renderer2);
    private readonly cdr = inject(ChangeDetectorRef);
    /** Renderizado de markdown en curso; se cancela al cambiar el contenido o destruir. */
    private renderSub: Subscription | null = null;
    private copyResetTimer: ReturnType<typeof setTimeout> | null = null;
    private copyUnlisteners: Array<() => void> = [];
    /** Pending decorate timer; cleared on re-render or component destroy. */
    private decorateTimer: ReturnType<typeof setTimeout> | null = null;

    @ViewChild('contentArea') contentArea?: ElementRef<HTMLElement>;

    @Input() content = '';
    @Input() html?: string;

    /** Always a sanitized HTML string — never SafeHtml / bypass. */
    renderedHtml = signal<string>('');
    isLoading = signal<boolean>(false);
    error = signal<string>('');
    lightboxImage = signal<string>('');
    /** aria-live polite region for copy feedback */
    copyStatus = signal<string>('');

    ngOnChanges(changes: SimpleChanges): void {
        if (changes['html'] || changes['content']) {
            this.cancelPendingRender();
        }
        if (changes['html'] && this.html) {
            this.setSanitizedHtml(this.html);
            this.isLoading.set(false);
            this.error.set('');
        } else if (changes['content'] && this.content && !this.html) {
            this.renderContent();
        } else if ((changes['content'] || changes['html']) && !this.content && !this.html) {
            this.isLoading.set(false);
            this.cancelPendingDecorate();
            this.clearCopyListeners();
            this.renderedHtml.set('');
        }
    }

    ngOnDestroy(): void {
        this.cancelPendingRender();
        this.cancelPendingDecorate();
        this.clearCopyListeners();
        if (this.copyResetTimer) {
            clearTimeout(this.copyResetTimer);
            this.copyResetTimer = null;
        }
    }

    /**
     * Client-side markdown via ngx-markdown (uses DomSanitizer internally),
     * then an explicit SecurityContext.HTML sanitize before [innerHTML].
     * Public CTF pages must not depend on authenticated /writeups/render-markdown.
     */
    private renderContent(): void {
        if (!this.content) {
            this.cancelPendingDecorate();
            this.clearCopyListeners();
            this.renderedHtml.set('');
            return;
        }

        const content = this.content;
        this.isLoading.set(true);
        this.error.set('');

        // parse() es asíncrono: un contenido nuevo cancela el renderizado anterior.
        this.renderSub = from(Promise.resolve(this.markdownService.parse(content))).pipe(
            catchError(() => this.writeupsService.renderMarkdown(content).pipe(
                map(result => result?.html ?? '')
            )),
            catchError(() => {
                this.error.set('Error al renderizar el contenido');
                return of('');
            })
        ).subscribe(html => {
            this.isLoading.set(false);
            if (html) {
                this.setSanitizedHtml(html);
            }
        });
    }

    private cancelPendingRender(): void {
        this.renderSub?.unsubscribe();
        this.renderSub = null;
    }

    /**
     * Sanitize HTML for [innerHTML]. Copy buttons are NOT embedded here —
     * Angular strips <button> from bound HTML; we add them with Renderer2 after paint.
     * Listeners/buttons are cleared only on a full re-render (new sanitized HTML).
     */
    private setSanitizedHtml(rawHtml: string): void {
        const cleaned = this.sanitizer.sanitize(SecurityContext.HTML, rawHtml) || '';
        // Full re-render: drop prior listeners (old DOM nodes are about to be replaced)
        // and cancel any decorate scheduled for a previous render.
        this.cancelPendingDecorate();
        this.clearCopyListeners();
        this.renderedHtml.set(cleaned);
        this.cdr.markForCheck();
        this.scheduleDecorateAfterRender();
    }

    /**
     * Decorate exactly once after [innerHTML] updates.
     * afterNextRender is awkward outside constructor injection context and
     * flaky under TestBed; setTimeout(0) + detectChanges reliably runs after the binding paints.
     */
    private scheduleDecorateAfterRender(): void {
        this.decorateTimer = setTimeout(() => {
            this.decorateTimer = null;
            // Ensure the view has applied the latest sanitized HTML before querying <pre>.
            this.cdr.detectChanges();
            this.decorateCodeBlocksWithCopyButtons();
            this.decorateCallouts();
        }, 0);
    }

    /** Pone el icono de la librería en cada aviso; los SVG son constantes propias, no contenido. */
    private decorateCallouts(): void {
        const root = this.contentArea?.nativeElement;
        root?.querySelectorAll<HTMLElement>('.callout .callout-icon').forEach((slot) => {
            const classes = Array.from(slot.closest('.callout')?.classList ?? []);
            const type = classes.find((c) => c.startsWith('callout-'))?.replace('callout-', '') ?? '';
            this.renderer.setProperty(slot, 'innerHTML', ICONS[CALLOUT_ICONS[type] ?? 'information-circle']);
            this.renderer.setAttribute(slot, 'aria-hidden', 'true');
        });
    }

    private cancelPendingDecorate(): void {
        if (this.decorateTimer != null) {
            clearTimeout(this.decorateTimer);
            this.decorateTimer = null;
        }
    }

    /**
     * After sanitized HTML is in the DOM, wrap each <pre> and attach an accessible Copy button.
     * Called once per full re-render; [innerHTML] already removed prior buttons.
     * Idempotent: never adds a second button to a block that already has one.
     */
    private decorateCodeBlocksWithCopyButtons(): void {
        const root = this.contentArea?.nativeElement;
        if (!root) {
            return;
        }

        const pres = Array.from(root.querySelectorAll('pre')) as HTMLPreElement[];
        for (const pre of pres) {
            let block = pre.closest('.code-block') as HTMLElement | null;
            if (!block) {
                block = this.renderer.createElement('div');
                this.renderer.addClass(block, 'code-block');
                const parent = pre.parentNode;
                if (!parent) {
                    continue;
                }
                this.renderer.insertBefore(parent, block, pre);

                const header = this.renderer.createElement('div');
                this.renderer.addClass(header, 'code-header');

                const lang = this.renderer.createElement('span');
                this.renderer.addClass(lang, 'code-language');
                const codeEl = pre.querySelector('code');
                const langClass = codeEl
                    ? Array.from(codeEl.classList).find((c) => c.startsWith('language-'))
                    : undefined;
                this.renderer.setProperty(
                    lang,
                    'textContent',
                    langClass ? langClass.replace('language-', '') : 'text'
                );
                this.renderer.appendChild(header, lang);
                this.renderer.appendChild(block, header);
                this.renderer.appendChild(block, pre);
            }

            if (!block || block.querySelector('.code-copy-btn')) {
                continue;
            }

            let header = block.querySelector('.code-header') as HTMLElement | null;
            if (!header) {
                header = this.renderer.createElement('div');
                this.renderer.addClass(header, 'code-header');
                this.renderer.insertBefore(block, header, block.firstChild);
            }

            const btn = this.renderer.createElement('button') as HTMLButtonElement;
            this.renderer.setAttribute(btn, 'type', 'button');
            this.renderer.addClass(btn, 'code-copy-btn');
            this.renderer.setAttribute(btn, 'aria-label', 'Copiar');
            this.renderer.setProperty(btn, 'textContent', 'Copiar');
            this.renderer.appendChild(header, btn);

            const unlisten = this.renderer.listen(btn, 'click', (event: Event) => {
                event.preventDefault();
                event.stopPropagation();
                const text = pre.textContent || '';
                void this.copyToClipboard(text, btn);
            });
            this.copyUnlisteners.push(unlisten);
        }
    }

    private clearCopyListeners(): void {
        for (const un of this.copyUnlisteners) {
            try {
                un();
            } catch {
                // ignore
            }
        }
        this.copyUnlisteners = [];
    }

    handleContentClick(event: MouseEvent): void {
        const target = event.target as HTMLElement | null;
        if (!target) {
            return;
        }
        if (target.tagName === 'IMG' && target.classList.contains('lightbox-trigger')) {
            this.lightboxImage.set((target as HTMLImageElement).src);
        }
    }

    private async copyToClipboard(text: string, btn: HTMLButtonElement): Promise<void> {
        try {
            await navigator.clipboard.writeText(text);
            this.copyStatus.set('Copiado');
            this.renderer.setProperty(btn, 'textContent', 'Copiado');
            this.renderer.setAttribute(btn, 'aria-label', 'Copiado');
            this.cdr.markForCheck();
            if (this.copyResetTimer) {
                clearTimeout(this.copyResetTimer);
            }
            this.copyResetTimer = setTimeout(() => {
                this.renderer.setProperty(btn, 'textContent', 'Copiar');
                this.renderer.setAttribute(btn, 'aria-label', 'Copiar');
                this.copyStatus.set('');
                this.copyResetTimer = null;
                this.cdr.markForCheck();
            }, 2000);
        } catch (err) {
            console.error('Failed to copy:', err);
            this.copyStatus.set('No se pudo copiar');
            this.cdr.markForCheck();
        }
    }

    closeLightbox(): void {
        this.lightboxImage.set('');
    }

    @HostListener('document:keydown.escape')
    onEscapeKey(): void {
        if (this.lightboxImage()) {
            this.closeLightbox();
        }
    }
}
