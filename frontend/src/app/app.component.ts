import { Component } from '@angular/core';
import { NavigationEnd, Router, RouterOutlet } from '@angular/router';
import { filter } from 'rxjs';

declare const lucide: { createIcons: () => void } | undefined;

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent {
  constructor(router: Router) {
    router.events.pipe(filter((e) => e instanceof NavigationEnd)).subscribe(() => {
      // lucide icons are declarative <i data-lucide="..."> markers that need
      // this call after each render to become inline SVGs -- same convention
      // the static HTML prototype uses (see any page's trailing <script> block).
      setTimeout(() => (typeof lucide !== 'undefined' ? lucide.createIcons() : undefined), 0);
    });
  }
}
