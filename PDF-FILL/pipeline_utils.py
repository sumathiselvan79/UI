"""
Pipeline Utility Functions
Helper functions for the integrated CIDC → CIDC-8 pipeline
"""

import os
import sys
import json
import yaml
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional


def load_pipeline_config(config_path: str = "pipeline_config.yaml") -> Dict[str, Any]:
    """
    Load the unified pipeline configuration.
    
    Args:
        config_path: Path to the pipeline configuration YAML file
        
    Returns:
        Dictionary containing configuration settings
    """
    if not Path(config_path).exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    return config


def setup_output_directory(base_dir: str = "output") -> Path:
    """
    Create a timestamped output directory for pipeline results.
    
    Args:
        base_dir: Base directory for outputs
        
    Returns:
        Path object for the created output directory
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(base_dir) / f"run_{timestamp}"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"[Info] Output directory created: {output_dir}")
    return output_dir


def validate_dependencies(config: Dict[str, Any]) -> bool:
    """
    Validate that all required repositories and files exist.
    
    Args:
        config: Pipeline configuration dictionary
        
    Returns:
        True if all dependencies are valid, False otherwise
    """
    errors = []
    
    # Check CIDC repository
    cidc_path = Path(config['paths']['cidc_repo'])
    if not cidc_path.exists():
        errors.append(f"CIDC repository not found: {cidc_path}")
    else:
        # Check required CIDC files
        required_cidc_files = [
            cidc_path / "extract_pdf_fields.py",
            cidc_path / "visualize_fields.py"
        ]
        for file in required_cidc_files:
            if not file.exists():
                errors.append(f"Required CIDC file not found: {file}")
    
    # Check CIDC-8 repository
    cidc8_path = Path(config['paths']['cidc8_repo'])
    if not cidc8_path.exists():
        errors.append(f"CIDC-8 repository not found: {cidc8_path}")
    else:
        # Check required CIDC-8 files
        required_cidc8_files = [
            cidc8_path / "domain_rag_pipeline.py",
            cidc8_path / "utils.py",
            cidc8_path / "config.yaml"
        ]
        for file in required_cidc8_files:
            if not file.exists():
                errors.append(f"Required CIDC-8 file not found: {file}")
    
    if errors:
        print("[Error] Dependency validation failed:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    print("[Info] All dependencies validated successfully")
    return True


def auto_map_field(pdf_field_name: str, person_data: Dict[str, Any]) -> Optional[str]:
    """
    Automatically map PDF field names to Neo4j person properties using fuzzy matching.
    
    Args:
        pdf_field_name: Name of the PDF field
        person_data: Dictionary of person properties from Neo4j
        
    Returns:
        Matched value or None
    """
    if not pdf_field_name or not person_data:
        return None
    
    # Normalize field name
    normalized_field = pdf_field_name.lower().replace('_', '').replace(' ', '').replace('-', '')
    
    # Try exact match first
    for key, value in person_data.items():
        normalized_key = key.lower().replace('_', '').replace(' ', '').replace('-', '')
        if normalized_field == normalized_key:
            return value
    
    # Define common field patterns for intelligent matching
    field_patterns = {
        'name': ['name', 'fullname', 'personname', 'patientname'],
        'email': ['email', 'mailid', 'emailaddress', 'mail'],
        'phone': ['phone', 'phoneno', 'phonenumber', 'telephone', 'tel', 'mobile'],
        'address': ['address', 'street', 'addr', 'streetaddress'],
        'city': ['city', 'town'],
        'state': ['state', 'province', 'st'],
        'zip': ['zip', 'zipcode', 'postalcode', 'postal', 'pincode'],
        'dob': ['dob', 'dateofbirth', 'birthdate', 'birthday'],
        'gender': ['gender', 'sex'],
        'insurance': ['insurance', 'insuranceno', 'insurancenumber']
    }
    
    # Try pattern matching
    for pattern_key, patterns in field_patterns.items():
        if any(pattern in normalized_field for pattern in patterns):
            # Find matching key in person_data
            for key, value in person_data.items():
                normalized_data_key = key.lower().replace('_', '').replace(' ', '').replace('-', '')
                if pattern_key in normalized_data_key or any(p in normalized_data_key for p in patterns):
                    return value
    
    return None


def map_person_data_to_json(
    original_json: Dict[str, Any],
    person_data: Dict[str, Any],
    field_mapping: Dict[str, str]
) -> Dict[str, Any]:
    """
    Map extracted person data back to the original JSON structure.
    
    Args:
        original_json: Original JSON from PDF extraction
        person_data: Person data extracted from Neo4j
        field_mapping: Mapping of field names to person properties
        
    Returns:
        Enriched JSON with person data added to relevant fields
    """
    enriched_json = original_json.copy()
    
    # Add metadata
    enriched_json['enrichment_metadata'] = {
        'timestamp': datetime.now().isoformat(),
        'person_data_found': bool(person_data),
        'fields_enriched': 0
    }
    
    if not person_data:
        print("[Warning] No person data to map")
        return enriched_json
    
    # Map data to fields using automatic matching
    fields_enriched = 0
    
    for page in enriched_json.get('pages', []):
        for field in page.get('fields', []):
            # Try multiple field name sources
            field_name = (
                field.get('child') or 
                field.get('key', '').split('.')[-1] or
                field.get('field_label') or
                ''
            )
            
            # Try automatic field mapping first (primary method)
            auto_mapped_value = auto_map_field(field_name, person_data)
            if auto_mapped_value:
                field['extracted_value'] = auto_mapped_value
                field['data_source'] = 'neo4j_auto_mapped'
                fields_enriched += 1
            # Fallback: Check if this field has exact match in person data
            elif field_name in person_data:
                field['extracted_value'] = person_data[field_name]
                field['data_source'] = 'neo4j_exact'
                fields_enriched += 1
            # Fallback: Try using manual field_mapping if provided
            elif field_name in field_mapping and field_mapping[field_name] in person_data:
                mapped_property = field_mapping[field_name]
                field['extracted_value'] = person_data.get(mapped_property, 'N/A')
                field['data_source'] = 'neo4j_manual_mapped'
                fields_enriched += 1
    
    enriched_json['enrichment_metadata']['fields_enriched'] = fields_enriched
    print(f"[Info] Enriched {fields_enriched} fields with person data")
    
    return enriched_json


def generate_summary_report(
    output_dir: Path,
    pdf_path: str,
    json_path: str,
    png_path: Optional[str],
    enriched_json_path: str,
    person_name: Optional[str],
    execution_time: float
) -> str:
    """
    Generate a summary report of the pipeline execution.
    
    Args:
        output_dir: Output directory path
        pdf_path: Input PDF file path
        json_path: Generated JSON file path
        png_path: Generated PNG file path (optional)
        enriched_json_path: Enriched JSON file path
        person_name: Person name used for extraction
        execution_time: Total execution time in seconds
        
    Returns:
        Path to the generated summary report
    """
    report_path = output_dir / "EXECUTION_SUMMARY.md"
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# Pipeline Execution Summary\n\n")
        f.write(f"**Execution Time**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"**Duration**: {execution_time:.2f} seconds\n\n")
        
        f.write("## Input\n\n")
        f.write(f"- **PDF File**: `{Path(pdf_path).name}`\n")
        if person_name:
            f.write(f"- **Person Name**: {person_name}\n")
        f.write("\n")
        
        f.write("## Outputs\n\n")
        f.write(f"- **Extracted JSON**: [{Path(json_path).name}](file:///{json_path})\n")
        if png_path and Path(png_path).exists():
            f.write(f"- **Visualization**: [{Path(png_path).name}](file:///{png_path})\n")
        f.write(f"- **Enriched JSON**: [{Path(enriched_json_path).name}](file:///{enriched_json_path})\n")
        f.write("\n")
        
        # Load enriched JSON to get stats
        try:
            with open(enriched_json_path, 'r', encoding='utf-8') as jf:
                enriched_data = json.load(jf)
                
            f.write("## Statistics\n\n")
            f.write(f"- **Total Pages**: {enriched_data.get('total_pages', 'N/A')}\n")
            
            total_fields = sum(len(page.get('fields', [])) for page in enriched_data.get('pages', []))
            f.write(f"- **Total Fields**: {total_fields}\n")
            
            metadata = enriched_data.get('enrichment_metadata', {})
            f.write(f"- **Fields Enriched**: {metadata.get('fields_enriched', 0)}\n")
            f.write(f"- **Person Data Found**: {metadata.get('person_data_found', False)}\n")
            
        except Exception as e:
            f.write(f"\n*Error loading statistics: {e}*\n")
        
        f.write("\n## Pipeline Steps\n\n")
        f.write("1. ✅ PDF field extraction (CIDC)\n")
        f.write("2. ✅ Field visualization (CIDC)\n")
        f.write("3. ✅ Domain inference and person data extraction (CIDC-8)\n")
        f.write("4. ✅ Data mapping to original JSON\n")
        f.write("\n")
        
        f.write("## Next Steps\n\n")
        f.write("- Review the enriched JSON for accuracy\n")
        f.write("- Verify person data mapping\n")
        f.write("- Use enriched data for PDF form filling\n")
    
    print(f"[Info] Summary report generated: {report_path}")
    return str(report_path)


def check_neo4j_connection(config: Dict[str, Any]) -> bool:
    """
    Check if Neo4j is accessible.
    
    Args:
        config: Pipeline configuration dictionary
        
    Returns:
        True if Neo4j is accessible, False otherwise
    """
    if not config.get('neo4j', {}).get('enabled', False):
        print("[Info] Neo4j is disabled in configuration")
        return False
    
    try:
        from neo4j import GraphDatabase
        
        uri = config['neo4j']['uri']
        user = config['neo4j']['user']
        password = config['neo4j']['password']
        
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        driver.close()
        
        print("[Info] Neo4j connection successful")
        return True
        
    except Exception as e:
        print(f"[Warning] Neo4j connection failed: {e}")
        print("[Warning] Pipeline will continue without Neo4j data enrichment")
        return False


def get_neo4j_driver(uri: str, user: str, password: str):
    """
    Create and return a Neo4j driver instance.
    
    Args:
        uri: Neo4j connection URI
        user: Neo4j username
        password: Neo4j password
        
    Returns:
        Neo4j driver instance
    """
    from neo4j import GraphDatabase
    return GraphDatabase.driver(uri, auth=(user, password))


def save_json(data: Dict[str, Any], output_path: str, indent: int = 2):
    """
    Save dictionary to JSON file.
    
    Args:
        data: Dictionary to save
        output_path: Output file path
        indent: JSON indentation level
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    print(f"[Info] JSON saved to: {output_path}")


def load_json(json_path: str) -> Dict[str, Any]:
    """
    Load JSON file.
    
    Args:
        json_path: Path to JSON file
        
    Returns:
        Loaded JSON data
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)
