"""
Integrated Pipeline: CIDC -> CIDC-8 -> Mapping
Orchestrates the complete workflow from PDF extraction to person data enrichment
"""

import os
import sys
import subprocess
import time
from pathlib import Path
from typing import Optional, Dict, Any
import argparse

# Import pipeline utilities
from pipeline_utils import (
    load_pipeline_config,
    setup_output_directory,
    validate_dependencies,
    map_person_data_to_json,
    generate_summary_report,
    check_neo4j_connection,
    save_json,
    load_json
)


class IntegratedPipeline:
    """Main pipeline orchestrator for CIDC -> CIDC-8 integration."""
    
    def __init__(self, config_path: str = "pipeline_config.yaml"):
        """
        Initialize the pipeline.
        
        Args:
            config_path: Path to pipeline configuration file
        """
        self.config = load_pipeline_config(config_path)
        self.output_dir = None
        self.start_time = None
        
    def run(
        self,
        pdf_path: str,
        person_name: Optional[str] = None,
        auto_mode: bool = False
    ) -> Dict[str, str]:
        """
        Run the complete integration pipeline.
        
        Args:
            pdf_path: Path to input PDF file
            person_name: Name of person to extract data for (required)
            auto_mode: If True, skip interactive confirmations
            
        Returns:
            Dictionary containing paths to all generated files
        """
        self.start_time = time.time()
        
        print("\n" + "="*70)
        print("INTEGRATED PIPELINE: CIDC -> CIDC-8 -> MAPPING")
        print("="*70 + "\n")
        
        # Validate inputs
        if not self._validate_inputs(pdf_path, person_name):
            return {}
        
        # Setup output directory
        self.output_dir = setup_output_directory(self.config['paths']['output_base'])
        
        # Validate dependencies
        if not validate_dependencies(self.config):
            print("[Error] Dependency validation failed. Aborting.")
            return {}
        
        # Check Neo4j connection
        neo4j_available = check_neo4j_connection(self.config)
        
        # Step 1: Extract PDF fields (CIDC)
        print("\n" + "-"*70)
        print("STEP 1: Extracting PDF Fields (CIDC)")
        print("-"*70)
        json_path = self._extract_pdf_fields(pdf_path)
        if not json_path:
            print("[Error] PDF field extraction failed. Aborting.")
            return {}
        
        # Step 2: Generate visualization (CIDC)
        png_path = None
        if self.config['pipeline']['generate_visualization']:
            print("\n" + "-"*70)
            print("STEP 2: Generating Field Visualization (CIDC)")
            print("-"*70)
            png_path = self._generate_visualization(pdf_path, json_path)
        
        # Step 2.5: Generate PDF Hash and Configure Field Mappings
        pdf_hash = None
        field_mappings = None
        domain = None
        
        if neo4j_available:
            try:
                from pdf_hash_generator import generate_pdf_hash
                from field_mapping_manager import get_or_create_field_mapping, get_person_properties_from_neo4j
                from pipeline_utils import get_neo4j_driver
                
                print("\n" + "-"*70)
                print("STEP 2.5: PDF Hash Generation & Field Mapping Configuration")
                print("-"*70)
                
                # Generate PDF hash
                pdf_hash = generate_pdf_hash(pdf_path, json_path)
                print(f"[Info] PDF Hash: {pdf_hash[:16]}...")
                
                # Get Neo4j driver
                driver = get_neo4j_driver(
                    self.config['neo4j']['uri'],
                    self.config['neo4j']['user'],
                    self.config['neo4j']['password']
                )
                
                # Get available person properties
                neo4j_fields = get_person_properties_from_neo4j(driver)
                print(f"[Info] Available Neo4j fields: {', '.join(neo4j_fields[:5])}...")
                
                # Domain will be extracted from RAG pipeline output later
                # For now, use a placeholder
                domain = "unknown"
                
            except Exception as e:
                print(f"[Warning] Hash generation failed: {e}")
                print("[Info] Continuing without hash-based mapping...")
        
        # Step 3: Run domain RAG pipeline (CIDC-8)
        person_data = {}
        if neo4j_available and person_name:
            print("\n" + "-"*70)
            print("STEP 3: Running Domain RAG Pipeline (CIDC-8)")
            print("-"*70)
            person_data = self._run_rag_pipeline(pdf_path, json_path, person_name, auto_mode)
            
            # Extract domain from RAG output
            if 'domain' in person_data:
                domain = person_data['domain']
                print(f"[Info] Domain extracted from RAG: {domain}")
            
            # Now configure field mappings with domain
            if pdf_hash and domain and domain != "unknown":
                try:
                    driver = get_neo4j_driver(
                        self.config['neo4j']['uri'],
                        self.config['neo4j']['user'],
                        self.config['neo4j']['password']
                    )
                    
                    json_data = load_json(json_path)
                    field_mappings = get_or_create_field_mapping(
                        driver,
                        pdf_hash,
                        pdf_path,
                        json_data,
                        neo4j_fields,
                        domain,
                        auto_mode
                    )
                    
                    # Store field mappings for use in mapping step
                    self.field_mappings = field_mappings
                    
                    driver.close()
                except Exception as e:
                    print(f"[Warning] Field mapping configuration failed: {e}")
                    
        else:
            if not person_name:
                print("\n[Warning] No person name provided. Skipping data extraction.")
            if not neo4j_available:
                print("[Warning] Neo4j not available. Skipping data extraction.")
        
        # Step 4: Map person data to original JSON
        print("\n" + "-"*70)
        print("STEP 4: Mapping Person Data to Original JSON")
        print("-"*70)
        enriched_json_path = self._map_and_save(json_path, person_data)
        
        # Step 5: Fill PDF with enriched data
        filled_pdf_path = None
        if enriched_json_path and person_data:
            print("\n" + "-"*70)
            print("STEP 5: Filling PDF with Enriched Data")
            print("-"*70)
            filled_pdf_path = self._fill_pdf(pdf_path, enriched_json_path)
        
        # Generate summary report
        execution_time = time.time() - self.start_time
        summary_path = generate_summary_report(
            self.output_dir,
            pdf_path,
            json_path,
            png_path,
            enriched_json_path,
            person_name,
            execution_time
        )
        
        # Print final summary
        self._print_final_summary(json_path, png_path, enriched_json_path, filled_pdf_path, summary_path, execution_time)
        
        return {
            'json': json_path,
            'png': png_path,
            'enriched_json': enriched_json_path,
            'filled_pdf': filled_pdf_path,
            'summary': summary_path,
            'output_dir': str(self.output_dir)
        }
    
    def _validate_inputs(self, pdf_path: str, person_name: Optional[str]) -> bool:
        """Validate input parameters."""
        # Check PDF exists
        if not Path(pdf_path).exists():
            print(f"[Error] PDF file not found: {pdf_path}")
            return False
        
        if not Path(pdf_path).suffix.lower() == '.pdf':
            print(f"[Error] Input file is not a PDF: {pdf_path}")
            return False
        
        print(f"[Info] Input PDF: {Path(pdf_path).name}")
        if person_name:
            print(f"[Info] Person name: {person_name}")
        
        return True
    
    def _extract_pdf_fields(self, pdf_path: str) -> Optional[str]:
        """
        Run CIDC PDF field extraction.
        
        Args:
            pdf_path: Path to input PDF
            
        Returns:
            Path to generated JSON file, or None if failed
        """
        try:
            cidc_script = Path(self.config['paths']['cidc_repo']) / "extract_pdf_fields.py"
            output_json = self.output_dir / f"{Path(pdf_path).stem}_fields.json"
            
            # Run extraction script
            cmd = [sys.executable, str(cidc_script), pdf_path, str(output_json)]
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
            
            if result.returncode != 0:
                print(f"[Error] Extraction failed: {result.stderr}")
                return None
            
            print(result.stdout)
            
            if not output_json.exists():
                print(f"[Error] Expected output file not created: {output_json}")
                return None
            
            return str(output_json)
            
        except Exception as e:
            print(f"[Error] Exception during PDF extraction: {e}")
            return None
    
    def _generate_visualization(self, pdf_path: str, json_path: str) -> Optional[str]:
        """
        Generate PNG visualization of PDF fields.
        
        Args:
            pdf_path: Path to input PDF
            json_path: Path to extracted JSON
            
        Returns:
            Path to generated PNG file, or None if failed
        """
        try:
            # Import visualization function
            sys.path.insert(0, str(Path(self.config['paths']['cidc_repo'])))
            from visualize_fields import visualize_pdf_fields
            
            output_png = self.output_dir / f"{Path(pdf_path).stem}_page1_fields_highlighted.png"
            
            # Generate visualization
            visualize_pdf_fields(pdf_path, page_number=1, output_image=str(output_png))
            
            if not output_png.exists():
                print(f"[Warning] Visualization file not created: {output_png}")
                return None
            
            return str(output_png)
            
        except Exception as e:
            print(f"[Warning] Visualization generation failed: {e}")
            return None
    
    def _run_rag_pipeline(
        self,
        pdf_path: str,
        json_path: str,
        person_name: str,
        auto_mode: bool
    ) -> Dict[str, Any]:
        """
        Run CIDC-8 domain RAG pipeline.
        
        Args:
            pdf_path: Path to input PDF
            json_path: Path to extracted JSON
            person_name: Person name to extract data for
            auto_mode: If True, run in auto mode
            
        Returns:
            Dictionary of extracted person data
        """
        try:
            # Update CIDC-8 config with our Neo4j settings
            self._update_cidc8_config()
            
            cidc8_script = Path(self.config['paths']['cidc8_repo']) / "domain_rag_pipeline_lite.py"
            
            # Build command
            cmd = [sys.executable, str(cidc8_script), pdf_path, json_path]
            if auto_mode or self.config['pipeline']['auto_mode']:
                cmd.append("--auto")
            cmd.extend(["--person", person_name])
            
            # Run RAG pipeline
            print(f"[Info] Running command: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
            
            print(result.stdout)
            
            if result.returncode != 0:
                print(f"[Warning] RAG pipeline returned error: {result.stderr}")
            
            # Parse output to extract person data
            person_data = self._parse_rag_output(result.stdout, person_name)
            
            return person_data
            
        except Exception as e:
            print(f"[Warning] RAG pipeline execution failed: {e}")
            return {}
    
    def _update_cidc8_config(self):
        """Update CIDC-8 config.yaml with our Neo4j settings."""
        try:
            import yaml
            cidc8_config_path = Path(self.config['paths']['cidc8_repo']) / "config.yaml"
            
            with open(cidc8_config_path, 'r', encoding='utf-8') as f:
                cidc8_config = yaml.safe_load(f)
            
            # Update Neo4j settings
            cidc8_config['use_neo4j'] = self.config['neo4j']['enabled']
            cidc8_config['neo4j']['uri'] = self.config['neo4j']['uri']
            cidc8_config['neo4j']['user'] = self.config['neo4j']['user']
            cidc8_config['neo4j']['password'] = self.config['neo4j']['password']
            
            with open(cidc8_config_path, 'w', encoding='utf-8') as f:
                yaml.dump(cidc8_config, f, default_flow_style=False)
            
            print("[Info] Updated CIDC-8 configuration with Neo4j settings")
            
        except Exception as e:
            print(f"[Warning] Could not update CIDC-8 config: {e}")
    
    def _parse_rag_output(self, output: str, person_name: str) -> Dict[str, Any]:
        """
        Parse RAG pipeline output to extract person data and domain.
        
        Args:
            output: Standard output from RAG pipeline
            person_name: Person name that was queried
            
        Returns:
            Dictionary of field name to value mappings (including 'domain')
        """
        person_data = {}
        
        try:
            # Look for domain in output
            lines = output.split('\n')
            for line in lines:
                if "Inferred domain:" in line or "confirmed as" in line:
                    # Extract domain from lines like: "Inferred domain: 'healthcare'"
                    if "'" in line:
                        parts = line.split("'")
                        if len(parts) >= 2:
                            person_data['domain'] = parts[1]
                            break
            
            # Look for the section with confirmed field values
            in_data_section = False
            
            for line in lines:
                if f"Confirmed Field Values for '{person_name}'" in line:
                    in_data_section = True
                    continue
                
                if in_data_section:
                    # Parse lines like: "  Name                           : sumathi"
                    if ':' in line and not line.strip().startswith('['):
                        parts = line.split(':', 1)
                        if len(parts) == 2:
                            field_name = parts[0].strip()
                            value = parts[1].strip()
                            if field_name and value and value != 'N/A':
                                person_data[field_name] = value
                    
                    # Stop at success message
                    if '[Success]' in line or 'completed' in line.lower():
                        break
            
            print(f"[Info] Extracted {len(person_data)} field values from RAG output")
            if 'domain' in person_data:
                print(f"[Info] Domain: {person_data['domain']}")
            
        except Exception as e:
            print(f"[Warning] Error parsing RAG output: {e}")
        
        return person_data
    
    def _map_and_save(self, json_path: str, person_data: Dict[str, Any]) -> str:
        """
        Map person data to original JSON and save enriched version.
        
        Args:
            json_path: Path to original extracted JSON
            person_data: Person data from RAG pipeline
            
        Returns:
            Path to enriched JSON file
        """
        try:
            # Load original JSON
            original_json = load_json(json_path)
            
            # Map person data
            enriched_json = map_person_data_to_json(
                original_json,
                person_data,
                self.config['field_mapping']
            )
            
            # Save enriched JSON
            enriched_path = self.output_dir / f"{Path(json_path).stem}_enriched.json"
            save_json(enriched_json, str(enriched_path))
            
            return str(enriched_path)
            
        except Exception as e:
            print(f"[Error] Failed to map and save enriched JSON: {e}")
            return ""
    
    def _fill_pdf(self, pdf_path: str, enriched_json_path: str) -> Optional[str]:
        """
        Fill PDF with enriched data.
        
        Args:
            pdf_path: Path to original PDF
            enriched_json_path: Path to enriched JSON
            
        Returns:
            Path to filled PDF file, or None if failed
        """
        try:
            import fitz  # PyMuPDF
            import json
            
            # Load enriched data
            with open(enriched_json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Collect fields to fill
            fields_to_fill = {}
            if 'pages' in data:
                for page_data in data['pages']:
                    if 'fields' in page_data:
                        for field in page_data['fields']:
                            field_key = field.get('key') or field.get('child')
                            if 'extracted_value' in field and field['extracted_value']:
                                fields_to_fill[field_key] = field['extracted_value']
            
            print(f"[Info] Found {len(fields_to_fill)} fields to fill")
            
            # Open and fill PDF
            doc = fitz.open(pdf_path)
            filled_count = 0
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                widgets = page.widgets()
                
                for widget in widgets:
                    field_name = widget.field_name
                    if field_name in fields_to_fill:
                        value = fields_to_fill[field_name]
                        widget.field_value = str(value)
                        widget.update()
                        filled_count += 1
                        print(f"  [OK] Filled '{field_name}' = '{value}'")
            
            # Save filled PDF
            output_pdf = self.output_dir / f"{Path(pdf_path).stem}_FILLED.pdf"
            doc.save(str(output_pdf))
            doc.close()
            
            print(f"[Success] Filled {filled_count} fields in PDF")
            print(f"[Info] Saved to: {output_pdf}")
            
            return str(output_pdf)
            
        except Exception as e:
            print(f"[Warning] PDF filling failed: {e}")
            return None
    
    def _print_final_summary(
        self,
        json_path: str,
        png_path: Optional[str],
        enriched_json_path: str,
        filled_pdf_path: Optional[str],
        summary_path: str,
        execution_time: float
    ):
        """Print final execution summary."""
        print("\n" + "="*70)
        print("PIPELINE EXECUTION COMPLETE")
        print("="*70)
        print(f"\n[Time] Total execution time: {execution_time:.2f} seconds\n")
        print("[Files] Output files:")
        print(f"   - Extracted JSON: {json_path}")
        if png_path:
            print(f"   - Visualization:  {png_path}")
        print(f"   - Enriched JSON:  {enriched_json_path}")
        if filled_pdf_path:
            print(f"   - Filled PDF:     {filled_pdf_path}")
        print(f"   - Summary Report: {summary_path}")
        print(f"\n[Folder] All files saved to: {self.output_dir}")
        print("\n" + "="*70 + "\n")


def main():
    """Main entry point for the integrated pipeline."""
    parser = argparse.ArgumentParser(
        description="Integrated Pipeline: CIDC -> CIDC-8 -> Mapping",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with person name
  python integrated_pipeline.py input.pdf --person john_doe
  
  # Auto mode (skip confirmations)
  python integrated_pipeline.py input.pdf --person jane_smith --auto
  
  # Custom configuration file
  python integrated_pipeline.py input.pdf --person alex_jones --config my_config.yaml
        """
    )
    
    parser.add_argument(
        'pdf_path',
        help='Path to input PDF file'
    )
    
    parser.add_argument(
        '--person',
        required=True,
        help='Name of person to extract data for (required)'
    )
    
    parser.add_argument(
        '--auto',
        action='store_true',
        help='Run in auto mode (skip interactive confirmations)'
    )
    
    parser.add_argument(
        '--config',
        default='pipeline_config.yaml',
        help='Path to pipeline configuration file (default: pipeline_config.yaml)'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize and run pipeline
        pipeline = IntegratedPipeline(config_path=args.config)
        results = pipeline.run(
            pdf_path=args.pdf_path,
            person_name=args.person,
            auto_mode=args.auto
        )
        
        if results:
            sys.exit(0)
        else:
            print("\n[Error] Pipeline execution failed")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\n[Info] Pipeline interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n[Error] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
