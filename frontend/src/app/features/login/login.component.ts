import { CommonModule } from '@angular/common';
import { Component, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../core/auth/auth.service';

const ROLE_HOME: Record<string, string> = {
  DATA_ENGINEER: '/data-engineer',
  DATA_SCIENTIST: '/data-scientist',
  QUANTUM_ENGINEER: '/quantum-engineer',
  SUPPLY_CHAIN_SME: '/supply-chain-sme',
};

interface QuickLoginPersona {
  label: string;
  icon: string;
  email: string;
}

const QUICK_LOGIN_PERSONAS: QuickLoginPersona[] = [
  { label: 'Data Engineer', icon: 'database', email: 'data.engineer@dev.local' },
  { label: 'Data Scientist', icon: 'flask-conical', email: 'data.scientist@dev.local' },
  { label: 'Quantum Engineer', icon: 'atom', email: 'quantum.engineer@dev.local' },
  { label: 'Supply Chain SME', icon: 'truck', email: 'sme@dev.local' },
];

const QUICK_LOGIN_PASSWORD = 'devpassword123';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './login.component.html',
})
export class LoginComponent {
  email = '';
  password = '';
  readonly submitting = signal(false);
  readonly errorMessage = signal<string | null>(null);
  readonly quickLoginPersonas = QUICK_LOGIN_PERSONAS;

  constructor(private auth: AuthService, private router: Router) {}

  submit(): void {
    this.login(this.email, this.password);
  }

  /**
   * Still a real login against the real backend (same AuthService.login()
   * call, same JWT issued) -- just pre-fills a seeded dev account's
   * credentials instead of making the user type them, so testers can
   * reach any persona in one click. Not a fake per-persona redirect like
   * the original static prototype's login buttons.
   */
  quickLogin(persona: QuickLoginPersona): void {
    this.email = persona.email;
    this.password = QUICK_LOGIN_PASSWORD;
    this.login(persona.email, QUICK_LOGIN_PASSWORD);
  }

  private login(email: string, password: string): void {
    this.errorMessage.set(null);
    this.submitting.set(true);
    this.auth.login(email, password).subscribe({
      next: (res) => {
        this.submitting.set(false);
        const home = ROLE_HOME[res.user.role] ?? '/';
        this.router.navigateByUrl(home);
      },
      error: (err) => {
        this.submitting.set(false);
        this.errorMessage.set(
          err.status === 401 ? 'Incorrect email or password.' : 'Could not reach the server. Is the backend running?',
        );
      },
    });
  }
}
