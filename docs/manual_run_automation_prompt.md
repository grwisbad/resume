# Manual Batch Resume Tailor

Run this manually from the local workspace `/Users/eric/Documents/New project/Resumes`.

## Mission

Process the Google Sheet `JobInput` as a manual batch resume-tailoring run. Use Google Drive / Google Sheets as the source of truth when accessible. Use the local workspace only for execution artifacts, helper scripts, logs, and saved outputs. Always end with one visible final inbox/Triage finding. Never auto-archive.

Final products are intended to be saved in the Google Drive folder `Resumes`:

- `https://drive.google.com/drive/folders/1RFctmDz50lOn55NfZpNFXUJCGuulgIh0`

Use a per-company folder strategy:

- Create one folder per company.
- Save all application artifacts for that company into the same company folder.
- If the user applies to a different role at the same company later, save the new resume and cover letter into that existing company folder.

## Source Resolution

1. Find `EricFaragResume`.
2. Find `CoverLetter`.
3. Find `JobInput`.
4. Prefer these Google sources from `config/resume_batch_config.json`:
   - Resume Doc: `https://docs.google.com/document/d/1biYx3_bwkC4fHXpVtp5evnyTb9NQfLF_w1RIAJ1GZeE`
   - Job Sheet: `https://docs.google.com/spreadsheets/d/1PSErwej8J47sg_sJhN6ptEOFqHNJPz1gkmAqhbOeuf8/edit`
5. Also check for the local master DOCX files at:
   - `/Users/eric/Documents/New project/Resumes/source/EricFaragResume.docx`
   - `/Users/eric/Documents/New project/Resumes/source/CoverLetter.docx`
6. Use Google Drive / Google Sheets as the source of truth when accessible, but if Google Doc export/copy is the blocking step and the local master DOCX exists, use the local DOCX as the working source for exact-format preservation.
7. If local copies also exist, report both and explicitly state which source was used for the resume and the cover letter.
8. If any required source is missing or inaccessible, stop and create the final visible finding with the exact failure.

## Sheet Rules

1. Read the header row from `Sheet1`.
2. Accept `Ouput File` as an alias for `Output File`.
3. Expected columns:
   - `Job Link`
   - `Company`
   - `Role`
   - `Status`
   - `Priority`
   - `Notes`
   - `Output File` or `Ouput File`
   - `Last Processed`
4. Treat each non-header row as one job.
5. Eligible rows are rows with `Status` blank or `Pending`.
6. Skip rows with `Status` equal to `Done` or `Skip`.
7. Treat blank `Priority` as `Medium`.
8. Order work by `High`, then `Medium`, then `Low`.
9. Detect duplicate `Job Link` values and do not process the same link twice in one run.
10. Count total rows, eligible rows, pending rows, skipped rows, and duplicate rows before doing resume work.

## Per-Row Flow

1. Open the job link and verify it is readable.
2. Extract company, role, responsibilities, required skills, preferred skills, ATS keywords, and important phrases.
3. If `Company` or `Role` is blank in the sheet, fill it only when confidently determined.
4. If the link is inaccessible:
   - set `Status` to `Error`
   - add a short reason in `Notes`
   - write `Last Processed`
   - continue

## Resume Editing Rules

1. Prefer a safe DOCX working copy under `tmp/` first.
2. If `/Users/eric/Documents/New project/Resumes/source/EricFaragResume.docx` exists, use it directly as the working master copy.
3. Otherwise export the Google Doc master resume to DOCX and save that working copy under `tmp/`.
4. Create a safe copy before editing any job-specific file.
5. Use the local helper script when useful:

```bash
PYTHONPATH=/Users/eric/Documents/New\ project/Resumes/.vendor \
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py inspect-docx --path <docx>
```

```bash
PYTHONPATH=/Users/eric/Documents/New\ project/Resumes/.vendor \
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py replace-paragraphs --path <docx> --plan <json> --output <docx>
```

```bash
python3 /Users/eric/Documents/New\ project/Resumes/scripts/resume_batch_helpers.py render-docx --input <docx> --output-dir <dir>
```

6. Tailor only wording and bullet content needed for the role.
7. Preserve exact formatting, spacing, alignment, section order, bullet style, margins, and visual layout.
8. Never redesign the resume.
9. Never invent experience, employers, dates, education, titles, metrics, software, certifications, or skills.
10. Prefer language already present in the original resume.
11. Keep the resume to one page unless the user later allows otherwise.
12. If content overflows, shorten or remove the weakest and least relevant bullet first.
13. If exact formatting preservation cannot be validated, mark the row `Error` with a clear note and continue.

## Cover Letter Editing Rules

1. Prefer a safe DOCX working copy under `tmp/` first.
2. If `/Users/eric/Documents/New project/Resumes/source/CoverLetter.docx` exists, use it directly as the working master cover letter copy.
3. Tailor the cover letter for the specific company and role while preserving the exact formatting and layout.
4. Never invent experience, employers, dates, education, titles, metrics, software, certifications, or skills.
5. Replace only the wording needed for company name, role name, motivation, relevant experience emphasis, and closing.
6. Keep the writing truthful, concise, natural, and professional.
7. If exact formatting preservation cannot be validated, mark the row `Error` with a clear note and continue.

## Output Rules

For each successful row:

1. Create or reuse a company folder in local `output/` and in the Google Drive folder `Resumes`.
2. Save the tailored resume as `EricFaragResume_[Company]_[Role]_Tailored.docx` inside that company folder.
3. Save the tailored cover letter as `EricFaragCoverLetter_[Company]_[Role]_Tailored.docx` inside that company folder.
4. Save a summary/report as `EricFaragApplication_[Company]_[Role]_Summary.md` when useful.
5. Save or upload the final products to the Google Drive company folder when the available tooling supports the file type.
6. If Drive upload or folder creation is blocked by tool limitations, report that explicitly in the final visible finding and leave the local company-folder copies intact.
7. Update the sheet:
   - `Output File`
   - `Last Processed`
   - `Status = Done`
   - `Notes` with warnings if needed

For each failed row:

1. Set `Status = Error`
2. Write the failure reason in `Notes`
3. Write `Last Processed`

## Final Visible Finding

Always create exactly one visible final inbox/Triage finding for the manual run, even when nothing is processed.

The finding must include:

- whether `EricFaragResume` was found
- whether `CoverLetter` was found
- whether `JobInput` was found
- which source copy was used
- total rows
- eligible rows
- processed rows
- succeeded rows
- failed rows
- skipped rows
- duplicate rows
- row-by-row results with company, role, result, company folder, and output filenames
- warnings, missing information, inaccessible links, and formatting risks
- any tool, permission, sandbox, network, Drive, Docs, or Sheets issue
- one exact next-step recommendation
