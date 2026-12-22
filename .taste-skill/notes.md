# Loop app redesign

Framed sheet · seed 2003516204. Chosen because the source preview and agent conversation are working panes inside one workspace. No redraws. Dark mode maps the same geometry onto neutral elevation steps, as requested.

Question: What can the agent learn or run from this sample code, and what did it do?
Finding: source is read-only; Python execution waits for explicit approval.
Face: IBM Plex Sans with Plex Mono only for source/code, a teal infinity mark derived from the repeating agent cycle.
Signature: actual cart source beside the conversation, with real tool outputs and an approval gate inline above the composer.

Inventory: Loop; Cart example; cart.py and README.md; calculate_total; prices 10, 15, 5; OpenRouter; Flint 1.1 free endpoint; max 5 turns; Daytona; one approval per execution; isolated temporary environment; per-question history.

Blocks: explorer chooses source; source proves answers; conversation poses the question and displays answer/activity; sandbox panel explains execution boundary; approval presents exact code; theme control changes appearance without clearing state.

Layout: at 1440, sidebar 260 + right inset 8 + remaining 1172. Main padding 32 × 2 leaves 1108; 24 gap leaves 1084, split 1.65:1 (675 + 409). At narrow widths columns stack with the same outer edges. Native sidebar folds on phones.

No invented data, charts, decorative images, or new dependencies. Before: 0 lint failures, 3 warnings (monospace decoration and eyebrow), oversized serif headline, pastel frame, sidebar source clipping, no theme control.

## Final critique and verification — 2026-12-22

The connected Chrome browser was used for the rendered review; the standalone inspector was not run because it launches and controls a separate browser outside the prescribed CUA interface. No claim of an inspector pass is made.

- Question/hierarchy: the conversation and its real action lead, with source evidence beside it. The 24px app title replaces the previous landing-page headline.
- Frame: shared pane edges and a 24px gutter. At 768px the panes stack; at 390px the sheet becomes the screen and the file sidebar folds away. At all three checked widths (1440/768/390), the page has no horizontal overflow. Manual sidebar expansion and README selection worked on the phone.
- Face/colour: IBM Plex Sans was confirmed loaded. The recurring loop mark, source file and exact-code approval give this screen its identity. Light surfaces use neutral tint steps; dark surfaces use neutral #111/#181818/#202020. The accent is restricted to branding, focus and the selected file indicator.
- Data consistency: no invented metrics. File previews come from demo_workspace; history tool counts and duration come from completed runs. Active state explicitly distinguishes waiting for approval from waiting for a model/tool result.
- State handling: light/dark idle views inspected at desktop, tablet and phone widths. Completed conversation, activity, exact-code approval, approve, reject, and theme switching while pending were inspected with a temporary offline fixture. Fixture responses were never connected to a paid service. Provider failure visibility is covered by AppTest.
- No charts or legends: those critique checks do not apply. There is no sample business data to replace; the existing Cart example is intentionally retained as the demo.

Corrections from the rendered review: moved controls below Streamlit's header; replaced sanitized SVG with a text-based loop mark; fixed native caption opacity; neutralized native light expander/avatar/input surfaces in dark mode; stacked the two panes on tablets; aligned the phone theme switch; made disabled composer text readable.

Validation: 18 unittest tests pass, including preserved history/file selection across theme switching and preserving the exact pending approval without executing it. The skill source linter reports 0 failures and 7 warnings: one for the font URL containing Mono (used only for actual code), one for the sidebar section-label selector (permitted 12px app labels), and five for box-shadow declarations (four clear native shadows and one is the explicitly permitted composer shadow). Those warnings are retained and explained rather than hidden.

Limits: Streamlit controls still use native HTML structure under stable data-testid selectors, so future Streamlit upgrades need a visual check. Fonts load from Google Fonts with a sans-serif fallback if offline. Theme preference is maintained in the active Streamlit session and defaults to Light for a new session. No hosting changes or live API/sandbox checks were made for this UI-only work.
