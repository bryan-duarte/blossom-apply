# Blossom — Style Reference
> Banker's ledger meets indie magazine — warm clay paper, navy ink, one terracotta flourish that marks what matters.

**Theme:** light

Source measurements are normalized; roles and recommendations are interpreted. Font summary lists are independent, not paired by position. HTML examples are reconstructions, not source components.

Blossom operates as a calm, confident back-office: a warm Clay canvas, white cards, Navy ink for text and primary actions, and a single Terracotta accent. The brand palette comes from the Blossom brief and is required: Navy `#001D3D`, Clay `#EFEEED`, Terracotta `#DC634B` and White `#FFFFFF`, plus neutral greys and status colors (success, error) as needed. The dual-typeface system — Inter for everything functional, Gambetta italic for a single word of emphasis — is the signature: a sans headline reads as utility, one italic serif word turns it into editorial copy. Components are generously rounded (24px cards, 9999px pills) giving dense financial UI a soft, approachable feel. Color is used sparingly and functionally: Navy for text, action and brand surfaces, Terracotta for one conversion-critical action, Clay and Sand for soft surfaces that keep the page from feeling sterile.

## Platform Guidelines (from the Blossom brief)

These rules come from the Blossom technical brief and take priority over anything else in this file.

- **One page, built for the reviewer.** Whatever the agent automates, the staff member (Luis) makes the final call in seconds. Show what he needs to trust the result, let him drill into the evidence, and make it obvious what he has to approve.
- **The best design is the least design.** Nothing that does not earn its place, subtle motion, elegant and professional. No AI slop.
- **Show state.** The agent's state is always visible, and the next step is always visible.
- **Plain language.** Friendly, plain, direct and explicit copy. No technical jargon, no internal terms, no IDs, no filler. Talk like the person who uses the screen.
- **Fail gracefully.** When the agent cannot decide (LLM down, timeout, unsure), the case goes to manual review and the UI shows the reason in plain words. Never show a stack trace.
- **Blossom colors are required.** Navy, Clay, Terracotta and White, plus neutral greys and status colors (success, error) only as needed.

## Tokens — Colors

| Name | Value | Token | Role |
|------|-------|-------|------|
| Navy | `#001d3d` | `--color-navy` | Blossom brand color. Primary text, headings, filled primary buttons, dark surfaces, focus rings, icon accents. Carries most of the brand recognition |
| Terracotta | `#dc634b` | `--color-terracotta` | Blossom accent. Small labels and section numbers, the single highest-stakes action on a page, selected states. Use sparingly |
| Terracotta Deep | `#a8432f` | `--color-terracotta-deep` | Terracotta for small text on a 10% Terracotta tint, such as the Fee label. The base shade is too light to read at 13px |
| Clay | `#efeeed` | `--color-clay` | Blossom canvas. Page background and soft surface for panels that need warmth |
| White | `#ffffff` | `--color-white` | Card surfaces, input fills, text on Navy and Terracotta |
| Sand | `#e1dfd8` | `--color-sand` | Neutral grey. Warm hairline borders, dividers between table rows and card sections |
| Graphite | `#27272a` | `--color-graphite` | Neutral grey. Borders and dividers on Navy surfaces |
| Steel | `#6e6e6e` | `--color-steel` | Neutral grey. Muted helper text, quiet icon strokes |
| Ash | `#797876` | `--color-ash` | Neutral grey. Secondary text on Clay surfaces, slightly lighter than Steel |
| Fog | `#a3a3a3` | `--color-fog` | Neutral grey. Input default border before focus moves it to Navy |
| Success | `#2e7d4f` | `--color-success` | Status only. Approved, refunded, done |
| Error | `#b3261e` | `--color-error` | Status only. Rejected, failed, blocked. Keep it distinct from Terracotta: Terracotta is an accent, never an error |

**Contrast notes**

- Navy on White and Navy on Clay pass WCAG AA for all text sizes.
- White on Navy passes WCAG AA for all text sizes.
- White on Terracotta is about 3.6:1. Use it only for bold text of 16px and up (buttons), never for small body text.
- Terracotta as text on White or Clay is for bold labels only, not for paragraphs.

## Tokens — Typography

### Inter — Primary typeface for all functional UI: body, nav, buttons, labels, stats, card titles. Weight 600 for headings, 500 for sub-labels, 400 for body, 700 for stat numbers. The workhorse that does 95% of the work. · `--font-inter`
- **Substitute:** DM Sans, IBM Plex Sans
- **Weights:** 400, 500, 600, 700
- **Sizes:** 14, 16, 18, 19, 20, 32, 48, 64
- **Line height:** 1.05–1.55
- **Letter spacing:** -0.1000em, -0.0600em, -0.0300em, -0.0230em, -0.0200em, 0.0080em
- **Role:** Primary typeface for all functional UI: body, nav, buttons, labels, stats, card titles. Weight 600 for headings, 500 for sub-labels, 400 for body, 700 for stat numbers. The workhorse that does 95% of the work.

### Gambetta — Italic display serif reserved for the single most important word in the page headline — a deliberate voice break that turns a product descriptor into editorial copy. Used at most once per page. · `--font-gambetta`
- **Substitute:** Source Serif 4 Italic, Newsreader Italic
- **Weights:** 500
- **Sizes:** 51, 64
- **Line height:** 1.05, 1.16
- **Letter spacing:** -0.04em at 51px, -0.08em at 64px
- **Role:** Italic display serif reserved for the single most important word in the page headline — a deliberate voice break that turns a product descriptor into editorial copy. Used at most once per page.

### system-ui — system-ui — detected in extracted data but not described by AI · `--font-system-ui`
- **Weights:** 400, 500, 600
- **Sizes:** 14px, 16px
- **Line height:** 1.42, 1.5
- **Role:** system-ui — detected in extracted data but not described by AI

### Type Scale

| Role | Family | Weight | Size | Line Height | Letter Spacing | Token |
|------|--------|--------|------|-------------|----------------|-------|
| caption | — | — | 14px | 1.5 | -0.14px | `--text-caption` |
| body-sm | — | — | 16px | 1.5 | -0.32px | `--text-body-sm` |
| body | — | — | 18px | 1.43 | -0.36px | `--text-body` |
| subheading | — | — | 20px | 1.42 | -0.46px | `--text-subheading` |
| heading-sm | — | — | 32px | 1.16 | -0.96px | `--text-heading-sm` |
| heading | — | — | 48px | 1.13 | -2.88px | `--text-heading` |
| display | — | — | 64px | 1.05 | -6.4px | `--text-display` |

## Tokens — Spacing & Shapes

**Base unit:** 4px

**Density:** comfortable

### Spacing Scale

| Name | Value | Token |
|------|-------|-------|
| 4 | 4px | `--spacing-4` |
| 8 | 8px | `--spacing-8` |
| 12 | 12px | `--spacing-12` |
| 16 | 16px | `--spacing-16` |
| 20 | 20px | `--spacing-20` |
| 24 | 24px | `--spacing-24` |
| 28 | 28px | `--spacing-28` |
| 32 | 32px | `--spacing-32` |
| 40 | 40px | `--spacing-40` |
| 48 | 48px | `--spacing-48` |
| 64 | 64px | `--spacing-64` |
| 80 | 80px | `--spacing-80` |

### Border Radius

| Element | Value |
|---------|-------|
| cards | 24px |
| badges | 12.8px |
| inputs | 12.8px |
| buttons | 9999px |

### Shadows

| Name | Value | Token |
|------|-------|-------|
| md | `rgba(0, 29, 61, 0.1) 0px 2px 10px 0px` | `--shadow-md` |

### Layout

- **Page max-width:** 1200px
- **Section gap:** 64-80px
- **Card padding:** 24px
- **Element gap:** 8-16px

## Components

### Primary Pill Button
**Role:** Main action

Navy (#001d3d) fill, White text, 9999px border-radius, 16px 24px padding, Inter 500 at 16px. Used for the dominant action on a page — 'Approve refund', 'Send reply'. The pill shape is the most repeated shape in the product.

### Terracotta Action Button
**Role:** High-stakes action accent

Terracotta (#dc634b) fill, White text (bold, 16px minimum), 9999px border-radius, 16px 24px padding. Used sparingly — at most once per page — for the single decision the reviewer must make. Never use it for destructive or error actions; those use Error.

### Ghost Pill Button
**Role:** Secondary action

Transparent fill, Navy (#001d3d) 1px border, Navy text, 9999px border-radius, 16px 24px padding. Used for 'Edit', 'Reject', 'Sign In' and other non-primary actions.

### Text Input
**Role:** Form fields and reply editing

White fill, Fog (#a3a3a3) 1px border, 12.8px border-radius, 16px vertical padding, Inter 400 at 16px, Navy text. Focus state moves to a Navy border.

### Feature Card
**Role:** Evidence, policy and summary blocks

White fill, 24px border-radius, 24px padding, optional Sand (#e1dfd8) 1px border. Contains an optional icon tile at top-left, bold subheading (Inter 600, 18-20px, Navy), supporting body text (Inter 400, 16px, Steel). Lifts off the Clay canvas by color contrast — no shadow.

### Stat Block
**Role:** Quantitative proof points

Large stat number in Inter 700 at 48-64px, Navy, with tight -0.06em tracking. Caption below in Inter 400 at 14px, Steel. Arranged in a row, separated by thin Sand vertical dividers.

### Section Label
**Role:** Small labels inside content: row keys, the "Fee" mark on a transaction

Inter 600 at 13-14px. On a 10% Terracotta tint use Terracotta Deep (`--color-terracotta-deep`) for the text; plain Terracotta is too light at this size. Never put a label above a page or card heading (an "eyebrow"): the heading carries its own weight, and context goes in an icon tile or a one-line description under the heading. No section numbers ('01', '02') unless the order itself is information.

### Status Badge
**Role:** Case and step state

12.8px border-radius, 4px 12px padding, Inter 500 at 14px. Success and Error use the status color as text on a 10% tint of the same color. Neutral states (waiting, in review) use Navy text on Clay. Always pair color with a plain word ('Refunded', 'Needs review') — never color alone.

### Dark Section Panel
**Role:** Contrast block

Navy (#001d3d) background, White text, 24px inner radius on contained content blocks. Use for at most one emphasis block per page.

### Feature Icon Tile
**Role:** Icon-first markers in cards

Rounded square, Navy stroked icon. Code: `IconTile` in `shared/ui/Card.tsx`.
- `sm` (32px, 12.8px radius, Clay fill): left of every card title, set by `Card`'s `icon` prop.
- `lg` with `tone="navy"` (44px, 16px radius, Navy fill, White icon): left of the page title in `PageHeader`.
- A tile on an error or status card uses the status color at 10% with the status color icon (for example the "Why a person must look" panel).

### Navigation Header
**Role:** Top navigation

White or Clay background, Navy wordmark 'Blossom' at 500 weight 20px, horizontal nav links in Inter 500 16px Steel. Ghost pill button anchored right.

### Tagline Badge
**Role:** Pre-headline context pill

Navy (#001d3d) fill, White text, 12.8px border-radius, 8px 12px padding, Inter 500 at 14px. Optional small icon before the text. Use it next to or under a heading, never as an eyebrow above it.

## Do's and Don'ts

### Do
- Use the four Blossom colors (Navy, Clay, Terracotta, White) as the base of every screen. Add neutral greys and status colors only where they are needed.
- Use Inter for all functional text. Reserve Gambetta italic for at most one word per headline, always in the most semantically loaded position.
- Use 9999px border-radius for all buttons, tags, and pill-shaped controls.
- Use 24px border-radius for all card surfaces.
- Let Navy own the brand expression: text, filled actions, focus, icons.
- Use Terracotta at most once per page for a single high-stakes action, plus small labels. The scarcity is what makes it work.
- Use Clay as the page canvas and White for cards. Warm tones prevent sterility.
- Keep the next step and the agent's state visible on screen at all times.
- Write copy that is friendly, plain, direct and explicit.
- Track headlines tight: -0.06em at 48px, -0.10em at 64px, -0.03em at 32px.

### Don't
- Don't add a second italic serif word or use Gambetta more than once per page.
- Don't use square or 4-8px border-radius on primary surfaces. The 24px card and 9999px pill are identity markers.
- Don't apply drop shadows to cards by default. They lift by color contrast.
- Don't use pure black (#000000) for text. Use Navy.
- Don't introduce accent hues beyond the Blossom palette. Status colors (Success, Error) are for status only, never decoration.
- Don't use Terracotta to mean "error". Error has its own color.
- Don't use gradient backgrounds on sections.
- Don't show internal terms, IDs, raw enum values or stack traces to the user.
- Don't add motion that does not explain a change of state. Motion is subtle and short.
- Don't center-align body paragraphs longer than two lines.

## Surfaces

| Level | Name | Value | Purpose |
|-------|------|-------|---------|
| 1 | Page Canvas | `#efeeed` | Default page background — the Clay paper on which all other surfaces sit. |
| 2 | Card | `#ffffff` | Cards, panels and content containers with 24px radius — sit on Clay. |
| 3 | Brand Surface | `#001d3d` | Navy block that reverses the page — at most one per page. |

## Elevation

Blossom avoids drop shadows as a default. Elevation is communicated through color contrast — White cards on Clay, Navy blocks on Clay. The single shadow token (rgba(0, 29, 61, 0.1) 0px 2px 10px 0px) is reserved for floating elements such as menus and popovers. The philosophy: this is a financial tool, not a physical object — shadows imply weight, and weight implies friction.

## Imagery

No photography, no lifestyle imagery, no human faces. Icon style is simple stroked geometric marks in Navy on White or Clay tiles (12-16px radius). The visual language is data-first: the evidence, the numbers and the decision are the hero.

Next to the icons, Blossom has one set of 3D illustrations: art-directed studio objects in matte Navy ceramic and metal, frosted glass, white paper and one glossy Terracotta accent, lit from the upper left. They have a transparent background, so they sit on Clay, White and Navy. They support a state or a section; they never carry information. Rule 13 below says how to use them.

## Layout

Layout is max-width 1200px centered with generous outer padding. The reviewer screen is one page: the case queue, the case with its evidence, and the decision. Cards are always 24px radius, buttons always pill-shaped. The grid is 12-column with 24px gutters. Navigation is minimal top-bar only — no mega-menu. Density is comfortable: 24px card padding, 8-16px element gaps.

## UI Rules (from the polish pass, December 2026)

These rules come from a full visual review of the three views: Member (Ana), Review console (Luis, Marta) and Admin (Marta). Follow them for every new screen. When you break one, write the reason in the pull request.

### 1. Shared building blocks

Use the shared parts before you write new markup. If a part is missing, add it to `apps/web/src/shared/ui/`, not to a feature folder.

| Part | File | Use it for |
|------|------|------------|
| `Icon` | `shared/ui/Icon.tsx` | Every icon. One stroked family on a 24px grid, stroke 1.8 (2.2-3 inside small filled circles). |
| `IconTile` | `shared/ui/Card.tsx` | Icon markers in card and page headers. |
| `Card` | `shared/ui/Card.tsx` | Every content section: `title`, optional `icon`, `description` (one line on what the section shows) and `aside` (a badge or one action, always on the right). |
| `PageHeader` | `shared/ui/PageHeader.tsx` | The top of every console page: Navy icon tile, title, lead. |
| `Badge` | `shared/ui/Badge.tsx` | Every status. Tones: neutral, success, error, working, outline, accent. Add `icon` when the state has a natural mark (check, clock, alert). |
| `Avatar` | `shared/ui/Avatar.tsx` | Every person: initials on Navy. |
| `Button` | `shared/ui/Button.tsx` | Every action. |

### 2. Icons

- **One family only.** Draw a new icon as a path in `Icon.tsx` before you use it. No emoji, no Unicode marks, no icon library mixed in.
- **Remove icons that no screen uses.** The icon list is a vocabulary, not a store.
- **Sizes:** 13-14px in badges and meta lines, 15-17px in buttons and rows, 18px in navigation, 21-24px in empty states and large tiles.
- **One meaning per icon:**

| Icon | Meaning |
|------|---------|
| `sparkles` | The assistant: its recommendation, its steps, its draft |
| `message` | A conversation with the member, or the chat with the assistant |
| `card` | A member account (`Account ••4360`) |
| `clock` | Waiting time, or "In review" |
| `receipt` | A fee |
| `arrowIn` / `arrowOut` | Money in / money out |
| `undo` | A refund, or "go back to the draft" |
| `ledger` | A list of transactions |
| `book` / `file` | Policy documents |
| `list` | Rules |
| `shieldCheck` / `userCheck` / `lock` | Admin / Reviewer / No access |
| `alert` | High risk, a failure, a reason a person must look |
| `info` | A neutral note that explains a consequence |
| `signOut` | End the demo session and go back to the sign-in page |

- Put an icon on every primary and secondary action that changes state: `check` for approve, `x` for reject, `up` for send to an admin, `send` for send a reply, `refresh` for run the assistant again, `upload` for add a document.

### 3. Hierarchy of a decision screen

- **Decision first.** The recommendation and its actions are the first thing after the case header.
- **Facts before prose.** Show the short facts (rules passed, past refunds, who approves) in a row before a long summary. A reader must get the answer from the facts row alone.
- **The consequence is next to the action.** One `info` line above the buttons says what happens on approve. The text must match what the backend does: check the service code before you write a sentence that says what a decision does.
- **One filled action per area.** Terracotta for the one high-stakes action, a ghost button with `x` for reject. Do not add a third button to the decision area.
- **A disabled action says why.** When a button is off, show a short line next to it ("Write a reply to the member first.").

### 4. Lists, numbers and dates

- **Numbers** use `tabular-nums` everywhere: amounts, balances, counts, times.
- **Amounts:** hide an amount of zero in a list row: it is noise, not data. Money in is Success with a `+`; money out is Navy. A negative balance is Error.
- **Dates:** format with `Intl.DateTimeFormat` (`Dec 18`, `Dec 18, 2:41 PM`). Never show a raw ISO date or an internal reference. Show the posting order as a small number (1, 2, 3), not as the last digits of a posting reference.
- **Counts** are pills. Neutral counts are Steel on Clay. The one count that asks for action ("Ready for you") is White on Navy.
- **Repeats collapse.** Show the same step one time with a count ("Searched the policy documents · 4 times").
- **Long lists show the first items.** Show the first four request cards and a "Show all {count}" control.
- **Repeated status in a filtered view is noise.** When every row in a view has the same status, the status badge adds nothing (see the backlog).

### 5. Sections and surfaces

- **No bar down one side of a rounded box.** For a quote or a highlighted row use a full border, a tint (`bg-clay/70`, `bg-terracotta/[0.06]`) or a label.
- **No nested cards.** Inside a card use tints, dividers (`divide-sand`) and rounded inner blocks, not a second bordered card.
- **One Navy panel per page:** the recommendation in the console, the account panel for the member. Chat bubbles from the user may also use Navy, because they are small.
- **Card headers** keep the `aside` on the right at every width. Do not let an action wrap under the title.

### 6. Conversations

- The current user's messages are on the right in Navy with a sharp top-right corner. The other side is on the left in Clay, with an icon (`bank` for the credit union, `sparkles` for the assistant).
- Every message shows its author and time.
- The chat input is a pill with a round send button inside it on the right.

### 7. Forms and dialogs

- **Every field has a label and a one-line hint** under the label that says what the value controls.
- **Units are visible:** a `$` prefix inside money fields.
- **A save button explains its effect** in a short line next to it ("Saving makes version 2. ...").
- **Success messages** are a Success tint with a `check` icon. They say what changed.
- **Choice lists in dialogs** are full-width selectable rows (44px high, Sand border, Navy border when selected), not bare radio buttons.
- **Dialog header:** an icon tile in the action's color, a title, and one line on the consequence. The footer has a Sand divider and the actions on the right.
- **A form that the user cannot change** shows why, with a `lock` icon.

### 8. Empty, loading and error states

- **Empty:** an icon (21-24px, Steel) and one sentence that teaches the next step. Use a dashed Fog border on Clay.
- **Loading:** skeleton blocks in the shape of the real content (`animate-pulse`, Clay on White, White/70 on Clay). No spinners in content.
- **Errors:** `ErrorNotice`. Plain words, never a code.

### 9. Layout and responsive

- **Grid items must be able to shrink.** Put `min-w-0` on grid and flex children that hold tables or long text (`*:min-w-0` on the grid). Without it, one wide table makes the whole page wider than a phone.
- **Rows of facts stack on mobile:** label left and value right in one line under 640px, columns from 640px up.
- **The console sidebar is 272px.** The active item is bold, so measure the longest label in bold.
- **Wide screens (1360px and up)** put the support panels of a case (assistant steps, chat, history) in a second column, 400px wide, and 440px from 1760px. Below 1360px, one column.
- **Check every change at 375px, 1440px and 1920px.** Look for horizontal scroll with `scrollWidth > clientWidth`.

### 10. Browser surfaces

- Focus rings, text selection and scrollbars use the Navy palette (see `index.css`).
- Global element rules go in `@layer base`. Unlayered CSS beats every Tailwind utility, so an unlayered `:focus-visible` rule breaks `focus-visible:outline-white` on the test ribbon.
- Placeholders use Ash. Inputs get a Steel border on hover and a Navy border on focus.

### 11. Copy

- Every sentence that states a consequence ("No money moves", "The member gets the reply") must be true in the backend. Read the service before you write it.
- Write each label and hint in `shared/i18n/en.ts`. Do not put words in components.
- Use the product's names for roles: Reviewer, Admin, Assistant, Member. Never `luis`, `supervisor` or a staff ID on screen.

### 12. How to verify a UI change

1. Run the app with real seed data, not an empty database: the agent must have produced at least one recommendation.
2. Look at each changed screen at 375px, 1440px and 1920px.
3. Before a screenshot, finish the entry animations (`document.getAnimations().forEach(a => a.finish())`). A mid-fade capture looks like a defect.
4. Open every dialog and disclosure you touched. Do not submit decisions on data that is not yours.
5. Run `tsc -b`, ESLint, Prettier and `vite build`.

### 13. Illustrations

The 3D set lives in two places:

| Folder | What | Shipped |
|--------|------|---------|
| `apps/web/design/illustrations/` | The originals: full size, lossless WebP. Keep them. Edit or replace only from here. | No |
| `apps/web/public/illustrations/` | `<name>-<width>.webp` in widths 160, 320, 640 and 1200, made by `apps/web/scripts/illustrations.sh`. Do not edit by hand. | Yes |

| Name | Use it for |
|------|------------|
| `dispute-still-life` | The member dispute story: hero or onboarding |
| `fee-receipt` | A fee the member can dispute; the empty transaction detail |
| `pipeline-gates` | The assistant pipeline and its checks |
| `second-approval` | The admin final approval over the reviewer limit |
| `empty-tray` | An empty list (no requests, no cases) |
| `refund-sent` | Success: a refund is sent, nothing left to dispute |
| `guardrail-shield` | A guardrail stopped a message |
| `assistant-orb` | The assistant is working |
| `policy-search` | Policy documents and the knowledge base |
| `rules-balance` | Refund rules and the reviewer limit |
| `access-lock` | Roles and access |
| `audit-trail` | History and audit |

- **Always use `Illustration`** (`shared/ui/Illustration.tsx`). Never write an `<img>` to these files. The component sets `srcset`, `sizes`, `width` and `height`, so the browser loads only the file that is sharp at the display size and the layout does not move while it loads.
- **Pick the size by the place, not by taste:**

| `size` | CSS width | Use |
|--------|-----------|-----|
| `xs` | 56px | Inside a status row or a page header, next to text |
| `sm` | 96px | Inside a card: a success line, a small empty state |
| `md` | 160px | An empty state or an empty detail pane |
| `lg` | 280px | A full-page empty state |
| `xl` | 560px | A hero. At most one on a page |

- **Load cost:** at 2x, `xs` and `sm` load the 160 or 320 file (under 25 KB), `md` the 320 file, `lg` the 640 file and `xl` the 1200 file (about 70 KB). Never load a 1200 file for an image under 320px wide.
- **Lazy by default.** Set `priority` only when the illustration is in the first screen of a page (a working state, a hero). Everything else loads when it scrolls near.
- **Decoration only.** `alt` is empty: the text next to the illustration says what it means. Never put a number, a status or an action only in an illustration.
- **One per view area, and only where it explains a state or a section:** empty, working, stopped, success, or a section header. Never in a table row, a list row, a button or a badge; those use `Icon`.
- **No effects.** No shadow, rotation, recolor, crop or animation on the image. A drop shadow is allowed only on a hero on a Clay page.
- **To add an illustration:** generate it in this style with a transparent background (Cenini memory "Blossom project: approved style"), check the cut-out on Navy and on White, save the original in `design/illustrations/`, add the name and its width/height ratio to `Illustration.tsx`, then run `scripts/illustrations.sh`. Glass does not cut out well from a render with a floor: generate it with native transparency instead.
- **Rejected:** flat paper-cut shapes, abstract particles, gradients, glow. They do not match the set.

## UI Polish Backlog

Findings from the December 2026 review that are not done yet. Remove an item when it ships.

| Area | Finding | Suggested fix |
|------|---------|---------------|
| Case page | The assistant summary shows raw values: `2026-10-22`, `35.00`, `-75.00`. | Ask the agent prompt for formatted dates and money (`Oct 22`, `$35.00`), or format the facts in the API. |
| Case page | The summary is one long paragraph of 80-100 words. | Ask the agent for three short bullet facts plus one sentence, and show the long text behind "Read the full summary". |
| Case page | On a long case the decision buttons scroll out of view while the reviewer reads the evidence and edits the reply. | A sticky decision bar at the bottom of the case pane, shown when the recommendation panel is out of view. |
| Case page | A case with a high-risk or blocked status repeats the same reason in the status panel and in the checks list. | Show the reason one time, in the status panel. |
| Queue | In the "Ready for you" view every row shows the same "Ready for your decision" badge. | Hide the status badge when the view already filters by that status; show risk only. |
| Queue | Subjects such as "Member message" or test titles ("Spanish", "Prompt injection") are not real subjects. | Let the intake step write a short subject from the message topic. |
| Queue | `amount_in_question` comes back as `0.00` when the amount is not known. | Return `null` from the API for an unknown amount. |
| Member | Bank descriptions are raw core text ("Fee Withdrawal ; Courtesy Pay fee"). | Map them to clean merchant names and categories in the member account API. |
| Member | There is no way to see activity older than the last API page. | Paging in the member account API, when the product needs it. |
| Admin | Number fields use the browser locale (`50,00` in Spanish). | Format and parse with one fixed product locale. |
| Admin | Version history shows a role ("Admin", "Reviewer") for two known IDs and a raw staff ID for anyone else. | Show the staff member's name from the staff table. |
| All | No dark theme. | Decide from where staff use the console. Add it only if they work in low light, for example on night shifts. |

## Agent Prompt Guide

**Quick Color Reference**
- Text: #001d3d
- Background: #efeeed
- Card: #ffffff
- Border: #e1dfd8
- Brand / primary action: #001d3d (filled action)
- Accent / single high-stakes action: #dc634b
- Success: #2e7d4f
- Error: #b3261e

**3 Example Component Prompts**

1. *Evidence card*: White card on Clay, 24px border-radius, 24px padding, Sand 1px border. Top: Terracotta 14px label. Below: Inter 600 20px Navy (#001d3d) title, then Inter 400 16px Steel (#6e6e6e) body text. No shadow.

2. *Decision bar*: Navy pill 'Approve refund' (White text), Ghost pill 'Edit reply' and Ghost pill 'Reject', 12px gap, aligned right. One plain sentence on the left that says what happens on approve.

3. *Status badge*: 'Needs review' in Inter 500 14px Navy on Clay, 12.8px radius, 4px 12px padding.

## Type System Signature

Blossom's type system is a two-family composition, not a single-family hierarchy. Inter carries 95% of the work at all functional roles. Gambetta italic enters once — in the main headline — to italicize a single word or short phrase that carries the point. The italic serif is not decorative; it's editorial. When generating new pages, default to Inter for everything; reach for Gambetta italic only for the single most important word in the single most important headline on the page.

## Quick Start

### CSS Custom Properties

```css
:root {
  /* Colors — Blossom brand */
  --color-navy: #001d3d;
  --color-clay: #efeeed;
  --color-terracotta: #dc634b;
  --color-white: #ffffff;

  /* Colors — neutral greys */
  --color-sand: #e1dfd8;
  --color-graphite: #27272a;
  --color-steel: #6e6e6e;
  --color-ash: #797876;
  --color-fog: #a3a3a3;

  /* Colors — status */
  --color-success: #2e7d4f;
  --color-error: #b3261e;

  /* Typography — Font Families */
  --font-inter: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-gambetta: 'Gambetta', 'Source Serif 4', 'Newsreader', ui-serif, Georgia, serif;
  --font-system-ui: system-ui, ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;

  /* Typography — Scale */
  --text-caption: 14px;
  --leading-caption: 1.5;
  --tracking-caption: -0.14px;
  --text-body-sm: 16px;
  --leading-body-sm: 1.5;
  --tracking-body-sm: -0.32px;
  --text-body: 18px;
  --leading-body: 1.43;
  --tracking-body: -0.36px;
  --text-subheading: 20px;
  --leading-subheading: 1.42;
  --tracking-subheading: -0.46px;
  --text-heading-sm: 32px;
  --leading-heading-sm: 1.16;
  --tracking-heading-sm: -0.96px;
  --text-heading: 48px;
  --leading-heading: 1.13;
  --tracking-heading: -2.88px;
  --text-display: 64px;
  --leading-display: 1.05;
  --tracking-display: -6.4px;

  /* Typography — Weights */
  --font-weight-regular: 400;
  --font-weight-medium: 500;
  --font-weight-semibold: 600;
  --font-weight-bold: 700;

  /* Spacing */
  --spacing-unit: 4px;
  --spacing-4: 4px;
  --spacing-8: 8px;
  --spacing-12: 12px;
  --spacing-16: 16px;
  --spacing-20: 20px;
  --spacing-24: 24px;
  --spacing-28: 28px;
  --spacing-32: 32px;
  --spacing-40: 40px;
  --spacing-48: 48px;
  --spacing-64: 64px;
  --spacing-80: 80px;

  /* Layout */
  --page-max-width: 1200px;
  --card-padding: 24px;

  /* Border Radius */
  --radius-lg: 8px;
  --radius-xl: 12.8px;
  --radius-2xl: 20px;
  --radius-3xl: 24px;
  --radius-full: 9999px;

  /* Named Radii */
  --radius-cards: 24px;
  --radius-badges: 12.8px;
  --radius-inputs: 12.8px;
  --radius-buttons: 9999px;

  /* Shadows */
  --shadow-md: rgba(0, 29, 61, 0.1) 0px 2px 10px 0px;

  /* Surfaces */
  --surface-page-canvas: #efeeed;
  --surface-card: #ffffff;
  --surface-brand: #001d3d;
}
```

### Tailwind v4

The web app already defines the Blossom colors in `apps/web/src/index.css`. Extend that `@theme` block; do not create a second one.

```css
@theme {
  /* Colors — Blossom brand */
  --color-navy: #001d3d;
  --color-clay: #efeeed;
  --color-terracotta: #dc634b;
  --color-white: #ffffff;

  /* Colors — neutral greys */
  --color-sand: #e1dfd8;
  --color-graphite: #27272a;
  --color-steel: #6e6e6e;
  --color-ash: #797876;
  --color-fog: #a3a3a3;

  /* Colors — status */
  --color-success: #2e7d4f;
  --color-error: #b3261e;

  /* Typography */
  --font-inter: 'Inter', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-gambetta: 'Gambetta', 'Source Serif 4', 'Newsreader', ui-serif, Georgia, serif;

  /* Typography — Scale */
  --text-caption: 14px;
  --text-body-sm: 16px;
  --text-body: 18px;
  --text-subheading: 20px;
  --text-heading-sm: 32px;
  --text-heading: 48px;
  --text-display: 64px;

  /* Border Radius */
  --radius-xl: 12.8px;
  --radius-3xl: 24px;

  /* Shadows */
  --shadow-md: rgba(0, 29, 61, 0.1) 0px 2px 10px 0px;
}
```
