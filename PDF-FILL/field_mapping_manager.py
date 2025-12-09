"""
Field Mapping Manager
Manages field mapping configurations with intelligent reuse.
Stores configurations in Neo4j with domain information.
"""

import json
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from neo4j import Driver


def check_existing_configuration(driver: Driver, hash_key: str) -> Optional[Dict[str, Any]]:
    """
    Query Neo4j for existing configuration.
    
    Args:
        driver: Neo4j driver instance
        hash_key: PDF hash key
        
    Returns:
        Configuration dict if found and count >= 3, None otherwise
    """
    with driver.session() as session:
        result = session.run(
            """
            MATCH (config:PDFConfiguration {hash_key: $hash_key})
            RETURN config
            """,
            hash_key=hash_key
        )
        
        record = result.single()
        if not record:
            return None
        
        config = dict(record['config'])
        
        # Parse JSON strings back to dictionaries
        if 'field_mappings_json' in config:
            config['field_mappings'] = json.loads(config['field_mappings_json'])
        if 'neo4j_fields_json' in config:
            config['neo4j_fields'] = json.loads(config['neo4j_fields_json'])
        
        # Only return if configuration has been used >= 3 times
        if config.get('configuration_count', 0) >= 3:
            return config
        
        return None


def save_configuration(
    driver: Driver,
    hash_key: str,
    pdf_name: str,
    domain: str,
    field_count: int,
    field_mappings: Dict[str, str],
    neo4j_fields: List[str]
) -> None:
    """
    Store or update configuration in Neo4j with domain.
    
    Args:
        driver: Neo4j driver instance
        hash_key: PDF hash key
        pdf_name: Name of PDF file
        domain: Domain identified (healthcare, finance, etc.)
        field_count: Number of fields in PDF
        field_mappings: Dictionary of PDF field -> Neo4j property mappings
        neo4j_fields: List of Neo4j fields to extract
    """
    from datetime import datetime
    
    with driver.session() as session:
        # Check if configuration exists
        existing = session.run(
            "MATCH (config:PDFConfiguration {hash_key: $hash_key}) RETURN config",
            hash_key=hash_key
        ).single()
        
        if existing:
            # Update existing configuration
            session.run(
                """
                MATCH (config:PDFConfiguration {hash_key: $hash_key})
                SET config.configuration_count = config.configuration_count + 1,
                    config.last_used = datetime($now),
                    config.field_mappings_json = $mappings_json,
                    config.neo4j_fields_json = $fields_json
                RETURN config
                """,
                hash_key=hash_key,
                now=datetime.now().isoformat(),
                mappings_json=json.dumps(field_mappings),
                fields_json=json.dumps(neo4j_fields)
            )
            
            count = existing['config']['configuration_count'] + 1
            print(f"[Info] Updated configuration (count: {count}/3)")
            
        else:
            # Create new configuration
            session.run(
                """
                CREATE (config:PDFConfiguration {
                    hash_key: $hash_key,
                    pdf_name: $pdf_name,
                    domain: $domain,
                    field_count: $field_count,
                    configuration_count: 1,
                    created_at: datetime($now),
                    last_used: datetime($now),
                    field_mappings_json: $mappings_json,
                    neo4j_fields_json: $fields_json,
                    auto_mapping_enabled: false
                })
                RETURN config
                """,
                hash_key=hash_key,
                pdf_name=pdf_name,
                domain=domain,
                field_count=field_count,
                now=datetime.now().isoformat(),
                mappings_json=json.dumps(field_mappings),
                fields_json=json.dumps(neo4j_fields)
            )
            
            print(f"[Info] Created new configuration (count: 1/3)")
        
        # Link to Domain node
        session.run(
            """
            MATCH (config:PDFConfiguration {hash_key: $hash_key})
            MERGE (d:Domain {name: $domain})
            MERGE (config)-[:BELONGS_TO_DOMAIN]->(d)
            """,
            hash_key=hash_key,
            domain=domain
        )


def get_person_properties_from_neo4j(driver: Driver) -> List[str]:
    """
    Query Neo4j for available Person node properties.
    
    Args:
        driver: Neo4j driver instance
        
    Returns:
        List of property names
    """
    with driver.session() as session:
        result = session.run(
            """
            MATCH (p:Person)
            WITH p LIMIT 1
            RETURN keys(p) as properties
            """
        )
        
        record = result.single()
        if record:
            # Filter out internal properties
            props = [p for p in record['properties'] if not p.startswith('_')]
            return sorted(props)
        
        # Default properties if no Person nodes exist
        return ['name', 'email', 'mailid', 'phone', 'phoneno', 'address', 'city', 'state', 'zip', 'gender', 'dob']


def auto_map_fields(pdf_fields: List[str], neo4j_fields: List[str]) -> Dict[str, str]:
    """
    Automatically map Neo4j fields to PDF fields using fuzzy matching.
    
    Args:
        pdf_fields: List of PDF field names
        neo4j_fields: List of Neo4j property names to map
        
    Returns:
        Dictionary of PDF field -> Neo4j property mappings
    """
    mappings = {}
    
    # Define common patterns
    field_patterns = {
        'name': ['name', 'fullname', 'personname', 'patientname', 'username', 'clientname'],
        'email': ['email', 'mailid', 'emailaddress', 'mail', 'e-mail'],
        'phone': ['phone', 'phoneno', 'phonenumber', 'telephone', 'mobile', 'cell'],
        'address': ['address', 'street', 'addr', 'streetaddress', 'address1'],
        'city': ['city', 'town'],
        'state': ['state', 'province'],
        'zip': ['zip', 'zipcode', 'postalcode', 'pincode', 'postal'],
        'dob': ['dob', 'dateofbirth', 'birthdate', 'birthday'],
        'gender': ['gender', 'sex'],
        'insurance': ['insurance', 'insuranceno', 'insurancenumber', 'policy'],
    }
    
    # Normalize field names for comparison
    def normalize(s):
        return s.lower().replace('_', '').replace('-', '').replace(' ', '')
    
    # Map each Neo4j field
    for neo4j_field in neo4j_fields:
        neo4j_normalized = normalize(neo4j_field)
        
        # Try to find matching PDF field
        for pdf_field in pdf_fields:
            pdf_normalized = normalize(pdf_field)
            
            # Direct match
            if neo4j_normalized == pdf_normalized:
                mappings[pdf_field] = neo4j_field
                break
            
            # Pattern match
            if neo4j_field.lower() in field_patterns:
                patterns = field_patterns[neo4j_field.lower()]
                for pattern in patterns:
                    if pattern in pdf_normalized or pdf_normalized in pattern:
                        mappings[pdf_field] = neo4j_field
                        break
                if pdf_field in mappings:
                    break
    
    return mappings


def get_or_create_field_mapping(
    driver: Driver,
    hash_key: str,
    pdf_path: str,
    json_fields: Dict[str, Any],
    neo4j_fields: List[str],
    domain: str,
    auto_mode: bool = False
) -> Dict[str, str]:
    """
    Main orchestration function for field mapping.
    
    Args:
        driver: Neo4j driver instance
        hash_key: PDF hash key
        pdf_path: Path to PDF file
        json_fields: Parsed JSON from PDF extraction
        neo4j_fields: List of Neo4j fields to extract
        domain: Domain identified for this PDF
        auto_mode: If True, skip user prompts
        
    Returns:
        Dictionary of field mappings
    """
    # Check for existing configuration
    existing_config = check_existing_configuration(driver, hash_key)
    
    if existing_config:
        print(f"[Info] Using stored configuration (used {existing_config['configuration_count']} times)")
        print(f"[Info] Domain: {existing_config.get('domain', 'unknown')}")
        
        # Update last_used timestamp
        with driver.session() as session:
            from datetime import datetime
            session.run(
                """
                MATCH (config:PDFConfiguration {hash_key: $hash_key})
                SET config.last_used = datetime($now)
                """,
                hash_key=hash_key,
                now=datetime.now().isoformat()
            )
        
        return existing_config.get('field_mappings', {})
    
    # Need to create new configuration or update existing (count < 3)
    print(f"[Info] Creating/updating field mapping configuration")
    print(f"[Info] Domain: {domain}")
    
    # Extract PDF field names
    pdf_field_names = []
    field_count = 0
    
    if 'pages' in json_fields:
        for page in json_fields['pages']:
            if 'fields' in page:
                for field in page['fields']:
                    field_name = field.get('key') or field.get('child') or field.get('field_label', '')
                    if field_name:
                        pdf_field_names.append(field_name)
                        field_count += 1
    
    # Auto-map fields
    field_mappings = auto_map_fields(pdf_field_names, neo4j_fields)
    
    print(f"[Info] Auto-mapped {len(field_mappings)} fields")
    for pdf_field, neo4j_field in list(field_mappings.items())[:5]:
        print(f"  - {pdf_field} -> {neo4j_field}")
    if len(field_mappings) > 5:
        print(f"  ... and {len(field_mappings) - 5} more")
    
    # Save configuration
    pdf_name = Path(pdf_path).name
    save_configuration(
        driver,
        hash_key,
        pdf_name,
        domain,
        field_count,
        field_mappings,
        neo4j_fields
    )
    
    return field_mappings


if __name__ == "__main__":
    print("Field Mapping Manager - Use via integrated_pipeline.py")
