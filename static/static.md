# Static Files Reference

This document describes every file under `static/`, what it does, and how the JavaScript modules depend on each other.

---

## CSS (`static/css/`)

All stylesheets are imported through `style.css` in cascade order.

| File | Role |
|---|---|
| **style.css** | Master stylesheet. Only file referenced in HTML. Imports all others in order: variables -> layout -> components -> modals -> responsive. |
| **variables.css** | CSS custom properties: fonts (`--font-heading`, `--font-body`), spacing, z-index layers (1-9999), and shadows. The scheme colors are not here: `color_schemes/palette.py` builds them and every page carries them in `<style id="colorScheme">`, so a color change never waits for a cached file. |
| **layout.css** | Structural skeleton: body defaults, scrollbar styling, `.app-wrapper` max-width (1200px), header, and top app bar layout. |
| **components.css** | Reusable UI elements: `.spinner`, `.word-card` (hover/animation states), buttons, form inputs, sort bar, category pills, vote controls, filter banners, notification alerts, and the contribution form. |
| **modals.css** | All modal/overlay styles: `.modal-backdrop`, `.auth-box`, `.about-box`, profile/edit-profile/my-words modals, and comment detail view (`.full-comment-view`). Scale/fade transitions. |
| **letter.css** | The index card, envelope and wax seal shown while a word is being sent. |
| **admin-color-scheme.css** | Color scheme form in the admin panel: preset gallery and preview windows. Not loaded by the site. |
| **responsive.css** | Media queries for screens <= 900px. Adjusts form layouts, header sizing, modal dimensions, card spacing, and button sizes for mobile. |

**Load order matters** because later files rely on variables defined in `variables.css` and override component styles in `responsive.css`.

---

## JavaScript (`static/js/`)

### Entry Point

| File | Role |
|---|---|
| **adminColorScheme.js** | Color scheme form in the admin panel: selects presets, repaints the previews and opens the calendar on a click anywhere in a day field (`preventDefault` stops Firefox from closing it again). Not loaded by the site. |
| **app.js** | Single entry point loaded by `index.html` as `<script type="module">`. Imports every module, runs `DOMContentLoaded` initialization, and wires all event listeners to DOM elements. Contains no business logic itself. |

### Modules (`static/js/modules/`)

| File | Role |
|---|---|
| **state.js** | Shared application state. Exports constants (`THEME_KEY`, `ITEMS_PER_PAGE`, `COMMENTS_PER_PAGE`), a mutable `state` object holding all page-level variables (current page, sort, filters, active modals, auth mode, etc.), `isUserLoggedIn` (read from DOM), and a shared `pendingVotes` map for vote debouncing. |
| **utils.js** | Pure utility functions with no dependencies: `escapeHTML` (XSS prevention), `getCSRFToken` (reads cookie), `showCustomAlert` (toast notifications), `apiRequest` (fetch wrapper with CSRF, JSON parsing, error handling), `updateCount` (character counter for textarea). |
| **theme.js** | Reads saved theme from `localStorage`, applies dark/light mode to `<body>`, and binds the toggle button. |
| **sort.js** | Sets up sort bar click handlers, tracks active sort in `state.currentSort`, and triggers a feed refetch on change. |
| **modal.js** | Generic `openModal(id)` / `closeModal(id)` that add/remove `.show` class. Also exports shorthand close helpers for each specific modal (auth, about, profile, edit-profile, my-words). |
| **auth.js** | Login/register/logout flow: form validation, Turnstile CAPTCHA check, API calls to `/api/login`, `/api/register`, `/api/logout`. Also sets up the author trigger (click username -> open profile or auth modal). |
| **turnstile.js** | Early Turnstile check shared by the login and contribution forms: sends the token to `/api/turnstile-check` when a form opens. |
| **categories.js** | Fetches categories from `/api/categories`, renders selectable pills in the contribution form, and manages the `selectedFormCategories` set in state. |
| **voting.js** | Creates vote button UI (thumbs up/down + score) for word and comment cards. Implements optimistic UI updates with 500ms debounce before sending the actual API request. Rolls back on failure. |
| **cards.js** | Builds a complete word card DOM element: title, etymology, definition, example, category tags, author badge, comment count hint, and floating vote controls. Binds click handlers that open comment view, profile, or tag filter. |
| **feed.js** | Fetches paginated word list from `/api/words` with sort/filter/search params. Manages the "Load More" button, search input debounce, category filter banner, and the contribution form focus shortcut. Uses `cards.js` to render each word. |
| **form.js** | Contribution form expand/collapse toggle, and word submission to `/api/word` (with validation). |
| **letter.js** | Animation played after a successful submit: the field texts land on a card, the card goes into an envelope, and the sealed envelope flies to the site title. Skipped when the visitor prefers reduced motion. |
| **comments.js** | Opens the full-screen comment detail view for a word. Loads paginated comments from `/api/comments/{id}`, renders each with author badge and vote controls, and handles new comment submission. |
| **profile.js** | Profile modal (stats: word count, comment count, total score), "My Words" modal (fetches user's words and renders them as cards), edit profile modal (username change via `/api/username`, password change via `/api/password`). |

---

## JS Dependency Graph

Arrows read as "imports from". Every module is ultimately imported by `app.js`.

```
app.js
 ├── state
 ├── utils
 ├── theme ──────────> state
 ├── sort ───────────> state, feed
 ├── modal ──────────> state
 ├── auth ───────────> state, utils, modal, profile, form, turnstile
 ├── categories ─────> state, utils
 ├── voting ─────────> state, utils, auth
 ├── cards ──────────> utils, voting, comments, profile, router
 ├── feed ───────────> state, utils, cards, form
 ├── form ───────────> state, utils, turnstile, letter
 ├── turnstile ──────> state, utils
 ├── example ────────> state, utils, modal
 ├── comments ───────> state, utils, voting, auth, profile
 └── profile ────────> state, utils, modal, feed
```

### Circular Dependencies

These cycles exist but are safe because all cross-references are accessed only inside functions at runtime (never during module evaluation), and ES module imports are live bindings:

- **feed <-> cards -> profile -> feed**: profile imports `appendCards` from feed
- **feed <-> cards -> comments -> profile -> feed**: comments imports `openProfileModal`

### Shared State Flow

```
state.js (single source of truth)
   │
   ├── Read by: every module
   ├── Written by: sort, auth, feed, form, categories, comments, profile, modal, example
   │
   └── state object properties:
         currentPage, currentSort, currentSearchQuery     ← feed/sort control
         activeCategorySlug, allCategories                 ← category filtering
         selectedFormCategories                             ← contribution form
         currentAuthMode                                   ← auth modal
         currentWordId, activeCardClone, currentCommentPage ← comment detail view
         currentProfileUser, currentUserUsername            ← profile modals
```

---

## Other Static Files

| File | Role |
|---|---|
| **favicon.ico** | Site favicon served at `/static/favicon.ico`. |
