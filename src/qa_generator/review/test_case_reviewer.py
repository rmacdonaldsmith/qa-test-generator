"""Test case review module - M4 in the pipeline.

LLM-powered quality reviewer that assesses generated test cases for:
- Coverage completeness (all ACs have test cases)
- Quality issues (unrealistic scenarios, missing edge cases, vague steps)
- Provides specific improvement suggestions to feed back to M3 generator
"""

from typing import Dict, List, Any
from qa_generator.contracts.schemas import IngestedDocument
from qa_generator.extraction.llm_backend import LLMBackend, LLMError


class TestCaseReviewer:
    """LLM-powered test case quality reviewer."""
    
    def __init__(self, llm_backend: LLMBackend):
        """Initialize the test case reviewer.
        
        Args:
            llm_backend: LLM backend to use for quality assessment (required).
        """
        self.llm_backend = llm_backend
    
    def review_test_cases(
        self, 
        ingested_doc: IngestedDocument, 
        test_cases: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Review test cases using LLM for quality assessment.
        
        Args:
            ingested_doc: The document containing acceptance criteria
            test_cases: Generated test cases to review
            
        Returns:
            Dictionary with review results following schema §3.5:
            - ok: boolean (false if blocking issues found)
            - findings: list of quality issues found
            - audit: suggested improvements with specific test case references
        """
        # First, perform procedural coverage check
        coverage_issues = self._check_coverage(ingested_doc, test_cases)
        
        # If coverage issues found, return immediately (blocking)
        if coverage_issues:
            return {
                "ok": False,
                "findings": coverage_issues,
                "audit": {
                    "suggested_tests": self._generate_coverage_suggestions(coverage_issues, ingested_doc)
                }
            }
        
        # Use LLM for qualitative assessment
        quality_assessment = self._llm_quality_review(ingested_doc, test_cases)
        
        return quality_assessment
    
    def _check_coverage(self, ingested_doc: IngestedDocument, test_cases: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check that all ACs have at least one test case (procedural validation)."""
        findings = []
        
        # Extract scenario IDs from test cases
        test_scenario_ids = set()
        if "test_cases" in test_cases and isinstance(test_cases["test_cases"], list):
            for test_case in test_cases["test_cases"]:
                if "scenario_id" in test_case:
                    test_scenario_ids.add(test_case["scenario_id"])
        
        # Check each AC has coverage
        for ac in ingested_doc.acceptance_criteria:
            if ac.id not in test_scenario_ids:
                findings.append({
                    "code": "COVERAGE_MISSING",
                    "severity": "error",  # Blocking issue
                    "message": f"No test cases found for acceptance criterion {ac.id}",
                    "context": {"scenario_id": ac.id}
                })
        
        return findings
    
    def _generate_coverage_suggestions(self, coverage_issues: List[Dict[str, Any]], ingested_doc: IngestedDocument) -> List[Dict[str, Any]]:
        """Generate basic test case suggestions for missing coverage."""
        suggestions = []
        
        for issue in coverage_issues:
            if issue["code"] == "COVERAGE_MISSING":
                scenario_id = issue["context"]["scenario_id"]
                
                # Find the AC text
                ac_text = None
                for ac in ingested_doc.acceptance_criteria:
                    if ac.id == scenario_id:
                        ac_text = ac.text
                        break
                
                if ac_text:
                    suggestions.append({
                        "scenario_id": scenario_id,
                        "expected_outcome": "success",
                        "steps": [
                            f"Perform action for: {ac_text[:50]}...",
                            "Verify expected result"
                        ],
                        "data": {},
                        "tags": ["suggested"]
                    })
        
        return suggestions
    
    def _llm_quality_review(self, ingested_doc: IngestedDocument, test_cases: Dict[str, Any]) -> Dict[str, Any]:
        """Use LLM to perform qualitative assessment of test cases."""
        # Build context for LLM
        ac_context = "\n".join([f"{ac.id}: {ac.text}" for ac in ingested_doc.acceptance_criteria])
        test_cases_text = str(test_cases)
        
        schema_json = '{"type":"object","required":["ok","findings","audit"],"additionalProperties":false,"properties":{"ok":{"type":"boolean"},"findings":{"type":"array","items":{"type":"object","required":["code","severity","message"],"additionalProperties":false,"properties":{"code":{"type":"string"},"severity":{"type":"string","enum":["warning","info"]},"message":{"type":"string"},"context":{"type":"object"}}}},"audit":{"type":"object","required":["suggested_tests"],"additionalProperties":false,"properties":{"suggested_tests":{"type":"array","items":{"type":"object","required":["scenario_id","expected_outcome","steps"],"additionalProperties":false,"properties":{"scenario_id":{"type":"string"},"expected_outcome":{"type":"string","enum":["success","error"]},"steps":{"type":"array","items":{"type":"string"}},"data":{"type":"object"},"tags":{"type":"array","items":{"type":"string"}}}}}}}}}'
        
        prompt = f"""Review these generated test cases for quality issues and provide specific improvement suggestions.

ACCEPTANCE CRITERIA:
{ac_context}

GENERATED TEST CASES:
{test_cases_text}

Assess for these quality issues:
1. Unrealistic scenarios that wouldn't occur in practice
2. Missing edge cases for the acceptance criteria
3. Vague or unexecutable test steps
4. Poor polarity coverage (missing success/error cases)

SCHEMA:
{schema_json}

**CONSTRAINTS:**
1) Return ok=true unless there are critical blocking issues
2) Findings should be warnings/info only (not errors - coverage errors handled separately)  
3) Focus on specific, actionable improvement suggestions
4) Reference specific test cases when making suggestions
5) Output ONLY JSON - no prose, no markdown

Return ONLY JSON matching the schema."""

        schema = {
            "type": "object",
            "required": ["ok", "findings", "audit"],
            "additionalProperties": False,
            "properties": {
                "ok": {"type": "boolean"},
                "findings": {
                    "type": "array",
                    "items": {
                        "type": "object", 
                        "required": ["code", "severity", "message"],
                        "additionalProperties": False,
                        "properties": {
                            "code": {"type": "string"},
                            "severity": {"type": "string", "enum": ["warning", "info"]},
                            "message": {"type": "string"},
                            "context": {"type": "object"}
                        }
                    }
                },
                "audit": {
                    "type": "object",
                    "required": ["suggested_tests"],
                    "additionalProperties": False,
                    "properties": {
                        "suggested_tests": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["scenario_id", "expected_outcome", "steps"],
                                "additionalProperties": False,
                                "properties": {
                                    "scenario_id": {"type": "string"},
                                    "expected_outcome": {"type": "string", "enum": ["success", "error"]},
                                    "steps": {"type": "array", "items": {"type": "string"}},
                                    "data": {"type": "object"},
                                    "tags": {"type": "array", "items": {"type": "string"}}
                                }
                            }
                        }
                    }
                }
            }
        }
        
        return self.llm_backend.generate_structured_response(prompt, schema)