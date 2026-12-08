# Frontend Implementation

## Stack

Angular 18 (standalone components, no NgModules), scaffolded fresh into
`frontend/` (none existed before — confirmed in `docs/platform-audit/`).
Signals for local component state (`signal()`/`computed()`), native
`HttpClient` + a functional interceptor (no NgRx or other state library —
not justified yet at this scope, per "do not introduce unnecessary
dependencies").

## Visual identity: ported, not redesigned

`design-system.css`, `components.css`, `layouts.css` are copied verbatim
from `UI design/quantum-supply-prototype/assets/css/` into
`frontend/src/assets/css/` and wired into `angular.json`'s global
`styles` array. The same Google Fonts (Inter, IBM Plex Mono) and
lucide-icons CDN script the prototype already uses are included in
`index.html`. Lucide icons need `lucide.createIcons()` called after each
render (the prototype's own convention, done per-page via a trailing
`<script>` tag there) — ported to Angular as a `Router.events` subscriber
in `app.component.ts` that calls it after every `NavigationEnd`.

**Result, verified by screenshot**: the real login page and the real
Data Engineer dashboard render with the exact same typography, spacing,
card/table/badge styling, and icon set as the static prototype — not a
redesign, not a generic dashboard template.

## One deliberate, documented deviation from the prototype: login

The prototype's `login.html` has no real form — four buttons, one per
persona, each just a `window.location.href` redirect (confirmed by
reading its source in the platform audit). The task's own rule 10
("Real Data Requirement") explicitly forbids exactly this pattern: "no
operational page silently relies on mock data" and "never silently fall
back to mock data when an API fails." A fake per-persona login button
cannot be made to satisfy that rule while still being what it visually
is — so it was replaced with a real email/password form against the
real, already-existing `POST /api/v1/auth/login`, redirecting by the
user's *actual* role returned from that call (not a hardcoded button
destination). This is the only prototype page intentionally not mapped
1:1 to its mock behavior, and the reason is the task's own explicit
real-data requirement, not a design preference.

## Pages mapped so far

| Prototype page | Angular route | Status |
|---|---|---|
| `login.html` | `/login` | Real (see above) |
| `data-engineer/synthetic-generator.html` | `/data-engineer` | Real — see `FEATURE_COMPLETION_MATRIX.md` |
| All other 42 prototype pages | — | Not yet mapped; **not silently dropped** — listed explicitly in `FEATURE_COMPLETION_MATRIX.md` as `NOT_STARTED`, per the task's "map every page or explicitly document it as excluded" instruction |

## Loading / empty / error states (Data Engineer page, the one real page so far)

- Loading: "Loading projects…" / "Loading datasets…" text states while
  the initial `GET` requests are in flight.
- Empty: "No projects yet — create one above." / "No datasets generated
  yet for this project." when the real API returns an empty list.
- Error: a visible callout showing the real HTTP error message when any
  API call fails — never a silent fallback to mock data, never a fake
  success message.
- Async status: the newly-submitted dataset row appears immediately with
  its real `generating` status, then polls (every 1.5s, up to 10 times)
  and updates in place when the backend reports `ready`/`failed` — proven
  live in the browser, not assumed from the code.

## Known gaps in this slice

- No component/service unit tests written yet for the new auth
  service/interceptor/guard/dataset-generator component (only the
  pre-existing `AppComponent` spec was fixed to compile).
- `ng build --configuration production` not run (only `development`).
- The auth guard's redirect-on-unauthenticated-access was not clicked
  through manually, only read.
