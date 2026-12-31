# Route mathematical work

Use the installed `compound-mathematics` skill for mathematical questions, conjectures, proof development, formalization audits and experiment preparation. Resolve the active client's enabled package and read its actual `SKILL.md` and required references. Do not treat a cached path or version label as verification of its files. Use its freshness procedure when supplied. Otherwise compare installed metadata and files with the named repository at a pinned live revision. Report unknown or stale state. Do not silently install or update a dependency.

Resolve the approved Compound Mathematics installation for the current client. If it is unavailable, continue with independently useful planning within the authorized scope.

Keep one dossier and reuse the project's Blueprint. Record claim IDs, exact statement revisions, hypotheses, written proofs, formal declarations and their dependency links. Keep statement review, written-proof review, Lean checks, correspondence review and experiment readiness separate. A changed claim makes affected dependent evidence stale. Compilation or a Blueprint marker alone does not prove correspondence with the intended theorem.

For Lean work, also apply [the project Blueprint contract](lean-blueprint.md). Use pinned tools, final-declaration axiom audits and semantic statement comparison. Missing tools permit planning. They do not establish formal verification.

Experiments default to **preparation only**. Return the protocol and requested unexecuted scaffold. Do not run simulations, benchmarks, sweeps or counterexample searches through imports, smoke tests, CI or delegation. A later explicit bounded execution grant applies only to that task. Lean kernel checks within authorized formalization retain the selected skill's proof-checking boundary.

Pass the loaded skill, revision, dossier, exact claim and allowed actions to workers. Retain Helm's model allocation, Sol review, X-ray, data visuals and project holds. Academic mathematical exposition uses academic style. Chat, dashboard and operational text use ASD-STE100. Route substantial prose through Compound Writing within that choice.


At verified checkpoints and handoff, apply [the shared learning duty](workflow-learning.md#require-a-checkpoint-for-every-compound-workflow). Use the skill's preserve-completed-work procedure. Retain exact assumptions and evidence for reviewed results and failed routes. Record unresolved claims without promoting them to theorems.

## Select a research workflow

Use the installed Attack Hard Problems skill for difficult mathematical investigations. It owns the question, permitted actions, finite user-selected budget, and final verification. Reuse its research loop. [Attack Hard Problems](https://github.com/jdlnolen/attack-hard-problems)

- **AutoResearch.** Use the installed skill's default loop for open investigations. It tests competing ideas and adapts as evidence arrives. Helm can also supervise a project-specific experiment harness. Some projects adapt the [Karpathy autoresearch pattern](https://github.com/karpathy/autoresearch). Use the selected project's evaluator, limits, and reserved verification checks.
- **GEPA.** Consider this optimizer for an editable candidate with repeatable scoring and useful diagnostic feedback. Read the mathematics skill's GEPA selection reference and the installed Attack Hard Problems execution contract before selection. Give GEPA an allocation from the same budget and reserve independent verification. [GEPA](https://github.com/gepa-ai/gepa)

Verify AutoResearch and GEPA support in the selected skill version. For experiments, retain the preparation-only default and use the task's explicit authority for any execution.

## Render mathematical text from LaTeX

Apply this rule to mathematics in dashboards, documents and requested PDFs. It controls presentation only.

- **Keep the source.** Keep editable, copyable LaTeX with the text. Use the project's notation and its Blueprint or TeX source. Do not keep a separate copy of a mathematical statement.
- **Use explicit delimiters.** Write inline mathematics as `\(x \in \mathbb{R}^{n}\)` and displayed mathematics as `\[ f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h} \]`. Each delimiter has one backslash in the source. Double it only where a programming-language string requires the escape. If Markdown processing comes before the renderer, keep the delimiter backslash intact. A project can keep an established equivalent, such as `$$ ... $$` for displayed mathematics. Do not make single dollar signs global delimiters, because they also mark currency. Do not render code or source blocks as mathematics.
- **Use the project's web renderer.** Render inline and displayed mathematics in dashboard and document views with MathJax or KaTeX. Use the project's established renderer when it has one. Pin compatible versions. Bundle or serve the assets within the existing CSP and privacy rules. Do not send private mathematical source to a remote rendering service by default. Web renderers support mathematical notation, not complete LaTeX documents.
- **Compile PDFs locally.** Use the project's established local LaTeX tools. For a trusted document with existing authority, keep the normal scoped build. Before you compile contributor-controlled or uncertain material, apply [the shared execution prerequisite](../../model-handoff/SKILL.md#establish-worker-execution-containment). Treat TeX sources, class and style files, Lua code, `latexmkrc` and `.latexmkrc` files, Makefiles, build scripts, and wrappers as executable input.
- **Verify the PDF build controls.** Check the options of the actual installed tools. For lower-trust `latexmk` builds, use `-norc` to stop automatic rc loading, and do not load an unreviewed rc file explicitly. Do not use an unreviewed wrapper or Makefile. Disable shell escape with the engine's supported option, such as `-no-shell-escape`, and confirm that the build tool passes it to the engine. Use an output restriction such as `openout_any=p` where the engine supports it. Do not claim read isolation from `openin_any`; it has no effect in TeX Live 2026. Enforce readable and writable paths with actual host file containment. If that containment is unavailable, record compilation as not run and keep the source available. This rule does not authorize experiments or proof execution.
- **Inspect the rendered output.** Check the notation that the material uses: inline symbols, fractions, subscripts, superscripts, aligned equations and matrices. Check wrapping, overflow, fonts, labels, references and readable zoom on desktop and phone layouts. A successful build is not visual verification. Record a device check that did not occur as unknown.
- **Report rendering gaps.** An unknown macro, a missing asset or a renderer error makes the rendering incomplete. Keep the escaped, copyable source visible and report the error. Do not remove terms. Do not report source-only text as rendered output.
- **Keep the mathematics unchanged.** Keep accessible mathematics or a text/source fallback. Formatting does not change claims, notation, hypotheses, quantifiers or proof status. Successful typesetting does not validate a mathematical claim.

Helm supplies this rule only, with no renderer, package or template. An existing dashboard adds its renderer during its own authorized update.
