"""Tests for JSON export module - M5 in the pipeline."""

import json
import pytest
import tempfile
import shutil
from pathlib import Path
from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.export.json_exporter import JSONExporter


class TestJSONExporter:
    """Test suite for JSONExporter class."""

    def test_can_export_complete_artifact_set(self):
        """Test the simplest case: export complete set of artifacts to JSON files."""
        # Arrange - Create temporary directory for testing
        with tempfile.TemporaryDirectory() as temp_dir:
            exporter = JSONExporter(output_base_dir=temp_dir)
            artifact_id = "test-artifact-001"
            
            # Sample test cases following §3.3 schema
            test_cases = {
                "test_cases": [
                    {
                        "scenario_id": "AC-001",
                        "expected_outcome": "success",
                        "steps": ["Open form", "Enter data", "Submit", "Expect success"],
                        "data": {"field": "value"},
                        "tags": ["happy-path"]
                    }
                ]
            }
            
            # Sample coverage report following §3.4 schema
            coverage_report = {
                "summary": {
                    "total_acs": 1,
                    "covered": 1,
                    "coverage_pct": 100.0,
                    "needs_polarity_count": 0,
                    "total_cases_visible": 1,
                    "invalid_case_count": 0
                },
                "per_ac": [
                    {"scenario_id": "AC-001", "case_count": 1, "has_success": True, "has_error": False, "status": "needs_polarity"}
                ],
                "needs_polarity": ["AC-001"],
                "uncovered": []
            }
            
            # Sample validation result following §3.5 schema
            validation_result = {
                "ok": True,
                "findings": [],
                "audit": {
                    "suggested_tests": []
                }
            }
            
            # Act
            result = exporter.export_artifacts(artifact_id, test_cases, coverage_report, validation_result)
            
            # Assert - Check export summary follows §3.6 schema
            assert isinstance(result, dict)
            assert "files" in result
            assert len(result["files"]) == 3
            
            # Check file paths and types
            file_paths = [f["path"] for f in result["files"]]
            file_types = [f["type"] for f in result["files"]]
            
            assert all("application/json" == ft for ft in file_types)
            assert any("test_cases.json" in fp for fp in file_paths)
            assert any("coverage.json" in fp for fp in file_paths)
            assert any("validation.json" in fp for fp in file_paths)
            
            # Check actual files were created
            output_dir = Path(temp_dir) / artifact_id
            assert (output_dir / "test_cases.json").exists()
            assert (output_dir / "coverage.json").exists()
            assert (output_dir / "validation.json").exists()
            
            # Verify file contents
            with open(output_dir / "test_cases.json", 'r') as f:
                exported_test_cases = json.load(f)
                assert exported_test_cases == test_cases
            
            with open(output_dir / "coverage.json", 'r') as f:
                exported_coverage = json.load(f)
                assert exported_coverage == coverage_report
            
            with open(output_dir / "validation.json", 'r') as f:
                exported_validation = json.load(f)
                assert exported_validation == validation_result

    def test_creates_output_directory_structure(self):
        """Test that exporter creates proper directory structure."""
        with tempfile.TemporaryDirectory() as temp_dir:
            exporter = JSONExporter(output_base_dir=temp_dir)
            artifact_id = "nested/artifact/id"
            
            minimal_artifacts = {
                "test_cases": {"test_cases": []},
                "coverage": {"summary": {"total_acs": 0, "covered": 0, "coverage_pct": 0}},
                "validation": {"ok": True, "findings": []}
            }
            
            # Act
            exporter.export_artifacts(
                artifact_id, 
                minimal_artifacts["test_cases"],
                minimal_artifacts["coverage"], 
                minimal_artifacts["validation"]
            )
            
            # Assert - Directory structure created
            expected_dir = Path(temp_dir) / artifact_id
            assert expected_dir.exists()
            assert expected_dir.is_dir()

    def test_export_summary_follows_spec_schema(self):
        """Test that export summary follows §3.6 schema exactly."""
        with tempfile.TemporaryDirectory() as temp_dir:
            exporter = JSONExporter(output_base_dir=temp_dir)
            
            test_cases = {"test_cases": []}
            coverage = {"summary": {"coverage_pct": 0}}
            validation = {"ok": True}
            
            # Act
            result = exporter.export_artifacts("schema-test", test_cases, coverage, validation)
            
            # Assert - Should follow §3.6 schema exactly
            assert "files" in result
            assert len(result["files"]) == 3
            
            # Each file entry should have path and type
            for file_entry in result["files"]:
                assert "path" in file_entry
                assert "type" in file_entry
                assert file_entry["type"] == "application/json"
            
            # Should only have files field per §3.6 spec
            expected_keys = {"files"}
            assert set(result.keys()) == expected_keys

    def test_handles_empty_test_cases(self):
        """Test exporter handles empty test cases gracefully."""
        with tempfile.TemporaryDirectory() as temp_dir:
            exporter = JSONExporter(output_base_dir=temp_dir)
            
            empty_test_cases = {"test_cases": []}
            empty_coverage = {
                "summary": {"total_acs": 0, "covered": 0, "coverage_pct": 0, "needs_polarity_count": 0, "total_cases_visible": 0, "invalid_case_count": 0},
                "per_ac": [],
                "needs_polarity": [],
                "uncovered": []
            }
            empty_validation = {"ok": True, "findings": [], "audit": {"suggested_tests": []}}
            
            # Act - Should not crash
            result = exporter.export_artifacts("empty-test", empty_test_cases, empty_coverage, empty_validation)
            
            # Assert - Export summary follows §3.6 schema
            assert "files" in result
            assert len(result["files"]) == 3
            
            # Check that files exist
            output_dir = Path(temp_dir) / "empty-test"
            assert (output_dir / "test_cases.json").exists()
            assert (output_dir / "coverage.json").exists()
            assert (output_dir / "validation.json").exists()

    def test_prints_one_line_summary_to_stdout(self, capsys):
        """Test that exporter prints one-line summary to stdout as required by spec."""
        with tempfile.TemporaryDirectory() as temp_dir:
            exporter = JSONExporter(output_base_dir=temp_dir)
            
            test_cases = {"test_cases": [{"scenario_id": "AC-001", "expected_outcome": "success", "steps": ["test"], "data": {}, "tags": []}]}
            coverage = {"summary": {"coverage_pct": 85.5}}
            validation = {"ok": True}
            
            # Act
            exporter.export_artifacts("summary-test", test_cases, coverage, validation)
            
            # Capture stdout
            captured = capsys.readouterr()
            
            # Assert
            assert "summary-test" in captured.out
            assert "1 test cases" in captured.out
            assert "85.5% coverage" in captured.out
            assert "validation passed" in captured.out

    def test_uses_custom_output_base_directory(self):
        """Test that exporter respects custom output base directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            custom_base = str(Path(temp_dir) / "custom_export_dir")
            exporter = JSONExporter(output_base_dir=custom_base)
            
            minimal_artifacts = {
                "test_cases": {"test_cases": []},
                "coverage": {"summary": {"coverage_pct": 0}},
                "validation": {"ok": True}
            }
            
            # Act
            exporter.export_artifacts(
                "custom-test", 
                minimal_artifacts["test_cases"],
                minimal_artifacts["coverage"], 
                minimal_artifacts["validation"]
            )
            
            # Assert - Files created in custom directory
            expected_path = Path(custom_base) / "custom-test" / "test_cases.json"
            assert expected_path.exists()