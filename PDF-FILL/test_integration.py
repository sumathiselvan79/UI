"""
Test script for the integrated pipeline
Tests all components and validates outputs
"""

import os
import sys
from pathlib import Path
import json


def test_configuration():
    """Test 1: Configuration loading"""
    print("\n" + "="*70)
    print("TEST 1: Configuration Loading")
    print("="*70)
    
    try:
        from pipeline_utils import load_pipeline_config
        config = load_pipeline_config("pipeline_config.yaml")
        
        assert 'paths' in config, "Missing 'paths' section"
        assert 'neo4j' in config, "Missing 'neo4j' section"
        assert 'pipeline' in config, "Missing 'pipeline' section"
        
        print("✅ Configuration loaded successfully")
        print(f"   - CIDC repo: {config['paths']['cidc_repo']}")
        print(f"   - CIDC-8 repo: {config['paths']['cidc8_repo']}")
        print(f"   - Neo4j enabled: {config['neo4j']['enabled']}")
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def test_dependencies():
    """Test 2: Dependency validation"""
    print("\n" + "="*70)
    print("TEST 2: Dependency Validation")
    print("="*70)
    
    try:
        from pipeline_utils import load_pipeline_config, validate_dependencies
        config = load_pipeline_config("pipeline_config.yaml")
        
        result = validate_dependencies(config)
        
        if result:
            print("✅ All dependencies validated")
            return True
        else:
            print("❌ Dependency validation failed")
            return False
            
    except Exception as e:
        print(f"❌ Dependency test failed: {e}")
        return False


def test_neo4j_connection():
    """Test 3: Neo4j connection"""
    print("\n" + "="*70)
    print("TEST 3: Neo4j Connection")
    print("="*70)
    
    try:
        from pipeline_utils import load_pipeline_config, check_neo4j_connection
        config = load_pipeline_config("pipeline_config.yaml")
        
        result = check_neo4j_connection(config)
        
        if result:
            print("✅ Neo4j connection successful")
            return True
        else:
            print("⚠️  Neo4j connection failed (this is OK if Neo4j is not running)")
            return True  # Don't fail the test
            
    except Exception as e:
        print(f"⚠️  Neo4j test failed: {e} (this is OK if Neo4j is not running)")
        return True  # Don't fail the test


def test_pdf_extraction():
    """Test 4: PDF extraction (if sample PDF exists)"""
    print("\n" + "="*70)
    print("TEST 4: PDF Extraction")
    print("="*70)
    
    sample_pdf = Path("cidc-8/Patient_Intake_form-Fillable.pdf")
    
    if not sample_pdf.exists():
        print("⚠️  Sample PDF not found, skipping extraction test")
        return True
    
    try:
        from pipeline_utils import load_pipeline_config
        config = load_pipeline_config("pipeline_config.yaml")
        
        # Import CIDC extraction
        sys.path.insert(0, str(Path(config['paths']['cidc_repo'])))
        from extract_pdf_fields import PDFFieldExtractor
        
        # Extract fields
        extractor = PDFFieldExtractor(str(sample_pdf))
        fields_data = extractor.extract_fields()
        
        assert 'pages' in fields_data, "Missing 'pages' in extracted data"
        assert len(fields_data['pages']) > 0, "No pages extracted"
        
        total_fields = sum(len(page['fields']) for page in fields_data['pages'])
        
        print(f"✅ PDF extraction successful")
        print(f"   - Total pages: {fields_data['total_pages']}")
        print(f"   - Total fields: {total_fields}")
        return True
        
    except Exception as e:
        print(f"❌ PDF extraction test failed: {e}")
        return False


def test_data_mapping():
    """Test 5: Person data mapping logic"""
    print("\n" + "="*70)
    print("TEST 5: Data Mapping Logic")
    print("="*70)
    
    try:
        from pipeline_utils import map_person_data_to_json
        
        # Create test data
        original_json = {
            'pdf_name': 'test.pdf',
            'pages': [
                {
                    'page_number': 1,
                    'fields': [
                        {'key': 'Name', 'child': 'Name', 'type': 'Text', 'field_value': ''},
                        {'key': 'Phone', 'child': 'Phone', 'type': 'Text', 'field_value': ''}
                    ]
                }
            ]
        }
        
        person_data = {
            'Name': 'Test Person',
            'Phone': '1234567890'
        }
        
        field_mapping = {
            'Name': 'name',
            'Phone': 'phoneno'
        }
        
        # Map data
        enriched = map_person_data_to_json(original_json, person_data, field_mapping)
        
        # Validate
        assert 'enrichment_metadata' in enriched, "Missing enrichment metadata"
        assert enriched['enrichment_metadata']['fields_enriched'] == 2, "Incorrect field count"
        
        # Check first field
        first_field = enriched['pages'][0]['fields'][0]
        assert 'extracted_value' in first_field, "Missing extracted_value"
        assert first_field['extracted_value'] == 'Test Person', "Incorrect value"
        
        print("✅ Data mapping successful")
        print(f"   - Fields enriched: {enriched['enrichment_metadata']['fields_enriched']}")
        return True
        
    except Exception as e:
        print(f"❌ Data mapping test failed: {e}")
        return False


def test_output_directory():
    """Test 6: Output directory creation"""
    print("\n" + "="*70)
    print("TEST 6: Output Directory Creation")
    print("="*70)
    
    try:
        from pipeline_utils import setup_output_directory
        
        output_dir = setup_output_directory("test_output")
        
        assert output_dir.exists(), "Output directory not created"
        assert output_dir.is_dir(), "Output path is not a directory"
        
        print(f"✅ Output directory created: {output_dir}")
        
        # Cleanup
        import shutil
        shutil.rmtree("test_output")
        
        return True
        
    except Exception as e:
        print(f"❌ Output directory test failed: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("INTEGRATED PIPELINE TEST SUITE")
    print("="*70)
    
    tests = [
        ("Configuration Loading", test_configuration),
        ("Dependency Validation", test_dependencies),
        ("Neo4j Connection", test_neo4j_connection),
        ("PDF Extraction", test_pdf_extraction),
        ("Data Mapping Logic", test_data_mapping),
        ("Output Directory", test_output_directory)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Test '{test_name}' crashed: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print("\n" + "-"*70)
    print(f"Results: {passed}/{total} tests passed")
    print("="*70 + "\n")
    
    if passed == total:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
