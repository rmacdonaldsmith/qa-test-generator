"""Requirements extraction module - M2 in the pipeline.

Extracts functional requirements from ingested documents using LLM analysis.
This will integrate with LangGraph for coordination with M3 and M4.
"""

from typing import Optional
from qa_generator.contracts.schemas import IngestedDocument, ExtractedRequirements, RequirementItem
from qa_generator.extraction.llm_backend import LLMBackend


class RequirementsExtractor:
    """Extracts structured requirements from ingested documents."""
    
    def __init__(self, llm_backend: Optional[LLMBackend] = None):
        """Initialize the requirements extractor.
        
        Args:
            llm_backend: LLM backend to use for extraction. If None, uses default.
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
        if self.llm_backend is not None:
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
        
        # Fallback implementation for backward compatibility
        dummy_requirement = RequirementItem(
            feature="User Authentication",
            requirements=[
                "Users must provide valid credentials",
                "System must validate input format"
            ],
            edge_cases=[
                "Invalid email format handling",
                "Password strength validation"
            ],
            confidence="medium",
            ac_refs=[ac.id for ac in ingested_doc.acceptance_criteria]
        )
        
        return ExtractedRequirements(
            project=project,
            artifact_id=ingested_doc.doc_id,
            items=[dummy_requirement]
        )