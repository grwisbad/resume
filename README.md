# Resumes Manual Batch Workflow

This workspace is the local execution layer for a manual-run batch resume-tailoring automation.

Google Drive / Google Sheets are the source of truth when accessible:

- Master resume: `EricFaragResume`
- Master cover letter: `CoverLetter`
- Input sheet: `JobInput`
- Final output folder: [Resumes](https://drive.google.com/drive/folders/1RFctmDz50lOn55NfZpNFXUJCGuulgIh0)

Local working master resume now available at:

- `/Users/eric/Documents/New project/Resumes/source/EricFaragResume.docx`
- `/Users/eric/Documents/New project/Resumes/source/CoverLetter.docx`

The local `Resumes` folder is only for:

- helper scripts
- temporary exported files
- logs
- generated output resumes and summaries

## Key Files

- `config/resume_batch_config.json`: pinned source IDs, paths, and sheet-column aliases.
- `docs/manual_run_automation_prompt.md`: the manual-run automation instructions.
- `scripts/resume_batch_helpers.py`: safe local helper CLI for DOCX copies, paragraph replacement, report writing, and rendering.
- `source/EricFaragResume.docx`: local master DOCX working source supplied by the user.
- `source/CoverLetter.docx`: local master cover-letter DOCX working source supplied by the user.

## Output Organization

- Create one local folder per company under `output/`.
- Put that company's tailored resume, tailored cover letter, and application summary into the same folder.
- Reuse the same company folder if a later batch generates artifacts for a different role at that same company.
- The intended mirrored destination in Google Drive is the `Resumes` folder, with one subfolder per company when tooling allows it.

## Local Commands

Inspect a DOCX:

```bash
PYTHONPATH=/Users/eric/Documents/New\ project/Resumes/.vendor \
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py inspect-docx --path /path/to/file.docx
```

Copy a DOCX:

```bash
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py copy-docx --source /path/to/source.docx --destination /path/to/output.docx
```

Apply paragraph replacements from a JSON plan:

```bash
PYTHONPATH=/Users/eric/Documents/New\ project/Resumes/.vendor \
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py replace-paragraphs --path /path/to/input.docx --plan /path/to/plan.json --output /path/to/output.docx
```

Render a DOCX for page-count validation when local rendering tools exist:

```bash
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py render-docx --input /path/to/output.docx --output-dir /path/to/render_dir
```

## Important Safety Rule

If exact layout preservation cannot be validated confidently, the run should mark the row `Error`, write the reason back to the sheet, and include the issue in the final visible Triage summary.
