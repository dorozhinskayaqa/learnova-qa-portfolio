# Learnova industrial interface

The visual direction draws inspiration from Terminal Industries (https://terminal-industries.com/). Learnova uses its own branding, original local SVG illustrations, synthetic teaching content and professional English copy. No third-party artwork, fonts, slogans or source code are copied.

## Visual rules

Forest green `#082c2a`, warm paper `#f9faf7`, pale surfaces `#eef1ed` and lime `#b9f93b`. Body copy uses a system sans-serif; short metadata uses a system monospace. Grouped cards, generous spacing, rounded panels and a floating navigation bar connect the catalog to enrollment, resources and checkout. No external font or image service is required.

The internal `primary`, `danger`, `info` and `plain` action variants remain stable test contracts; their new colors belong to this theme. Error feedback has its own red treatment. Selected, disabled, busy, success, focus and error states are distinct. Motion is limited to brief control feedback and respects reduced-motion preferences.

## Interaction contracts

- Accessible names, roles, `aria-controls`, `aria-selected`, product IDs, data actions and meaningful test IDs are preserved.
- The mobile pinned bar follows the active action and accounts for the floating header. Desktop enrollment stays in a side rail; mobile enrollment follows the learning content.
- Dialog content has a stable test hook. Focus containment, Escape, focus return and inert background behaviour remain covered.
- Page Objects scroll to the Program heading in document coordinates with measured header clearance, rather than assuming a particular positioned ancestor.
- Responsive regression journeys test actual horizontal overflow and whether the browser hit-tests a focused action as visible, then complete a Plus ticket purchase and submit the app-mode Pass contact form.

Two viewport cases (375px and 1280px) run with Chromium and in the Firefox/WebKit compatibility subset. The full existing UI suite and three independent pinned/resilience repeats remain enabled. These checks protect behaviour; they do not constitute a full accessibility certification or pixel-by-pixel visual coverage.
