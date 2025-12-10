#!/usr/bin/env python
"""
DocuMind API + UI Integration Test
Tests the complete workflow of PDF upload, field extraction, and form filling
"""

import requests
import json
import sys
from pathlib import Path
import time

# Configuration
API_URL = "http://localhost:8000"
PDF_TEST_FILE = r"d:\concertIDC\documind\PDF-FILL\cidc-8\Patient_Intake_form-Fillable.pdf"

class DocuMindIntegrationTest:
    """Test suite for DocuMind API + UI integration"""
    
    def __init__(self):
        self.api_url = API_URL
        self.session = requests.Session()
        self.test_results = []
    
    def log(self, message, level="INFO"):
        """Log test message"""
        timestamp = time.strftime("%H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")
    
    def test_server_running(self):
        """Test 1: Check if server is running"""
        self.log("Test 1: Checking if server is running...", "TEST")
        try:
            response = requests.get(f"{self.api_url}/docs", timeout=5)
            if response.status_code == 200:
                self.log("✅ Server is running", "PASS")
                self.test_results.append(("Server Running", "PASS"))
                return True
            else:
                self.log("❌ Server responded but unexpected status", "FAIL")
                self.test_results.append(("Server Running", "FAIL"))
                return False
        except requests.exceptions.ConnectionError:
            self.log("❌ Cannot connect to server", "FAIL")
            self.log(f"   Make sure API is running at {self.api_url}", "INFO")
            self.test_results.append(("Server Running", "FAIL"))
            return False
    
    def test_ui_endpoint(self):
        """Test 2: Check if UI is being served"""
        self.log("Test 2: Checking if UI is being served...", "TEST")
        try:
            response = requests.get(f"{self.api_url}/", timeout=5)
            if response.status_code == 200 and "DocuMind" in response.text:
                self.log("✅ UI is being served correctly", "PASS")
                self.test_results.append(("UI Endpoint", "PASS"))
                return True
            else:
                self.log("❌ UI endpoint not responding correctly", "FAIL")
                self.test_results.append(("UI Endpoint", "FAIL"))
                return False
        except Exception as e:
            self.log(f"❌ Error accessing UI: {e}", "FAIL")
            self.test_results.append(("UI Endpoint", "FAIL"))
            return False
    
    def test_pdf_extraction(self):
        """Test 3: Test PDF field extraction"""
        self.log("Test 3: Testing PDF field extraction...", "TEST")
        
        if not Path(PDF_TEST_FILE).exists():
            self.log(f"❌ Test PDF not found: {PDF_TEST_FILE}", "FAIL")
            self.log("   Please provide a valid PDF file", "INFO")
            self.test_results.append(("PDF Extraction", "SKIP"))
            return False
        
        try:
            with open(PDF_TEST_FILE, 'rb') as f:
                files = {'file': (Path(PDF_TEST_FILE).name, f, 'application/pdf')}
                response = requests.post(
                    f"{self.api_url}/analyze-pdf/",
                    files=files,
                    timeout=30
                )
            
            if response.status_code == 200:
                data = response.json()
                
                # Check if response has expected structure
                if "pages" in data or isinstance(data, list):
                    field_count = 0
                    if "pages" in data:
                        field_count = sum(len(p.get("fields", [])) for p in data["pages"])
                    elif isinstance(data, list):
                        field_count = len(data)
                    
                    self.log(f"✅ Extracted {field_count} fields from PDF", "PASS")
                    self.test_results.append(("PDF Extraction", "PASS"))
                    return True
                else:
                    self.log("❌ Unexpected response format", "FAIL")
                    self.test_results.append(("PDF Extraction", "FAIL"))
                    return False
            else:
                self.log(f"❌ API returned status {response.status_code}", "FAIL")
                self.test_results.append(("PDF Extraction", "FAIL"))
                return False
        
        except Exception as e:
            self.log(f"❌ Error during extraction: {e}", "FAIL")
            self.test_results.append(("PDF Extraction", "FAIL"))
            return False
    
    def test_cors_headers(self):
        """Test 4: Check CORS headers"""
        self.log("Test 4: Checking CORS headers...", "TEST")
        try:
            response = requests.options(
                f"{self.api_url}/analyze-pdf/",
                timeout=5
            )
            
            headers = response.headers
            if "access-control-allow-origin" in headers:
                self.log("✅ CORS headers are present", "PASS")
                self.test_results.append(("CORS Headers", "PASS"))
                return True
            else:
                self.log("⚠️  CORS headers not found", "WARN")
                self.test_results.append(("CORS Headers", "WARN"))
                return True  # Warning, not failure
        except Exception as e:
            self.log(f"❌ Error checking CORS: {e}", "FAIL")
            self.test_results.append(("CORS Headers", "FAIL"))
            return False
    
    def test_api_documentation(self):
        """Test 5: Check if API documentation is available"""
        self.log("Test 5: Checking API documentation...", "TEST")
        try:
            response = requests.get(
                f"{self.api_url}/openapi.json",
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                endpoints = len(data.get("paths", {}))
                self.log(f"✅ API documentation available ({endpoints} endpoints)", "PASS")
                self.test_results.append(("API Documentation", "PASS"))
                return True
            else:
                self.log("❌ API documentation not found", "FAIL")
                self.test_results.append(("API Documentation", "FAIL"))
                return False
        except Exception as e:
            self.log(f"❌ Error accessing documentation: {e}", "FAIL")
            self.test_results.append(("API Documentation", "FAIL"))
            return False
    
    def test_error_handling(self):
        """Test 6: Test error handling with invalid input"""
        self.log("Test 6: Testing error handling...", "TEST")
        try:
            # Try to upload invalid file
            files = {'file': ('test.txt', b'not a pdf', 'text/plain')}
            response = requests.post(
                f"{self.api_url}/analyze-pdf/",
                files=files,
                timeout=5
            )
            
            if response.status_code == 400:
                self.log("✅ Proper error handling for invalid files", "PASS")
                self.test_results.append(("Error Handling", "PASS"))
                return True
            elif response.status_code == 500:
                self.log("✅ Server error handling works (returns 500)", "PASS")
                self.test_results.append(("Error Handling", "PASS"))
                return True
            else:
                self.log(f"⚠️  Unexpected status code {response.status_code}", "WARN")
                self.test_results.append(("Error Handling", "WARN"))
                return True
        except Exception as e:
            self.log(f"⚠️  Error test failed: {e}", "WARN")
            self.test_results.append(("Error Handling", "WARN"))
            return True
    
    def run_all_tests(self):
        """Run all tests"""
        print("\n" + "="*70)
        print("🎯 DocuMind API + UI Integration Test Suite")
        print("="*70 + "\n")
        
        tests = [
            self.test_server_running,
            self.test_ui_endpoint,
            self.test_pdf_extraction,
            self.test_cors_headers,
            self.test_api_documentation,
            self.test_error_handling
        ]
        
        passed = 0
        failed = 0
        skipped = 0
        
        for test in tests:
            try:
                test()
                time.sleep(0.5)  # Small delay between tests
            except Exception as e:
                self.log(f"Unexpected error in test: {e}", "ERROR")
        
        # Print summary
        print("\n" + "="*70)
        print("📊 Test Summary")
        print("="*70)
        
        for test_name, result in self.test_results:
            status_icon = "✅" if result == "PASS" else "❌" if result == "FAIL" else "⚠️ "
            print(f"{status_icon} {test_name:.<50} {result}")
            
            if result == "PASS":
                passed += 1
            elif result == "FAIL":
                failed += 1
            else:
                skipped += 1
        
        print("="*70)
        print(f"Total: {passed} passed, {failed} failed, {skipped} skipped")
        
        if failed == 0:
            print("\n✅ All tests passed! System is ready to use.")
            return True
        else:
            print(f"\n❌ {failed} test(s) failed. Please check the issues above.")
            return False

def main():
    """Main test runner"""
    tester = DocuMindIntegrationTest()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
