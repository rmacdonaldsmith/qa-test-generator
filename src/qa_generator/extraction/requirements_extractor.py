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
        # Use LLM backend for extraction
        # TODO: Implement proper prompt from §5.1 of spec
        prompt = f"Extract requirements from: {ingested_doc.text}"
        schema = {
            "type": "object",
            "required": ["project", "artifact_id", "items"],
            "properties": {
                "project": {"type": "string"},
                "artifact_id": {"type": "string"},
                "items": {"type": "array"}
            }
        }
        
        response = self.llm_backend.generate_structured_response(prompt, schema)
        return ExtractedRequirements(**response)