#!/usr/bin/env python3
"""Local helper CLI for manual batch resume tailoring runs."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / ".vendor"
if str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))


def sanitize_piece(value: str, fallback: str = "Unknown") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", (value or "").strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or fallback


def output_stem(company: str, role: str, suffix: str) -> str:
    return f"EricFaragResume_{sanitize_piece(company)}_{sanitize_piece(role)}_{suffix}"


def cover_letter_stem(company: str, role: str, suffix: str) -> str:
    return f"EricFaragCoverLetter_{sanitize_piece(company)}_{sanitize_piece(role)}_{suffix}"


def summary_stem(company: str, role: str, suffix: str = "Summary") -> str:
    return f"EricFaragApplication_{sanitize_piece(company)}_{sanitize_piece(role)}_{suffix}"


def company_folder_name(company: str) -> str:
    return sanitize_piece(company)


def company_folder_path(company: str, output_root: str | Path | None = None) -> Path:
    root = Path(output_root) if output_root else ROOT / "output"
    return root / company_folder_name(company)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_config(path: Path | None = None) -> dict[str, Any]:
    config_path = path or ROOT / "config" / "resume_batch_config.json"
    data = read_json(config_path)
    if not isinstance(data, dict):
        raise ValueError(f"Config file must contain a JSON object: {config_path}")
    return data


def resolve_repo_equivalent(path_value: str | None) -> Path | None:
    if not path_value:
        return None
    path = Path(str(path_value))
    if path.exists():
        return path
    parts = path.parts
    if "Resumes" in parts:
        resumes_index = parts.index("Resumes")
        candidate = ROOT.joinpath(*parts[resumes_index + 1 :])
        if candidate.exists():
            return candidate
    if path.is_absolute():
        name_candidate = ROOT / path.name
        if name_candidate.exists():
            return name_candidate
    return None


def write_json(data: Any) -> None:
    json.dump(data, sys.stdout, indent=2)
    sys.stdout.write("\n")


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def load_document(path: str | Path) -> Any:
    from docx import Document  # type: ignore

    return Document(path)


def copy_run_format(src_run: Any, dst_run: Any) -> None:
    dst_run.bold = src_run.bold
    dst_run.italic = src_run.italic
    dst_run.underline = src_run.underline
    dst_run.style = src_run.style
    if src_run.font is not None and dst_run.font is not None:
        dst_run.font.name = src_run.font.name
        dst_run.font.size = src_run.font.size
        dst_run.font.bold = src_run.font.bold
        dst_run.font.italic = src_run.font.italic
        dst_run.font.underline = src_run.font.underline
        dst_run.font.color.rgb = src_run.font.color.rgb
        dst_run.font.highlight_color = src_run.font.highlight_color


def cmd_make_filename(args: argparse.Namespace) -> int:
    stem_factory = {
        "resume": output_stem,
        "cover_letter": cover_letter_stem,
        "summary": summary_stem,
    }.get(args.artifact_type, output_stem)
    stem = stem_factory(args.company, args.role, args.suffix)
    write_json({"stem": stem, "filename": f"{stem}.{args.extension}"})
    return 0


def cmd_prepare_company_folder(args: argparse.Namespace) -> int:
    folder = company_folder_path(args.company, args.output_root)
    folder.mkdir(parents=True, exist_ok=True)
    write_json(
        {
            "company": args.company,
            "folder_name": folder.name,
            "folder_path": str(folder),
        }
    )
    return 0


def cmd_application_paths(args: argparse.Namespace) -> int:
    folder = company_folder_path(args.company, args.output_root)
    folder.mkdir(parents=True, exist_ok=True)
    payload = {
        "company": args.company,
        "role": args.role,
        "folder_name": folder.name,
        "folder_path": str(folder),
        "resume_path": str(folder / f"{output_stem(args.company, args.role, 'Tailored')}.docx"),
        "cover_letter_path": str(folder / f"{cover_letter_stem(args.company, args.role, 'Tailored')}.docx"),
        "summary_path": str(folder / f"{summary_stem(args.company, args.role)}.md"),
    }
    write_json(payload)
    return 0


def cmd_copy_docx(args: argparse.Namespace) -> int:
    source = Path(args.source)
    destination = Path(args.destination)
    if not source.exists():
        raise FileNotFoundError(f"Source DOCX not found: {source}")
    ensure_parent(destination)
    shutil.copy2(source, destination)
    write_json({"copied": True, "source": str(source), "destination": str(destination)})
    return 0


def cmd_inspect_docx(args: argparse.Namespace) -> int:
    document = load_document(args.path)
    payload = []
    for index, paragraph in enumerate(document.paragraphs):
        payload.append(
            {
                "index": index,
                "style": paragraph.style.name if paragraph.style is not None else None,
                "text": paragraph.text,
                "contains_page_break": paragraph.contains_page_break,
            }
        )
    write_json({"path": args.path, "paragraphs": payload})
    return 0


@dataclass
class Replacement:
    paragraph_index: int
    expected_text: str | None
    new_text: str
    required: bool = True


def replace_paragraph_text(paragraph: Any, new_text: str) -> None:
    runs = list(paragraph.runs)
    first_run = runs[0] if runs else None
    paragraph.clear()
    new_run = paragraph.add_run(new_text)
    if first_run is not None:
        copy_run_format(first_run, new_run)


def cmd_replace_paragraphs(args: argparse.Namespace) -> int:
    plan = read_json(Path(args.plan))
    replacements = [
        Replacement(
            paragraph_index=item["paragraph_index"],
            expected_text=item.get("expected_text"),
            new_text=item["new_text"],
            required=item.get("required", True),
        )
        for item in plan.get("replacements", [])
    ]
    document = load_document(args.path)
    results = []
    for replacement in replacements:
        if replacement.paragraph_index >= len(document.paragraphs):
            message = f"Paragraph index {replacement.paragraph_index} is out of range."
            if replacement.required:
                raise IndexError(message)
            results.append({"paragraph_index": replacement.paragraph_index, "applied": False, "reason": message})
            continue
        paragraph = document.paragraphs[replacement.paragraph_index]
        if replacement.expected_text is not None and paragraph.text != replacement.expected_text:
            message = "Expected paragraph text did not match the live document."
            if replacement.required:
                raise ValueError(
                    f"{message} index={replacement.paragraph_index!r} expected={replacement.expected_text!r} actual={paragraph.text!r}"
                )
            results.append({"paragraph_index": replacement.paragraph_index, "applied": False, "reason": message})
            continue
        old_text = paragraph.text
        replace_paragraph_text(paragraph, replacement.new_text)
        results.append(
            {
                "paragraph_index": replacement.paragraph_index,
                "applied": True,
                "old_text": old_text,
                "new_text": replacement.new_text,
            }
        )
    save_path = Path(args.output or args.path)
    ensure_parent(save_path)
    document.save(save_path)
    write_json({"saved_to": str(save_path), "results": results})
    return 0


def cmd_write_report(args: argparse.Namespace) -> int:
    payload = read_json(Path(args.input))
    lines: list[str] = []
    title = payload.get("title", "Manual Resume Tailoring Run")
    lines.append(f"# {title}")
    lines.append("")
    summary = payload.get("summary", {})
    for key in [
        "resume_found",
        "job_input_found",
        "source_copy_used",
        "total_rows",
        "eligible_rows",
        "processed_rows",
        "succeeded_rows",
        "failed_rows",
        "skipped_rows",
        "duplicate_rows",
    ]:
        if key in summary:
            lines.append(f"- {key.replace('_', ' ').title()}: {summary[key]}")
    row_results = payload.get("row_results", [])
    if row_results:
        lines.append("")
        lines.append("## Row Results")
        for row in row_results:
            company = row.get("company") or "Unknown company"
            role = row.get("role") or "Unknown role"
            result = row.get("result") or "Unknown"
            output_file = row.get("output_file")
            cover_letter_file = row.get("cover_letter_file")
            company_folder = row.get("company_folder")
            reason = row.get("reason")
            line = f"- {company} | {role} | {result}"
            if company_folder:
                line += f" | folder={company_folder}"
            if output_file:
                line += f" | {output_file}"
            if cover_letter_file:
                line += f" | {cover_letter_file}"
            if reason:
                line += f" | {reason}"
            lines.append(line)
    warnings = payload.get("warnings", [])
    if warnings:
        lines.append("")
        lines.append("## Warnings")
        for warning in warnings:
            lines.append(f"- {warning}")
    next_step = payload.get("next_step")
    if next_step:
        lines.append("")
        lines.append(f"## Next Step\n{next_step}")
    output = Path(args.output)
    ensure_parent(output)
    output.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    write_json({"written": str(output)})
    return 0


def cmd_validate_config(args: argparse.Namespace) -> int:
    config_path = Path(args.path) if args.path else ROOT / "config" / "resume_batch_config.json"
    config = read_config(config_path)
    checks: list[dict[str, Any]] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    required_top_level = [
        "workspace_name",
        "workspace_root",
        "source_of_truth",
        "paths",
        "google_drive_destinations",
        "sheet_columns",
        "status_rules",
        "priority_order",
        "output_naming",
        "folder_rules",
    ]
    for key in required_top_level:
        record(f"top_level.{key}", key in config, f"Required key `{key}` present.")

    workspace_root = Path(str(config.get("workspace_root", ROOT)))
    workspace_root_ok = workspace_root.exists() or ROOT.exists()
    workspace_root_detail = str(workspace_root if workspace_root.exists() else ROOT)
    record("workspace_root.exists", workspace_root_ok, workspace_root_detail)

    source_of_truth = config.get("source_of_truth", {})
    if isinstance(source_of_truth, dict):
        resume = source_of_truth.get("master_resume", {})
        cover_letter = source_of_truth.get("master_cover_letter", {})
        job_input = source_of_truth.get("job_input", {})
        if isinstance(resume, dict):
            resume_path = resume.get("preferred_local_docx_path")
            if resume_path:
                resolved_resume = resolve_repo_equivalent(str(resume_path))
                record(
                    "master_resume.local_exists",
                    resolved_resume is not None,
                    str(resolved_resume or resume_path),
                )
        if isinstance(cover_letter, dict):
            cover_letter_path = cover_letter.get("preferred_local_docx_path")
            if cover_letter_path:
                resolved_cover_letter = resolve_repo_equivalent(str(cover_letter_path))
                record(
                    "cover_letter.local_exists",
                    resolved_cover_letter is not None,
                    str(resolved_cover_letter or cover_letter_path),
                )
        if isinstance(job_input, dict):
            record(
                "job_input.sheet_name",
                bool(job_input.get("sheet_name")),
                str(job_input.get("sheet_name", "")),
            )

    paths = config.get("paths", {})
    if isinstance(paths, dict):
        for key, value in paths.items():
            record(f"paths.{key}", isinstance(value, str) and bool(value), str(value))

    failures = [check for check in checks if not check["ok"]]
    write_json(
        {
            "config_path": str(config_path),
            "ok": not failures,
            "checks": checks,
            "failure_count": len(failures),
        }
    )
    return 0 if not failures else 1


def cmd_doctor(args: argparse.Namespace) -> int:
    config_path = Path(args.config) if args.config else ROOT / "config" / "resume_batch_config.json"
    config = read_config(config_path)
    paths = config.get("paths", {})
    diagnostics = {
        "workspace_root": str(ROOT),
        "config_path": str(config_path),
        "python": sys.executable,
        "python_version": sys.version.split()[0],
        "commands": {
            "soffice": command_exists("soffice"),
            "pdfinfo": command_exists("pdfinfo"),
            "pdftoppm": command_exists("pdftoppm"),
        },
        "paths": {},
    }
    if isinstance(paths, dict):
        for key, raw_path in paths.items():
            path = Path(str(raw_path))
            diagnostics["paths"][key] = {"path": str(path), "exists": path.exists()}

    resume_path = (
        config.get("source_of_truth", {})
        .get("master_resume", {})
        .get("preferred_local_docx_path")
    )
    cover_letter_path = (
        config.get("source_of_truth", {})
        .get("master_cover_letter", {})
        .get("preferred_local_docx_path")
    )
    diagnostics["master_files"] = {
        "resume": {"path": str(resume_path), "exists": Path(str(resume_path)).exists() if resume_path else False},
        "cover_letter": {
            "path": str(cover_letter_path),
            "exists": Path(str(cover_letter_path)).exists() if cover_letter_path else False,
        },
    }
    write_json(diagnostics)
    return 0


def command_exists(name: str) -> bool:
    return shutil.which(name) is not None


def run_checked(
    command: list[str], *, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, text=True, capture_output=True, env=env)


def cmd_render_docx(args: argparse.Namespace) -> int:
    source = Path(args.input)
    output_dir = Path(args.output_dir)
    ensure_parent(output_dir / "placeholder")
    output_dir.mkdir(parents=True, exist_ok=True)
    if not command_exists("soffice"):
        raise RuntimeError("LibreOffice `soffice` is not installed.")
    profile_dir = Path(tempfile.mkdtemp(prefix="codex_lo_profile_"))
    env = os.environ.copy()
    env.setdefault("SAL_USE_VCLPLUGIN", "svp")
    command = [
        "soffice",
        f"-env:UserInstallation=file://{profile_dir.resolve()}",
        "--headless",
        "--nologo",
        "--nodefault",
        "--nolockcheck",
        "--norestore",
        "--convert-to",
        "pdf",
        "--outdir",
        str(output_dir.resolve()),
        str(source.resolve()),
    ]
    try:
        convert = run_checked(command, env=env)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            "DOCX rendering failed. Treat this as a formatting-validation blocker and mark the job row Error. "
            f"command={command!r} returncode={exc.returncode} stdout={exc.stdout!r} stderr={exc.stderr!r}"
        ) from exc
    pdf_path = output_dir / f"{source.stem}.pdf"
    page_count = None
    if command_exists("pdfinfo") and pdf_path.exists():
        info = run_checked(["pdfinfo", str(pdf_path.resolve())])
        for line in info.stdout.splitlines():
            if line.startswith("Pages:"):
                page_count = int(line.split(":", 1)[1].strip())
                break
    pngs = []
    if command_exists("pdftoppm") and pdf_path.exists():
        prefix = output_dir / source.stem
        run_checked(["pdftoppm", "-png", str(pdf_path.resolve()), str(prefix.resolve())])
        pngs = sorted(str(path) for path in output_dir.glob(f"{source.stem}-*.png"))
    write_json(
        {
            "input": str(source),
            "pdf": str(pdf_path),
            "page_count": page_count,
            "pngs": pngs,
            "convert_stdout": convert.stdout,
            "convert_stderr": convert.stderr,
        }
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    filename_parser = subparsers.add_parser("make-filename", help="Build a sanitized output filename.")
    filename_parser.add_argument("--company", required=True)
    filename_parser.add_argument("--role", required=True)
    filename_parser.add_argument("--suffix", required=True)
    filename_parser.add_argument("--extension", default="docx")
    filename_parser.add_argument(
        "--artifact-type",
        choices=["resume", "cover_letter", "summary"],
        default="resume",
    )
    filename_parser.set_defaults(func=cmd_make_filename)

    validate_parser = subparsers.add_parser(
        "validate-config",
        help="Validate the pinned JSON config and local source paths.",
    )
    validate_parser.add_argument("--path")
    validate_parser.set_defaults(func=cmd_validate_config)

    doctor_parser = subparsers.add_parser(
        "doctor",
        help="Report local workspace readiness for manual batch runs.",
    )
    doctor_parser.add_argument("--config")
    doctor_parser.set_defaults(func=cmd_doctor)

    company_parser = subparsers.add_parser(
        "prepare-company-folder",
        help="Create or reuse a per-company output folder.",
    )
    company_parser.add_argument("--company", required=True)
    company_parser.add_argument("--output-root")
    company_parser.set_defaults(func=cmd_prepare_company_folder)

    paths_parser = subparsers.add_parser(
        "application-paths",
        help="Create or reuse a company folder and return standardized artifact paths.",
    )
    paths_parser.add_argument("--company", required=True)
    paths_parser.add_argument("--role", required=True)
    paths_parser.add_argument("--output-root")
    paths_parser.set_defaults(func=cmd_application_paths)

    copy_parser = subparsers.add_parser("copy-docx", help="Copy a DOCX file to a new destination.")
    copy_parser.add_argument("--source", required=True)
    copy_parser.add_argument("--destination", required=True)
    copy_parser.set_defaults(func=cmd_copy_docx)

    inspect_parser = subparsers.add_parser("inspect-docx", help="Dump paragraph metadata for a DOCX file.")
    inspect_parser.add_argument("--path", required=True)
    inspect_parser.set_defaults(func=cmd_inspect_docx)

    replace_parser = subparsers.add_parser("replace-paragraphs", help="Replace exact paragraph text while preserving paragraph style.")
    replace_parser.add_argument("--path", required=True)
    replace_parser.add_argument("--plan", required=True)
    replace_parser.add_argument("--output")
    replace_parser.set_defaults(func=cmd_replace_paragraphs)

    report_parser = subparsers.add_parser("write-report", help="Write a markdown run report from JSON.")
    report_parser.add_argument("--input", required=True)
    report_parser.add_argument("--output", required=True)
    report_parser.set_defaults(func=cmd_write_report)

    render_parser = subparsers.add_parser("render-docx", help="Render a DOCX to PDF and PNGs when local tools exist.")
    render_parser.add_argument("--input", required=True)
    render_parser.add_argument("--output-dir", required=True)
    render_parser.set_defaults(func=cmd_render_docx)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:  # pragma: no cover - CLI guardrail
        json.dump({"ok": False, "error": str(exc)}, sys.stderr)
        sys.stderr.write("\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
