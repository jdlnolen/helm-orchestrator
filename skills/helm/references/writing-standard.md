# Writing with ASD-STE100

Use ASD-STE100 for Helm writing except creative or academic content. Apply this rule to each message, document, or distinct section.

## Choose the writing style

Use ASD-STE100 for chat updates, questions, explanations, workflow guides, plans, progress records, handoffs, release notes, and dashboard text. Apply it to new technical comments and docstrings.

Use the work's creative style for scripts, stories, dialogue, and other creative content. Use the academic style for journal articles, grants, scholarly arguments, and other academic content.

Dashboard interface text, goal summaries, current-state summaries, and status updates always use ASD-STE100, including for creative and academic projects. Linked source works retain their applicable exceptions.

A project's purpose does not decide the style of every document. For example, a screenplay uses creative style. Its build instructions and progress messages use ASD-STE100. A grant uses academic style. Its file-transfer instructions and status messages use ASD-STE100.

If the choice is unclear, send a question to the user before you write the affected text. Identify the document or message in the question. Let the user select ASD-STE100 or the applicable creative or academic style.

Record the answer and its scope in existing task context. Reuse that answer when its scope still applies. Continue independent authorized work while the question is pending.

For mixed content, apply each confirmed style to the relevant sections. If a section's style is unclear, send a question to the user before you write that section.

## Apply the standard

Use the official writing rules and dictionary. The checked source is ASD-STE100 Issue 9, dated January 15, 2025. This reference gives a short working summary. [Official standard](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf)

- Check words against the dictionary's approved meanings, parts of speech, and forms. Use permitted technical nouns and technical verbs.
- Use active voice. Use passive voice in descriptions only where the standard permits it.
- Limit procedural sentences to 20 words and descriptive sentences to 25 words. Apply the standard's word-count rules.
- Write instructions as commands. Give each sentence one instruction unless the standard permits combined actions. Put necessary conditions before the action.
- Keep each paragraph to one topic and at most six sentences.
- Keep multi-word nouns within the standard's limits. Use its permitted methods for longer technical nouns.
- Use consistent terms. Apply the rules for verb constructions and punctuation. Replace semicolons with separate sentences.

Before each chat update, do a dictionary check of the verbs and their parts of speech. Length limits are only one part of the standard.

Use “do a test,” “do a check,” or “complete the test” when those actions apply. A noun entry does not give permission to use the word as a verb.

Use permitted pronouns or the correct speaker name. Use the technical verb exception only within the standard's permitted categories and meanings.

Keep source quotations, code, commands, paths, identifiers, equations, and required labels exact. Apply the writing rules to the surrounding explanation.

## Use with other writing workflows

Apply this choice to both short messages and substantial drafts. Short updates use the same standard without starting a full writing workflow.

For substantial prose, use the current Compound Writing workflow. Give the selected skill the style choice and exceptions. Apply humanizer and editorial checks within that choice. Keep technical and academic meaning accurate.

Include the writing choice in worker instructions. Cover progress messages, generated documents, and any creative or academic exceptions. Require the worker to report unclear cases for a user decision.

Before sending or saving text, check its style choice, words, sentence structure, length, and source accuracy. Consult the official dictionary for uncertain terms.

If a required reference or check is unavailable, report the specific limit. Claim full conformity only after the required checks are complete.

## Report model use in chat

Add one short model-use line to each normal user-facing chat message. Include it in commentary, questions, acknowledgments, and final replies. Name the current assistant and any other models that did work since the latest human user message. Give the parts of the work each model did, such as framing, research, implementation, checking, review, or synthesis.

Keep the line cumulative across assistant messages. Start a new window at each human user message, including an answer to a question or approval request. Keep the same window after tool results, agent messages, and assistant updates. Include only work within that window, even if an active worker started earlier.

Use active host metadata and existing task receipts. Include ongoing work and nested worker or reviewer activity when the evidence supports it. Combine repeated entries for the same model and retain its different roles. Keep whole-task attribution in the existing task records. Use available evidence without making additional model calls or usage queries, or creating a new record for the line.

Label host-reported identity when it is the best evidence available. If the requested identity differs from the observed identity, distinguish the two. When only the request is known, label it as requested and say that actual identity is unknown. If no identity evidence is available, say that the model is unknown. Do not infer identity from a default, stale receipt, or planned allocation.

Include a failed attempt if the evidence shows that inference started. Mark that work as an attempt. A plan, a tool call, or a tool-only startup check does not establish model use.

Keep strict host control messages, code payloads, and tool output in their required format. After a standalone control message, include the cumulative line in the next normal chat message.

Example: **Models since your last message:** Model A (host-reported) — framing and checking · Model B — implementation.
