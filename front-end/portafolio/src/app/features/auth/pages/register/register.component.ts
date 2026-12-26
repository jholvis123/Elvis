import { Component, OnInit, inject, ChangeDetectionStrategy } from '@angular/core';

import { Router, RouterLink } from '@angular/router';
import { AuthService } from '@core/services/auth.service';

/**
 * Public register is disabled (backend #42 / CICLO A Pages honest).
 * Route kept so deep links do not 404; UI explains and points to login.
 */
@Component({
    selector: 'app-register',
    imports: [RouterLink],
    templateUrl: './register.component.html',
    changeDetection: ChangeDetectionStrategy.Eager,
    styleUrls: ['./register.component.scss']
})
export class RegisterComponent implements OnInit {
    private readonly authService = inject(AuthService);
    private readonly router = inject(Router);

    /** Always false — public register off. */
    readonly registrationEnabled = false;

    ngOnInit(): void {
        if (this.authService.isAuthenticated) {
            this.router.navigate(['/']);
        }
    }
}
