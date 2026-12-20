# PlaceAI design system

**Purpose:** preserve a recognisable PlaceAI interface while new global-standard learning products are added.

## Verified brand source
The repository uses the product-owner supplied `/static/placeai-logo.png`. The existing palette lock defines the primary identity around:

- Navy 950: `#00112e`
- Navy 900: `#001c49`
- Navy 800: `#002a63`
- Navy 700: `#003d80`
- Blue 700: `#0052b8`
- Blue 600: `#0068e6`
- Blue 500: `#0075fb`
- Blue 400: `#2d8cff`
- Blue 300: `#67adff`
- Blue 200: `#a9ceff`
- Blue 100: `#dfedff`
- Blue 050: `#f6faff`
- Ink: `#0b2340`
- White: `#ffffff`

The authenticated sidebar has an approved softer light-blue gradient treatment and must not be casually returned to a dark or unrelated palette.

## Typography
Current brand system uses:
- Display: Manrope
- Body: DM Sans
- System fallbacks when web fonts are unavailable

Do not introduce random fonts feature by feature.

## Product character
PlaceAI should feel:
- clean,
- calm,
- professional,
- interactive,
- trustworthy,
- student-friendly,
- technically serious.

It should not feel like:
- a generic AI dashboard,
- a neon developer toy,
- a collection of cards,
- a marketing landing page inside the authenticated workspace,
- a chatbot with different labels.

## Layout principles
1. One primary job per screen.
2. Progressive disclosure: beginner first, detail on demand.
3. Meaningful action normally within 2–3 interactions.
4. Keep controls close to the state they affect.
5. Use small contextual dialogs; avoid oversized generic modals.
6. Do not repeat the same explanation in heading, subtitle, card and tooltip.
7. Desktop engineering labs may use multi-panel workspaces; mobile must remain readable and allow planning/review without horizontal overflow.
8. Preserve the approved account drawer/topbar/sidebar behaviour.

## Component rules
### Buttons
- Primary action: PlaceAI blue, high contrast.
- Secondary: white/light-blue, clear border.
- Destructive actions: semantic clarity is more important than forcing every state into blue; however existing brand/security conventions must be preserved.
- Never use colour alone to communicate state.

### Cards/panels
Use a panel only when it groups a real task/state. Avoid "cardification" of every sentence.

### Dialogs
- Small and task-specific.
- Clear close/cancel.
- Keyboard focus management.
- No scroll-heavy modal when a page or drawer is more appropriate.

### Navigation
- Do not duplicate routes in multiple permanent navigation areas.
- Keep learner navigation task-oriented.
- Account contains Profile, Privacy Centre, Help Centre and role-appropriate Profile Approval as previously approved.

### Motion
- Motion communicates state change, execution or causality.
- Respect `prefers-reduced-motion`.
- Decorative motion must never replace educational state.

## Learning interaction contract
Major learning activities should use an appropriate sequence of:
**Observe → Interact → Predict → Experiment → Build → Test → Reflect → Verify → Apply**

Not every lesson needs every stage.

## Coding Lab design contract
The current preview uses:
- learning mission/path strip,
- concept/context panel,
- editor/action workspace,
- execution visualiser,
- variable state,
- call stack,
- output,
- focused editor mode,
- responsive collapse,
- reduced-motion-safe trace feedback.

Future improvements must preserve the core principle that visual state comes from real interpreter/execution state.

### Coding Lab interface priorities
1. Current concept and objective are immediately obvious.
2. Editor is the dominant work surface.
3. Run/check/predict/hint actions have different meanings.
4. Trace panel explains *why* the program behaved as it did.
5. Hints progress from question/nudge to stronger guidance.
6. Independent assessment removes answer assistance.
7. Evidence wording is precise: practice/demonstrated evidence is not "mastery" unless the assessment system proves mastery.

## Builder Lab design contract
Builder Lab should evolve from private projects/tasks into a persistent founder/product workspace. It must not become a giant prompt form.

Every stage should show:
- current decision/evidence,
- next action,
- validation state,
- relevant learning link,
- project impact.

## Virtual Company design direction
When implemented, use a focused professional workspace, not a fake Slack clone. Introduce tools progressively:
- My Tasks
- Project Workspace
- Code
- Tests
- Review
- Architecture
- Team context
- Feedback

The user should understand the current responsibility before seeing every professional tool.

## Accessibility
- Keyboard-operable actions.
- Visible focus.
- Labels for form fields/controls.
- Live regions only for meaningful status.
- No interaction relying exclusively on hover.
- Reduced motion.
- Responsive layouts down to narrow mobile widths for supported tasks.
- Accessible alternatives for drag/drop, voice or video interactions.

## Regression rule
Any design change affecting homepage, auth, sidebar, account drawer, notifications, Study Tracker, opportunities, resume/ATS, mock interviews or certificates must run the corresponding regression checklist before merge.
