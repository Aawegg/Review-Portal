#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
LLM Review Parser
Parses LLM review documents and extracts sections for side-by-side comparison
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
import json
import re

def parse_text_review(content: str) -> Dict[str, str]:
    """
    Parse a text-based LLM review into sections.
    Handles multiple formats including Terminal Bench review format.
    """
    sections = {}
    
    # Terminal Bench review format patterns (A) PROMPT, B) TESTS, etc.)
    tb_patterns = [
        (r'(?i)[A-Z]\)\s*PROMPT', 'task_yaml'),
        (r'(?i)[A-Z]\)\s*TESTS?', 'tests'),
        (r'(?i)[A-Z]\)\s*SLUG', 'overall'),
        (r'(?i)[A-Z]\)\s*DOCKERFILE', 'dockerfile'),
        (r'(?i)[A-Z]\)\s*RUN-?TESTS', 'run_tests'),
        (r'(?i)[A-Z]\)\s*SOLUTION', 'solution_sh'),
        (r'(?i)[A-Z]\)\s*DOCKER-?COMPOSE', 'docker_compose'),
        (r'(?i)[A-Z]\)\s*SFT', 'overall'),
        (r'(?i)[A-Z]\)\s*FORCED', 'overall'),
    ]
    
    # Standard section patterns
    standard_patterns = [
        (r'(?i)task\.yaml.*?review', 'task_yaml'),
        (r'(?i)solution\.sh.*?review', 'solution_sh'),
        (r'(?i)dockerfile.*?review', 'dockerfile'),
        (r'(?i)docker-compose.*?review', 'docker_compose'),
        (r'(?i)test.*?review', 'tests'),
        (r'(?i)overall.*?assessment', 'overall'),
        (r'(?i)recommendation', 'overall'),
        (r'(?i)security.*?analysis', 'overall'),
        (r'(?i)code.*?quality', 'overall'),
    ]
    
    # Combine all patterns
    all_patterns = tb_patterns + standard_patterns
    
    # Try to split by section markers
    lines = content.split('\n')
    current_section = None
    current_content = []
    
    for line in lines:
        line_lower = line.lower().strip()
        
        # Check if this is a section header
        is_header = False
        for pattern, section_key in all_patterns:
            if re.search(pattern, line):
                # Save previous section
                if current_section and current_content:
                    # Merge content if section already exists
                    existing = sections.get(current_section, '')
                    new_content = '\n'.join(current_content).strip()
                    if existing:
                        sections[current_section] = existing + '\n\n' + new_content
                    else:
                        sections[current_section] = new_content
                
                current_section = section_key
                current_content = []
                is_header = True
                break
        
        if not is_header and current_section:
            current_content.append(line)
    
    # Save last section
    if current_section and current_content:
        existing = sections.get(current_section, '')
        new_content = '\n'.join(current_content).strip()
        if existing:
            sections[current_section] = existing + '\n\n' + new_content
        else:
            sections[current_section] = new_content
    
    # If no sections found, treat entire content as overall review
    if not sections:
        sections['overall'] = content
    
    return sections

def parse_json_review(content: str) -> Dict[str, str]:
    """Parse JSON-formatted LLM review."""
    try:
        data = json.loads(content)
        
        # If it's already in the right format
        if isinstance(data, dict) and all(isinstance(v, str) for v in data.values()):
            return data
        
        # Try to extract sections from nested structure
        sections = {}
        
        def extract_text(obj, prefix=''):
            if isinstance(obj, str):
                return obj
            elif isinstance(obj, dict):
                text = []
                for k, v in obj.items():
                    if isinstance(v, str):
                        text.append(f"**{k}**: {v}")
                    elif isinstance(v, (list, dict)):
                        text.append(f"**{k}**:\n{extract_text(v)}")
                return '\n'.join(text)
            elif isinstance(obj, list):
                return '\n'.join(str(item) for item in obj)
            return str(obj)
        
        for key, value in data.items():
            sections[key] = extract_text(value)
        
        return sections
    
    except json.JSONDecodeError:
        return {}

def parse_markdown_review(content: str) -> Dict[str, str]:
    """Parse Markdown-formatted LLM review."""
    sections = {}
    current_section = None
    current_content = []
    
    lines = content.split('\n')
    
    for line in lines:
        # Check for markdown headers (# ## ###)
        if line.strip().startswith('#'):
            # Save previous section
            if current_section and current_content:
                sections[current_section] = '\n'.join(current_content).strip()
            
            # Extract section name (remove # and clean up)
            section_name = line.strip('#').strip().lower()
            section_name = re.sub(r'[^\w\s-]', '', section_name)
            section_name = re.sub(r'[-\s]+', '_', section_name)
            
            current_section = section_name
            current_content = []
        elif current_section:
            current_content.append(line)
    
    # Save last section
    if current_section and current_content:
        sections[current_section] = '\n'.join(current_content).strip()
    
    return sections

def parse_csv_review(file_path: Path) -> Dict[str, str]:
    """Parse CSV file (typically from Google Sheets export)"""
    try:
        import csv
        sections = {}
        
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            reader = csv.reader(f)
            rows = list(reader)
            
            if not rows:
                return {}
            
            # Combine all CSV rows into plain text for parsing
            # This handles the Terminal Bench review format better
            full_text = '\n'.join([','.join(row) for row in rows if row])
            
            # Use text parser which handles the A) PROMPT, B) TESTS format
            return parse_text_review(full_text)
            
    except:
        return {}

def parse_docx_review(file_path: Path) -> Dict[str, str]:
    """Parse DOCX file using python-docx if available, otherwise treat as binary text"""
    try:
        # Try using python-docx
        from docx import Document
        doc = Document(file_path)
        full_text = '\n'.join([para.text for para in doc.paragraphs])
        return parse_text_review(full_text)
    except ImportError:
        # python-docx not available, try basic text extraction
        try:
            # DOCX is a zip file, extract text from word/document.xml
            import zipfile
            with zipfile.ZipFile(file_path) as docx:
                xml_content = docx.read('word/document.xml').decode('utf-8', errors='ignore')
                # Simple XML text extraction (not perfect but works)
                import re
                text = re.sub(r'<[^>]+>', '\n', xml_content)
                return parse_text_review(text)
        except:
            return {}
    except:
        return {}

def parse_llm_review_file(file_path: Path) -> Dict[str, str]:
    """
    Parse an LLM review file and extract sections.
    Supports: .txt, .md, .json, .docx, .csv
    """
    # Try different parsers based on file extension
    suffix = file_path.suffix.lower()
    
    # Handle CSV (from Google Sheets)
    if suffix == '.csv':
        sections = parse_csv_review(file_path)
        if sections:
            return sections
    
    if suffix == '.docx':
        sections = parse_docx_review(file_path)
        if sections:
            return sections
    
    try:
        content = file_path.read_text(encoding='utf-8', errors='ignore')
    except:
        return {}
    
    if suffix == '.json':
        sections = parse_json_review(content)
        if sections:
            return sections
    
    if suffix in ['.md', '.markdown']:
        sections = parse_markdown_review(content)
        if sections:
            return sections
    
    # Fall back to text parsing
    return parse_text_review(content)

def create_review_sections_mapping() -> Dict[str, Dict[str, str]]:
    """
    Create a mapping of file types to their review sections.
    Returns a template that can be filled with LLM reviews.
    """
    return {
        'task_yaml': {
            'title': 'task.yaml Review',
            'file': 'task.yaml',
            'description': 'Configuration and metadata review',
            'review': ''
        },
        'solution_sh': {
            'title': 'solution.sh Review',
            'file': 'solution.sh',
            'description': 'Solution implementation review',
            'review': ''
        },
        'dockerfile': {
            'title': 'Dockerfile Review',
            'file': 'Dockerfile',
            'description': 'Docker configuration review',
            'review': ''
        },
        'docker_compose': {
            'title': 'docker-compose.yaml Review',
            'file': 'docker-compose.yaml',
            'description': 'Docker Compose setup review',
            'review': ''
        },
        'run_tests': {
            'title': 'run-tests.sh Review',
            'file': 'run-tests.sh',
            'description': 'Test execution script review',
            'review': ''
        },
        'tests': {
            'title': 'Tests Review',
            'file': 'tests/test_outputs.py',
            'description': 'Test cases review',
            'review': ''
        },
        'overall': {
            'title': 'Overall Assessment',
            'file': None,
            'description': 'General task evaluation',
            'review': ''
        }
    }

def extract_review_from_url(url: str) -> Optional[str]:
    """
    Download and extract review content from a URL.
    Supports Google Drive, Dropbox, direct links.
    """
    # This would require network access
    # For now, return None - implement when needed
    return None

def merge_review_sections(template: Dict[str, Dict], parsed_sections: Dict[str, str]) -> Dict[str, Dict]:
    """
    Merge parsed review sections into the template.
    Tries to intelligently match section names.
    """
    result = template.copy()
    
    # Direct matches
    for key in result.keys():
        if key in parsed_sections:
            result[key]['review'] = parsed_sections[key]
    
    # Fuzzy matching for common variations
    mapping = {
        'task_yaml': ['task.yaml', 'task_yaml', 'task', 'configuration', 'config'],
        'solution_sh': ['solution.sh', 'solution_sh', 'solution', 'implementation'],
        'dockerfile': ['dockerfile', 'docker', 'docker_file'],
        'docker_compose': ['docker-compose', 'docker_compose', 'compose'],
        'run_tests': ['run-tests', 'run_tests', 'test_script'],
        'tests': ['tests', 'test_cases', 'testing', 'test_outputs'],
        'overall': ['overall', 'summary', 'conclusion', 'recommendations', 'assessment']
    }
    
    for template_key, variations in mapping.items():
        for parsed_key in parsed_sections.keys():
            parsed_key_clean = parsed_key.lower().replace('-', '_')
            if any(var in parsed_key_clean for var in variations):
                if not result[template_key]['review']:
                    result[template_key]['review'] = parsed_sections[parsed_key]
                    break
    
    return result

# Example usage and testing
if __name__ == "__main__":
    # Test with sample text
    sample_review = """
    # Task.yaml Review
    
    The task.yaml configuration is well-structured.
    - Clear task description
    - Appropriate difficulty level
    - All required fields present
    
    # Solution.sh Review
    
    The solution implementation is correct.
    - Good error handling
    - Follows best practices
    - Efficient approach
    
    # Overall Assessment
    
    This task meets all requirements and is ready for production.
    """
    
    sections = parse_markdown_review(sample_review)
    template = create_review_sections_mapping()
    merged = merge_review_sections(template, sections)
    
    print("Parsed sections:")
    for key, data in merged.items():
        if data['review']:
            print(f"\n{data['title']}:")
            print(data['review'][:100] + "...")

