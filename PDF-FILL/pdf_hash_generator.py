"""
PDF Hash Generator
Generates unique, consistent hash for PDF documents based on structure.
"""

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Any


def get_pdf_structure_signature(json_fields: Dict[str, Any]) -> str:
    """
    Create a deterministic string representation of PDF field structure.
    
    Args:
        json_fields: Parsed JSON from PDF field extraction
        
    Returns:
        Normalized string representation of field structure
    """
    field_signatures = []
    
    if 'pages' in json_fields:
        for page in json_fields['pages']:
            if 'fields' in page:
                for field in page['fields']:
                    # Extract key field attributes
                    field_name = field.get('key') or field.get('child') or field.get('field_label', '')
                    field_type = field.get('type', 'unknown')
                    
                    # Create normalized signature
                    signature = f"{field_name}:{field_type}"
                    field_signatures.append(signature)
    
    # Sort for consistency
    field_signatures.sort()
    
    # Create deterministic string
    return '|'.join(field_signatures)


def generate_pdf_hash(pdf_path: str, json_path: str) -> str:
    """
    Generate unique hash for PDF based on structure.
    
    Args:
        pdf_path: Path to PDF file
        json_path: Path to extracted fields JSON
        
    Returns:
        SHA-256 hash string
    """
    # Load JSON fields
    with open(json_path, 'r', encoding='utf-8') as f:
        json_fields = json.load(f)
    
    # Get PDF metadata
    pdf_name = Path(pdf_path).name
    field_count = 0
    
    if 'pages' in json_fields:
        for page in json_fields['pages']:
            if 'fields' in page:
                field_count += len(page['fields'])
    
    # Create structure signature
    structure_sig = get_pdf_structure_signature(json_fields)
    
    # Combine components for hash
    hash_input = f"{pdf_name}|{field_count}|{structure_sig}"
    
    # Generate SHA-256 hash
    hash_obj = hashlib.sha256(hash_input.encode('utf-8'))
    hash_hex = hash_obj.hexdigest()
    
    return hash_hex


def generate_pdf_hash_from_fields(pdf_name: str, fields: List[Dict[str, Any]]) -> str:
    """
    Generate hash directly from field list (alternative method).
    
    Args:
        pdf_name: Name of PDF file
        fields: List of field dictionaries
        
    Returns:
        SHA-256 hash string
    """
    field_signatures = []
    
    for field in fields:
        field_name = field.get('key') or field.get('child') or field.get('field_label', '')
        field_type = field.get('type', 'unknown')
        signature = f"{field_name}:{field_type}"
        field_signatures.append(signature)
    
    field_signatures.sort()
    structure_sig = '|'.join(field_signatures)
    
    hash_input = f"{pdf_name}|{len(fields)}|{structure_sig}"
    hash_obj = hashlib.sha256(hash_input.encode('utf-8'))
    
    return hash_obj.hexdigest()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python pdf_hash_generator.py <pdf_path> <json_path>")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    json_path = sys.argv[2]
    
    hash_value = generate_pdf_hash(pdf_path, json_path)
    print(f"PDF Hash: {hash_value}")
