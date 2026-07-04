# Inside Buddy Super Phase 2 - Knowledge Expert Engine

Super Phase 2 adds a local knowledge expert layer to Inside Buddy.

It can:

- Read supported text-like local files.
- Scan folders recursively.
- Build a saved local knowledge index.
- Search relevant source snippets.
- Answer questions using only indexed local knowledge.
- Show source file paths and line numbers.
- Work offline without any external API.

## Why this matters

Super Phase 1 gave Inside Buddy a brain router: it can understand what type of task the user wants.

Super Phase 2 gives the assistant a stronger local knowledge layer: when the user asks a question about local files, the assistant can retrieve relevant passages and answer with citations instead of guessing.

## Files added

- `app/super_phase_2_knowledge_expert.py`
- `scripts/super_phase_2_knowledge_expert.py`
- `tests/test_super_phase_2_knowledge_expert.py`
- `docs/super_phase_2_knowledge_expert.md`

## Run

Index folders or files:

```bash
python scripts/super_phase_2_knowledge_expert.py index docs app
