"""Document ingestion module."""

from pathlib import Path
from typing import List
import re

from qa_generator.contracts.schemas import (
    IngestedDocument,
    Section,
    AcceptanceCriterion,
    DocumentStats,
)


class DocumentIngester:
    """Ingests documents and parses them into structured format."""

    def ingest_file(self, file_path: Path, doc_id: str, project: str) -> IngestedDocument:
        """Ingest a markdown file and parse it into an IngestedDocument.
        
        Args:
            file_path: Path to the markdown file
            doc_id: Document identifier
            project: Project name
            
        Returns:
            IngestedDocument with parsed content
        """
        # Read file content
        content = file_path.read_text(encoding='utf-8')
        
        # Extract title (first H1 heading)
        title_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        title = title_match.group(1).strip() if title_match else "Untitled"
        
        # Parse acceptance criteria
        acceptance_criteria = self._parse_acceptance_criteria(content)
        
        # Create sections (minimal implementation)
        sections = [
            Section(id="S-AC", heading="Acceptance Criteria", body="")
        ]
        
        # Calculate basic stats
        stats = DocumentStats(
            tokens=len(content.split()),
            sections=len(sections)
        )
        
        return IngestedDocument(
            doc_id=doc_id,
            title=title,
            revision="mock-revision",
            text=content,
            sections=sections,
            acceptance_criteria=acceptance_criteria,
            stats=stats,
        )
    
    def _parse_acceptance_criteria(self, content: str) -> List[AcceptanceCriterion]:
        """Parse acceptance criteria from document content.
        
        Args:
            content: Raw document content
            
        Returns:
            List of parsed acceptance criteria
            
        Raises:
            ValueError: If AC section is missing, malformed, empty, or has duplicate IDs
        """
        # Check if Acceptance Criteria section exists
        if not re.search(r'^##?\s+Acceptance\s+Criteria\s*$', content, re.MULTILINE | re.IGNORECASE):
            raise ValueError("Acceptance Criteria section not found in document")
        
        criteria = []
        seen_ids = set()
        
        # Look for lines with AC-XXX: pattern
        ac_pattern = r'^- (AC-\d{3}): (.+)$'
        
        # Find all lines in AC section for validation
        ac_section_match = re.search(
            r'^##?\s+Acceptance\s+Criteria\s*$(.+?)(?=^##?\s+\w+|\Z)', 
            content, 
            re.MULTILINE | re.IGNORECASE | re.DOTALL
        )
        
        if ac_section_match:
            ac_section_content = ac_section_match.group(1)
            
            # Check for malformed lines (lines that look like they should be ACs but aren't)
            lines = [line.strip() for line in ac_section_content.split('\n') if line.strip()]
            bullet_lines = [line for line in lines if line.startswith('-')]
            
            if bullet_lines:
                for line in bullet_lines:
                    if not re.match(ac_pattern, line):
                        raise ValueError(f"Malformed acceptance criteria: '{line}' does not match AC-XXX: format")
            
            # Parse valid AC items
            for match in re.finditer(ac_pattern, ac_section_content, re.MULTILINE):
                ac_id = match.group(1)
                ac_text = match.group(2).strip()
                
                # Check for duplicate IDs
                if ac_id in seen_ids:
                    raise ValueError(f"Duplicate AC ID found: {ac_id}")
                seen_ids.add(ac_id)
                
                criteria.append(AcceptanceCriterion(id=ac_id, text=ac_text))
        
        # Check if section exists but is empty
        if len(criteria) == 0:
            raise ValueError("No acceptance criteria found in Acceptance Criteria section")
        
        return criteria