import json
import tempfile
import unittest
from pathlib import Path

import scripts.resume_batch_helpers as helpers


class ResumeBatchHelpersTest(unittest.TestCase):
    def test_sanitize_piece(self) -> None:
        self.assertEqual(helpers.sanitize_piece("Fast Enterprises"), "Fast_Enterprises")
        self.assertEqual(helpers.sanitize_piece(""), "Unknown")

    def test_filename_stems(self) -> None:
        self.assertEqual(
            helpers.output_stem("MSCI", "Private Assets Product Intern", "Tailored"),
            "EricFaragResume_MSCI_Private_Assets_Product_Intern_Tailored",
        )
        self.assertEqual(
            helpers.cover_letter_stem("MSCI", "Private Assets Product Intern", "Tailored"),
            "EricFaragCoverLetter_MSCI_Private_Assets_Product_Intern_Tailored",
        )
        self.assertEqual(
            helpers.summary_stem("MSCI", "Private Assets Product Intern"),
            "EricFaragApplication_MSCI_Private_Assets_Product_Intern_Summary",
        )

    def test_company_folder_path_uses_sanitized_company(self) -> None:
        folder = helpers.company_folder_path("Fast Enterprises", "/tmp/resume-output")
        self.assertEqual(str(folder), "/tmp/resume-output/Fast_Enterprises")

    def test_validate_config_reads_existing_repo_config(self) -> None:
        config = helpers.read_config()
        self.assertEqual(config["workspace_name"], "Resumes")
        self.assertIn("source_of_truth", config)

    def test_resolve_repo_equivalent_maps_local_absolute_paths_back_to_repo(self) -> None:
        resolved = helpers.resolve_repo_equivalent(
            "/Users/eric/Documents/New project/Resumes/source/EricFaragResume.docx"
        )
        self.assertIsNotNone(resolved)
        self.assertEqual(resolved, helpers.ROOT / "source" / "EricFaragResume.docx")

    def test_write_report_emits_expected_sections(self) -> None:
        payload = {
            "title": "Run Summary",
            "summary": {
                "resume_found": "Yes",
                "job_input_found": "Yes",
                "source_copy_used": "Local DOCX",
                "total_rows": 2,
            },
            "row_results": [
                {
                    "company": "MSCI",
                    "role": "Private Assets Product Intern",
                    "result": "Done",
                    "company_folder": "/tmp/MSCI",
                    "output_file": "resume.docx",
                    "cover_letter_file": "cover.docx",
                }
            ],
            "warnings": ["Drive upload blocked"],
            "next_step": "Open the DOCX files for a visual check.",
        }
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.json"
            output_path = Path(tmpdir) / "report.md"
            input_path.write_text(json.dumps(payload), encoding="utf-8")

            class Args:
                input = str(input_path)
                output = str(output_path)

            result = helpers.cmd_write_report(Args())
            self.assertEqual(result, 0)
            content = output_path.read_text(encoding="utf-8")
            self.assertIn("# Run Summary", content)
            self.assertIn("## Row Results", content)
            self.assertIn("MSCI | Private Assets Product Intern | Done", content)
            self.assertIn("## Warnings", content)
            self.assertIn("## Next Step", content)


if __name__ == "__main__":
    unittest.main()
