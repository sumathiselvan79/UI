import os
# Disable TensorFlow oneDNN optimizations to prevent warnings and potential memory issues
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

import json
import sys
from pathlib import Path
import yaml
import google.generativeai as genai

CONFIG_PATH = Path(__file__).parent / "config.yaml"

def load_config():
    """Load configuration from config.yaml."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def load_fields(json_path: str) -> list:
    """Load the JSON file produced by PDF extraction and return the list of field dictionaries."""
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Check if fields are at the root level
    if "fields" in data:
        return data["fields"]
        
    # Otherwise, collect fields from all pages
    all_fields = []
    if "pages" in data:
        for page in data["pages"]:
            if "fields" in page:
                all_fields.extend(page["fields"])
    
    return all_fields

def get_neo4j_driver(uri: str, user: str, password: str):
    """Create Neo4j driver."""
    from neo4j import GraphDatabase
    return GraphDatabase.driver(uri, auth=(user, password))

def infer_domain_with_gemini(fields: list) -> str:
    """Infer the business domain using Gemini API."""
    # Get API key from environment
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[Warning] GEMINI_API_KEY not set. Using default domain 'healthcare'.")
        return "healthcare"
    
    # Configure Gemini
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-pro')
    
    # Use up to 20 field identifiers for context
    identifiers = []
    for f in fields[:20]:
        identifier = f.get("name") or f.get("label") or f.get("group_name") or "unknown"
        identifiers.append(identifier)
    sample_fields = ", ".join(identifiers)
    
    prompt = (
        f"Given the following form field identifiers and labels: {sample_fields}, "
        "determine the business domain or sector (e.g., healthcare, finance, education, insurance, legal). "
        "Respond with only the domain name in lowercase, one word."
    )
    
    try:
        response = model.generate_content(prompt)
        return response.text.strip().lower()
    except Exception as e:
        print(f"[Warning] Gemini API error: {e}. Using default domain 'healthcare'.")
        return "healthcare"

def confirm_with_user(initial_guess: str, fields: list):
    """Interactively confirm the inferred domain and select fields to keep."""
    domain = initial_guess
    attempts = 0
    while attempts < 3:
        print(f"\nInferred domain: '{domain}'.")
        answer = input("Is this correct? (y/n) ").strip().lower()
        if answer in ("y", "yes"):
            break
        domain = input("Please provide the correct domain: ").strip()
        attempts += 1

    print("\nNow confirm which fields should be stored for future auto‑fill.")
    kept_fields = []
    for i, field in enumerate(fields):
        name = field.get("name") or f"field_{i}"
        resp = input(f"Store field '{name}'? (y/n) ").strip().lower()
        if resp in ("y", "yes"):
            kept_fields.append(field)
    return domain, kept_fields

def store_domain_in_graphdb(domain: str, config: dict):
    """Store only the domain in Neo4j if enabled in the config."""
    if not config.get("use_neo4j", False):
        print("[Info] Neo4j storage disabled (use_neo4j flag is false).")
        return
    try:
        driver = get_neo4j_driver(
            config["neo4j"]["uri"],
            config["neo4j"]["user"],
            config["neo4j"]["password"],
        )
    except Exception as e:
        print(f"[Warning] Could not create Neo4j driver: {e}. Skipping DB storage.")
        return
    try:
        with driver.session() as session:
            session.run("MERGE (d:Domain {name: $name}) RETURN d", name=domain)
            print(f"[Info] Domain '{domain}' stored in Neo4j.")
    except Exception as e:
        print(f"[Warning] Error while storing domain in Neo4j: {e}.")
    finally:
        driver.close()

def extract_person_data(person_name: str, confirmed_fields: list, config: dict):
    """Extract Person data from Neo4j for the confirmed fields."""
    if not config.get("use_neo4j", False):
        print("[Info] Neo4j storage disabled. Cannot extract Person data.")
        return None
    
    try:
        driver = get_neo4j_driver(
            config["neo4j"]["uri"],
            config["neo4j"]["user"],
            config["neo4j"]["password"],
        )
    except Exception as e:
        print(f"[Warning] Could not create Neo4j driver: {e}. Cannot extract data.")
        return None
    
    try:
        with driver.session() as session:
            # Query for the Person node
            result = session.run(
                "MATCH (p:Person {name: $name}) RETURN p",
                name=person_name
            )
            record = result.single()
            
            if not record:
                print(f"[Warning] Person '{person_name}' not found in Neo4j.")
                return None
            
            person_node = record['p']
            
            # Map confirmed field names to Person properties
            field_mapping = {
                'Name': 'name',
                'Gender': 'gender',
                'Address': 'address',
                'City': 'city',
                'State': 'state',
                'Zip': None,
                'Phone': 'phoneno',
                'Email': 'mailid',
                'DOB': 'dob',
                'Insurance': 'insurance'
            }
            
            # Extract data for confirmed fields
            extracted_data = {}
            for field in confirmed_fields:
                field_name = field.get("name") or field.get("key") or field.get("field_label") or field.get("child") or "unknown"
                
                # Try to find matching property
                property_name = field_mapping.get(field_name)
                
                if property_name and property_name in person_node:
                    extracted_data[field_name] = person_node[property_name]
                else:
                    extracted_data[field_name] = 'N/A'
            
            return extracted_data
            
    except Exception as e:
        print(f"[Warning] Error while extracting Person data: {e}.")
        return None
    finally:
        driver.close()

def main():
    # Parse command-line arguments
    if len(sys.argv) < 3:
        print("Usage: python domain_rag_pipeline_lite.py <pdf_path> <json_path> [--auto] [--person <name>]")
        sys.exit(1)
    pdf_path = sys.argv[1]  # currently unused but kept for future extensions
    json_path = sys.argv[2]
    auto_mode = "--auto" in sys.argv
    
    # Get person name from command line or prompt user
    person_name = None
    if "--person" in sys.argv:
        person_idx = sys.argv.index("--person")
        if person_idx + 1 < len(sys.argv):
            person_name = sys.argv[person_idx + 1]

    print("\n=== Starting Domain RAG Pipeline (Lite Version) ===")
    # Load configuration
    config = load_config()
    print("[Info] Configuration loaded.")
    
    # Load fields from JSON
    fields = load_fields(json_path)
    print(f"[Info] Loaded {len(fields)} fields from JSON.")
    
    # Infer domain using Gemini API
    print("[Info] Inferring domain using Gemini API...")
    initial_domain = infer_domain_with_gemini(fields)
    print(f"[Info] Inferred domain: '{initial_domain}'")

    if auto_mode:
        confirmed_domain = initial_domain
        confirmed_fields = fields  # keep all fields in auto mode
        print(f"Auto-mode: domain confirmed as '{confirmed_domain}' and all {len(confirmed_fields)} fields selected.")
    else:
        confirmed_domain, confirmed_fields = confirm_with_user(initial_domain, fields)

    # Store only domain in Neo4j (if enabled)
    store_domain_in_graphdb(confirmed_domain, config)

    # Get person name if not provided
    if not person_name and not auto_mode:
        person_name = input("\nEnter person name to extract data for: ").strip()
    elif not person_name:
        person_name = "sumathi"  # Default for auto mode
        print(f"[Info] Using default person name: '{person_name}'")

    # Extract Person data for confirmed fields
    print(f"\n=== Extracting data for '{person_name}' ===")
    person_data = extract_person_data(person_name, confirmed_fields, config)
    
    if person_data:
        print(f"\n=== Confirmed Field Values for '{person_name}' ===\n")
        for field_name, value in person_data.items():
            print(f"  {field_name:30} : {value}")
        print(f"\n[Success] Extracted {len(person_data)} field values.")
    else:
        print(f"[Warning] Could not extract data for person '{person_name}'.")

    print("\nDomain and Person data extraction completed.")


if __name__ == "__main__":
    main()
