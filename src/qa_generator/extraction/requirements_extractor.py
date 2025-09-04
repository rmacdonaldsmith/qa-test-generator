"""Requirements extraction module - M2 in the pipeline.

Extracts functional requirements from ingested documents using LLM analysis.
This will integrate with LangGraph for coordination with M3 and M4.
"""

from qa_generator.contracts.schemas import IngestedDocument, ExtractedRequirements
from qa_generator.extraction.llm_backend import LLMBackend


class RequirementsExtractor:
    """Extracts structured requirements from ingested documents."""
    
    def __init__(self, llm_backend: LLMBackend):
        """Initialize the requirements extractor.
        
        Args:
            llm_backend: LLM backend to use for extraction (required).
        """
        self.llm_backend = llm_backend
    
    def extract_requirements(
        self, 
        ingested_doc: IngestedDocument, 
        project: str
    ) -> ExtractedRequirements:
        """Extract requirements from an ingested document.
        
        Args:
            ingested_doc: The document to extract requirements from
            project: Project name for context
            
        Returns:
            ExtractedRequirements with structured feature requirements
        """
        # Use LLM backend for extraction - proper prompt from §5.1 of spec
        prompt = f"""Analyze the following product document and extract functional requirements, acceptance criteria, and obvious edge cases. Group them by feature. Assign a confidence level per feature based on clarity and specificity.

SCHEMA:
{{"type":"object","required":["project","artifact_id","items"],"additionalProperties":false,"properties":{{"project":{{"type":"string"}},"artifact_id":{{"type":"string"}},"items":{{"type":"array","items":{{"type":"object","required":["feature","requirements","edge_cases","confidence"],"properties":{{"feature":{{"type":"string"}},"requirements":{{"type":"array","items":{{"type":"string"}}}},"edge_cases":{{"type":"array","items":{{"type":"string"}}}},"confidence":{{"type":"string","enum":["low","medium","high"]}}}}}}}}}}

DOCUMENT:
{ingested_doc.text}

Return ONLY JSON."""

        schema = {
            "type": "object",
            "required": ["project", "artifact_id", "items"],
            "additionalProperties": False,
            "properties": {
                "project": {"type": "string"},
                "artifact_id": {"type": "string"},
                "items": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["feature", "requirements", "edge_cases", "confidence"],
                        "properties": {
                            "feature": {"type": "string"},
                            "requirements": {"type": "array", "items": {"type": "string"}},
                            "edge_cases": {"type": "array", "items": {"type": "string"}},
                            "confidence": {"type": "string", "enum": ["low", "medium", "high"]}
                        }
                    }
                }
            }
        }
        
        response = self.llm_backend.generate_structured_response(prompt, schema)
        return ExtractedRequirements(**response)