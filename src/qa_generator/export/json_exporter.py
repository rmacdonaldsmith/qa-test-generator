"""JSON export module - M5 in the pipeline.

Simple export of artifacts to canonical JSON files under out/<artifact_id>/
as specified in §2.5 and §3.6. Does NOT generate coverage - that's M4's responsibility.
"""

import json
from pathlib import Path
from typing import Dict, Any


class JSONExporter:
    """Exports artifacts to canonical JSON files for QA consumption."""
    
    def __init__(self, output_base_dir: str = "out"):
        """Initialize the JSON exporter.
        
        Args:
            output_base_dir: Base directory for exports (default: "out")
        """
        self.output_base_dir = output_base_dir
    
    def export_artifacts(
        self, 
        artifact_id: str,
        test_cases: Dict[str, Any],
        coverage_report: Dict[str, Any],
        validation_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Export all artifacts to JSON files under out/<artifact_id>/.
        
        Per spec §2.5: Write canonical JSON files + print one-line summary.
        
        Args:
            artifact_id: Unique identifier for the artifact set
            test_cases: Test cases from M3 following §3.3 CaseGen schema
            coverage_report: Coverage report from M4 following §3.4 schema
            validation_result: Validation result from M4 following §3.5 schema
            
        Returns:
            Export summary following §3.6 schema
        """
        # Create output directory
        output_dir = Path(self.output_base_dir) / artifact_id
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Define file paths per spec §2.5
        test_cases_path = output_dir / "test_cases.json"
        coverage_path = output_dir / "coverage.json"
        validation_path = output_dir / "validation.json"
        
        # Write JSON files
        with open(test_cases_path, 'w', encoding='utf-8') as f:
            json.dump(test_cases, f, indent=2, ensure_ascii=False)
            
        with open(coverage_path, 'w', encoding='utf-8') as f:
            json.dump(coverage_report, f, indent=2, ensure_ascii=False)
            
        with open(validation_path, 'w', encoding='utf-8') as f:
            json.dump(validation_result, f, indent=2, ensure_ascii=False)
        
        # Prepare export summary following §3.6 schema
        export_summary = {
            "files": [
                {"path": str(test_cases_path), "type": "application/json"},
                {"path": str(coverage_path), "type": "application/json"},
                {"path": str(validation_path), "type": "application/json"}
            ]
        }
        
        # Extract stats for summary line
        test_cases_count = len(test_cases.get("test_cases", []))
        coverage_pct = coverage_report.get("summary", {}).get("coverage_pct", 0)
        validation_ok = validation_result.get("ok", False)
        
        # Print one-line summary to stdout (per spec §2.5)
        summary_line = f"Exported {artifact_id}: {test_cases_count} test cases, {coverage_pct:.1f}% coverage, validation {'passed' if validation_ok else 'failed'}"
        print(summary_line)
        
        return export_summary