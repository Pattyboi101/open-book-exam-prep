# Documentation

Read in this order if you're new:

1. **[../README.md](../README.md)** — start here: what the project is, install, quick start
2. **[../AGENTS.md](../AGENTS.md)** — short orientation for any LLM agent (Claude Code, Cursor, Codex) asked to set this up for a user
3. **[architecture.md](architecture.md)** — what each of the five pipeline stages does, where each lives in the codebase
4. **[writing-rubrics.md](writing-rubrics.md)** — how to design your `course.yaml` rubric (criteria, weights, bands), with worked STEM vs humanities examples
5. **[writing-templates.md](writing-templates.md)** — how to author custom `lecture_format.md`, `question_style.md`, and `rubric_prompt.md` templates when the defaults don't fit your discipline

Internal design docs (provenance, not user-facing):

- **[superpowers/specs/](superpowers/specs/)** — original RAG-vault pipeline design (2026-04-28), practice-paper skill design (2026-05-02), and open-source productization design (2026-05-02)
- **[superpowers/plans/](superpowers/plans/)** — implementation plan for the original pipeline build
