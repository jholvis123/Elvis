import { ApplicationConfig, provideZoneChangeDetection } from '@angular/core';
import { provideRouter, withInMemoryScrolling } from '@angular/router';
import { provideHttpClient, withInterceptors, withXhr } from '@angular/common/http';
import { provideMarkdown } from 'ngx-markdown';

import { routes } from './app.routes';
import { authInterceptor } from './core/interceptors/auth.interceptor';
import { errorInterceptor } from './core/interceptors/error.interceptor';

export const appConfig: ApplicationConfig = {
  providers: [
    provideZoneChangeDetection(),
    provideRouter(routes, withInMemoryScrolling({
      // Fragment alignment is in AppComponent (live navbar + ResizeObserver).
      // Angular's scroller ignores scroll-margin and, on popstate, restores a
      // stored Y that ignores the fragment.
      anchorScrolling: 'disabled',
      scrollPositionRestoration: 'enabled'
    })),
    provideHttpClient(withXhr(), withInterceptors([authInterceptor, errorInterceptor])),
    provideMarkdown()
  ]
};
