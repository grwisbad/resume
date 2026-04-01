# Contributing

## Development flow

1. Create a branch from `main`.
2. Keep changes scoped to the automation system, helper scripts, docs, or config.
3. Run:

```bash
make ci
```

4. If you touch DOCX behavior, also run:

```bash
make doctor
```

5. Open a pull request with:
   - what changed
   - why it changed
   - what you ran to validate it
   - any remaining runtime or connector limitations

## Repository rules

- Treat Google Sheets and Google Drive as the operational source of truth when accessible.
- Treat `source/` as the local fallback working masters for exact-format DOCX editing.
- Do not commit generated outputs, logs, or tmp artifacts.
- Be conservative about resume and cover-letter edits. Truthfulness and layout preservation are more important than aggressive rewriting.

## Local checks

```bash
make validate
make doctor
make test
```
