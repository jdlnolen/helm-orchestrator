# Dashboard layouts

Use [the shared stylesheet](dashboard-layouts.css) for new Helm dashboards. Select Overview by default. The owner can choose any of the five layouts when creating or updating a dashboard. Keep the selected value in the project's dashboard source across refreshes. Apply it to an existing dashboard when the owner requests a layout change.

| Layout | Value | Use |
| --- | --- | --- |
| Overview | `overview` | See the next action and recap together. |
| Project brief | `brief` | Read a short project record in one column. |
| Decision focus | `decision` | Give the owner room to read the current decision and its options. Use the options in the project record. |
| Evidence desk | `evidence` | Keep documents, figures and the X-ray visible alongside the action and recap. |
| Checkpoint review | `review` | Review changes in a compact history next to the recap. |

## Use in Sites source

1. Copy `dashboard-layouts.css` into the dashboard's static output and link it from the dashboard page. For an inline-only build, place the stylesheet in a `style` element in the page head. Keep the viewport meta tag.
2. Set `data-helm-layout` to the selected value on the dashboard's main content wrapper. Add `data-helm-section` to the existing direct children in the order below. Use two children in the context section for goal and current state. For Checkpoint review, use two children in the next-action section for the heading and the instruction with its copy button.
3. Use `data-helm-hold` on the visible hold label when present. Use `data-helm-copy` on the existing copy button. Keep the button's handler and feedback. Preserve the source text, task IDs, approval state, document URLs, figures, X-ray navigation, existing controls and publication target.
4. If the dashboard keeps legacy styles, [check the existing palette rules](#check-legacy-styles-with-overview). Check the selected layout on desktop and phone. Verify the goal and dated state, next action, copy button and fallback, recap, evidence links and history that apply. Keep the existing Site and its access settings.

```html
<main data-helm-layout="overview">
  <h1 data-helm-section="title">Project title</h1>
  <section data-helm-section="context" aria-label="Project goal and current state">
    <div><!-- Overall project goal --></div>
    <div><!-- Current state, hold when applicable, and dated checkpoint --></div>
  </section>
  <figure data-helm-section="schematic" aria-labelledby="project-schematic-title">
    <figcaption id="project-schematic-title">What the project builds</figcaption>
    <!-- Drawing, text description, and a short progress note when useful -->
  </figure>
  <section data-helm-section="next">
    <div><!-- Next action heading, task ID and owner --></div>
    <div><!-- Existing instruction, copy button and feedback --></div>
  </section>
  <section data-helm-section="recap"><!-- Latest recap --></section>
  <section data-helm-section="evidence"><!-- Evidence, documents, visuals and X-ray --></section>
  <section data-helm-section="history"><!-- Checkpoint history --></section>
</main>
```

These sections keep the same reading order on phones. Include optional sections when there is project content for them.

## Place the project schematic

Use [the schematic contract](project-dashboard.md#put-the-project-schematic-below-the-goal-and-current-state). Add a direct child with `data-helm-section="schematic"` after the context section. Load [the schematic stylesheet](dashboard-schematic.css) after the shared layout styles. Use an accessible figure with a short text description. Use `.helm-schematic-narrow` and `.helm-schematic-wide` for separate phone and desktop views when needed. Verify that the schematic reads well before the next action.

## Check legacy styles with Overview

When the dashboard keeps legacy CSS, inspect computed text and background colors on the rendered page. Old selectors can override the button color. A footer can keep its old color instead of inheriting the Helm palette. Check labels, links, time stamps, footers, and controls on their actual surfaces. Check the default and hover states, and verify the keyboard focus indicator. Use a contrast ratio of at least 4.5 to 1 for ordinary text.

Remove the conflicting rule or correct it in a local adapter. Load the adapter after the legacy rules and shared stylesheet. Scope the rule to the selected layout and affected elements. Pair a control's foreground and background from the same palette. Keep the shared file intact. If a short evidence panel stretches to the height of its neighbor, set `align-self: start` on that panel.

This example uses the project classes `primary` and `archived-footer`. Use the classes from the dashboard source.

```css
[data-helm-layout="overview"] button.primary[data-helm-copy],
[data-helm-layout="overview"] button.primary[data-helm-copy]:hover {
  background-color: var(--helm-accent);
  color: var(--helm-page);
}

[data-helm-layout="overview"] .archived-footer {
  color: var(--helm-muted);
}

[data-helm-layout="overview"] > [data-helm-section="evidence"] {
  align-self: start;
}
```

Check the affected controls and panels at 390 and 1280 pixels before publication. Confirm computed contrast again after the local fix. Check that the short panel fits its content and the page has no horizontal overflow. Preserve the copy handler, task states, and links. Record the browser checks with the dashboard's publication evidence.
