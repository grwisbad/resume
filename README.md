# Resume Batch Automation

This repository is the GitHub-backed development home for a manual-run batch application tailoring workflow.

It uses:

- Google Sheets as the job queue and processing state tracker
- Google Drive as the preferred source of truth and intended final storage destination
- local DOCX master files for layout-preserving working copies when Google export is the blocker
- local helper scripts for safe, repeatable resume and cover-letter generation

## What the system does

For each eligible row in `JobInput`, the workflow is designed to:

1. resolve the source files
2. read and prioritize eligible jobs
3. inspect the job posting
4. tailor a resume
5. tailor a cover letter
6. save outputs into a per-company folder
7. update the sheet
8. post one visible final manual-run summary

## Repository layout

- [config/resume_batch_config.json](/Users/eric/Documents/New%20project/Resumes/config/resume_batch_config.json): pinned paths, source IDs, naming rules, and sheet aliases
- [docs/manual_run_automation_prompt.md](/Users/eric/Documents/New%20project/Resumes/docs/manual_run_automation_prompt.md): the high-level run contract for the automation
- [automations/resume-batch-tailor.toml](/Users/eric/Documents/New%20project/Resumes/automations/resume-batch-tailor.toml): tracked copy of the Codex automation definition
- [scripts/resume_batch_helpers.py](/Users/eric/Documents/New%20project/Resumes/scripts/resume_batch_helpers.py): helper CLI for path generation, DOCX edits, report writing, config validation, and environment checks
- [source/EricFaragResume.docx](/Users/eric/Documents/New%20project/Resumes/source/EricFaragResume.docx): local master resume working source
- [source/CoverLetter.docx](/Users/eric/Documents/New%20project/Resumes/source/CoverLetter.docx): local master cover-letter working source
- `output/`: generated application artifacts by company
- `tmp/`: scratch files, replacement plans, and intermediate run artifacts
- `logs/`: local run logs

## Local development flow

Clone the repo, then run:

```bash
make validate
make doctor
make test
```

`make ci` runs the validation and test checks together.

## Helper commands

Inspect a DOCX:

```bash
python3 scripts/resume_batch_helpers.py inspect-docx --path source/EricFaragResume.docx
```

Validate pinned config and local source paths:

```bash
python3 scripts/resume_batch_helpers.py validate-config
```

Check local runtime readiness:

```bash
python3 scripts/resume_batch_helpers.py doctor
```

Create or reuse a company folder and print output paths:

```bash
python3 scripts/resume_batch_helpers.py application-paths \
  --company "MSCI" \
  --role "Private Assets Product Intern"
```

Apply paragraph replacements from a JSON plan:

```bash
python3 scripts/resume_batch_helpers.py replace-paragraphs \
  --path output/MSCI/EricFaragResume_MSCI_Private_Assets_Product_Intern_Tailored.docx \
  --plan tmp/retry_company_cover/msci_resume_plan.json
```

## GitHub development workflow

- Keep `main` deployable and documented.
- Make changes on a branch.
- Run `make ci` before pushing.
- Open a pull request using the repo template.
- Use GitHub as the history and collaboration layer for scripts, prompts, config, and automation definitions.
- Keep generated outputs, logs, and tmp artifacts out of source control.

## Operational constraints

- Accuracy beats aggressive rewriting.
- Resume and cover-letter edits must stay truthful.
- Formatting preservation matters more than clever wording.
- If exact layout preservation cannot be validated confidently, the run should mark the row `Error` and report the blocker.
- Some Google Drive actions are still runtime-dependent. If DOCX upload or folder creation is unavailable, the workflow should report that explicitly and preserve the local output folder as the canonical result.
