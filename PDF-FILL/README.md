# PDF Form Auto-Fill System

**Automated PDF form filling using Neo4j knowledge graph and intelligent field mapping**

## 🎯 Overview

This system automatically fills PDF forms by:
1. Extracting form fields from any PDF
2. Retrieving person data from Neo4j database
3. Intelligently mapping data to fields using fuzzy matching
4. Generating filled PDFs with complete information

**Key Features:**
- ✅ Works with **any fillable PDF** form
- ✅ **Automatic field mapping** - no manual configuration needed
- ✅ **Intelligent fuzzy matching** for field names
- ✅ Neo4j integration for data storage
- ✅ Visual field mapping and verification
- ✅ Complete test coverage

---

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Docker Desktop (for Neo4j)
- ~2GB disk space

### Installation

```bash
# 1. Clone the repository
cd PDF-FILL

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start Neo4j database
setup_neo4j.bat

# 4. Import sample data (optional)
cd cidc-8
python import_excel_to_neo4j.py
cd ..
```

### Usage

```bash
# Basic usage
python integrated_pipeline.py <pdf_file> --person <person_name>

# Example with sample data
python integrated_pipeline.py cidc-8/Patient_Intake_form-Fillable.pdf --person sumathi --auto

# Fill PDF from enriched JSON
python fill_pdf_from_json.py <original_pdf> <enriched_json> <output_pdf>
```

---

## 📋 How It Works

```
┌─────────────┐
│   PDF File  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────┐
│  Extract Form Fields    │  (CIDC)
│  - Field names          │
│  - Field types          │
│  - Coordinates          │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  Visualize Fields       │  (CIDC)
│  - Generate PNG         │
│  - Highlight fields     │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  Query Neo4j            │  (CIDC-8)
│  - Retrieve person data │
│  - Domain inference     │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  Automatic Mapping      │  (Pipeline Utils)
│  - Fuzzy field matching │
│  - Normalize names      │
│  - Pattern recognition  │
└──────┬──────────────────┘
       │
       ▼
┌─────────────────────────┐
│  Generate Outputs       │
│  - Enriched JSON        │
│  - Filled PDF           │
│  - Summary report       │
└─────────────────────────┘
```

---

## 🧠 Intelligent Field Mapping

The system uses **automatic fuzzy matching** to map PDF fields to person data:

### Example Mappings

| PDF Field Name | Neo4j Property | Match Type |
|----------------|----------------|------------|
| `Patient_Name` | `name` | Pattern match |
| `Email_Address` | `mailid` | Pattern match |
| `Phone_Number` | `phoneno` | Pattern match |
| `DOB` | `dob` | Exact match |
| `Street_Address` | `address` | Pattern match |

### Supported Field Patterns

- **Name**: name, fullname, personname, patientname
- **Email**: email, mailid, emailaddress, mail
- **Phone**: phone, phoneno, phonenumber, telephone, mobile
- **Address**: address, street, addr, streetaddress
- **City**: city, town
- **State**: state, province
- **Zip**: zip, zipcode, postalcode, pincode
- **DOB**: dob, dateofbirth, birthdate
- **Gender**: gender, sex
- **Insurance**: insurance, insuranceno

---

## 📁 Project Structure

```
PDF-FILL/
├── integrated_pipeline.py      # Main orchestrator
├── pipeline_utils.py            # Automatic field mapping logic
├── fill_pdf_from_json.py        # PDF filling utility
├── pipeline_config.yaml         # Configuration
├── requirements.txt             # Python dependencies
├── test_integration.py          # Test suite
│
├── cidc/                        # PDF extraction module
│   ├── extract_pdf_fields.py
│   └── visualize_fields.py
│
├── cidc-8/                      # Neo4j RAG pipeline
│   ├── domain_rag_pipeline_lite.py
│   ├── import_excel_to_neo4j.py
│   ├── sample.xlsx              # Sample person data
│   └── config.yaml
│
├── output/                      # Generated outputs
│   └── run_YYYYMMDD_HHMMSS/
│       ├── *_fields.json
│       ├── *_fields_highlighted.png
│       ├── *_enriched.json
│       ├── *_FILLED.pdf
│       └── EXECUTION_SUMMARY.md
│
├── docker-compose.yml           # Neo4j setup
└── setup_neo4j.bat             # Neo4j startup script
```

---

## ⚙️ Configuration

Edit `pipeline_config.yaml` to customize:

```yaml
# Neo4j connection
neo4j:
  enabled: true
  uri: "bolt://localhost:7687"
  user: "neo4j"
  password: "password123"

# Pipeline behavior
pipeline:
  auto_mode: false              # Skip confirmations
  generate_visualization: true  # Create PNG files

# Optional manual field mapping (automatic mapping is default)
field_mapping:
  Name: "name"
  Email: "mailid"
  Phone: "phoneno"
```

---

## 🗄️ Neo4j Setup

### Access Neo4j Browser

- **URL**: http://localhost:7474
- **Username**: `neo4j`
- **Password**: `password123`

### Sample Data

The `sample.xlsx` file contains example persons:
- sumathi
- janani

Import using:
```bash
cd cidc-8
python import_excel_to_neo4j.py
```

### Add Your Own Data

**Option 1: Via Neo4j Browser**
```cypher
CREATE (p:Person {
  name: "john_doe",
  email: "john@example.com",
  phone: "1234567890",
  address: "123 Main St",
  city: "New York",
  state: "NY",
  zip: "10001"
})
```

**Option 2: Via Excel**
Add rows to `cidc-8/sample.xlsx` and run the import script.

---

## 📊 Output Files

Each pipeline run creates a timestamped directory with:

1. **`*_fields.json`** - Extracted form fields with metadata
2. **`*_fields_highlighted.png`** - Visual field map (color-coded)
3. **`*_enriched.json`** - Fields + person data from Neo4j
4. **`*_FILLED.pdf`** - Completed PDF with filled fields
5. **`EXECUTION_SUMMARY.md`** - Pipeline execution report

### Enriched JSON Example

```json
{
  "pages": [{
    "fields": [{
      "key": "Name",
      "type": "Text",
      "extracted_value": "John Doe",
      "data_source": "neo4j_auto_mapped"
    }]
  }],
  "enrichment_metadata": {
    "fields_enriched": 7,
    "person_data_found": true
  }
}
```

---

## 🧪 Testing

Run the test suite:

```bash
python test_integration.py
```

**Expected Output:**
```
✅ PASS: Configuration Loading
✅ PASS: Dependency Validation
✅ PASS: Neo4j Connection
✅ PASS: PDF Extraction
✅ PASS: Data Mapping Logic
✅ PASS: Output Directory

Results: 6/6 tests passed
🎉 All tests passed!
```

---

## 💡 Usage Examples

### Example 1: Patient Intake Form

```bash
python integrated_pipeline.py patient_form.pdf --person john_doe
```

**Output:**
- Extracts all form fields
- Retrieves John Doe's data from Neo4j
- Maps data to appropriate fields
- Generates filled PDF

### Example 2: Employment Application

```bash
python integrated_pipeline.py employment_app.pdf --person jane_smith --auto
```

**Output:**
- Auto mode skips confirmations
- Works with any PDF structure
- Automatic field mapping

### Example 3: Custom Configuration

```bash
python integrated_pipeline.py form.pdf --person alex_jones --config custom_config.yaml
```

---

## 🔍 Command-Line Options

### integrated_pipeline.py

```bash
python integrated_pipeline.py <pdf_path> --person <name> [options]
```

**Required:**
- `pdf_path` - Path to input PDF file
- `--person <name>` - Person name (must exist in Neo4j)

**Optional:**
- `--auto` - Skip interactive confirmations
- `--config <path>` - Custom configuration file

### fill_pdf_from_json.py

```bash
python fill_pdf_from_json.py <pdf_path> <enriched_json> <output_pdf>
```

**Arguments:**
- `pdf_path` - Original PDF template
- `enriched_json` - JSON with extracted values
- `output_pdf` - Output path for filled PDF

---

## 🛠️ Troubleshooting

### Docker Not Running

**Error:** `ERROR: Docker is not running!`

**Solution:** Start Docker Desktop and run `setup_neo4j.bat`

### Neo4j Connection Failed

**Error:** `[Warning] Neo4j connection failed`

**Solution:**
1. Check if Neo4j is running: `docker ps`
2. Verify credentials in `pipeline_config.yaml`
3. Ensure port 7687 is not blocked

### Person Not Found

**Error:** `Person 'xyz' not found in Neo4j`

**Solution:** 
- Import sample data: `python cidc-8/import_excel_to_neo4j.py`
- Or add person via Neo4j Browser
- Verify person exists: `MATCH (p:Person {name: 'xyz'}) RETURN p`

### Missing Dependencies

**Error:** `ModuleNotFoundError: No module named 'xyz'`

**Solution:** `pip install -r requirements.txt`

---

## 🎨 Field Visualization

The PNG visualization uses color coding:

- 🔵 **Blue** - Text fields
- 🔴 **Red** - Buttons/Checkboxes
- 🟢 **Green** - Dropdowns/Choice fields
- 🟣 **Purple** - Signature fields
- 🟠 **Orange** - Unknown types

---

## 📈 Performance

Typical execution times (CPU):
- PDF Extraction: 1-2 seconds
- Visualization: 2-3 seconds
- RAG Pipeline: 10-30 seconds
- Data Mapping: <1 second

**Total:** ~15-35 seconds per form

---

## 🔐 Security Notes

- Default Neo4j password is `password123` - **change in production**
- Neo4j ports (7474, 7687) exposed on localhost only
- No external API calls - all processing is local

---

## 📝 Requirements

```
PyMuPDF>=1.23.0
Pillow>=10.0.0
transformers>=4.30.0
torch>=2.0.0
neo4j>=5.0.0
PyYAML>=6.0
sentence-transformers>=2.2.0
```

---

## 🤝 Contributing

To add support for new field types:

1. Edit `auto_map_field()` in `pipeline_utils.py`
2. Add new patterns to `field_patterns` dictionary
3. Add corresponding properties to Neo4j Person nodes
4. Run tests: `python test_integration.py`

---

## 📄 License

Educational purposes

---

## 🆘 Support

For issues:
1. Check the troubleshooting section above
2. Review `EXECUTION_SUMMARY.md` in output directory
3. Verify Neo4j data: http://localhost:7474
4. Run tests: `python test_integration.py`

---

## 🎯 Key Advantages

### 1. **Zero Configuration**
- No manual field mapping needed
- Works out-of-the-box with any PDF

### 2. **Intelligent Matching**
- Handles field name variations automatically
- Fuzzy matching for flexibility

### 3. **Extensible**
- Easy to add new field patterns
- Supports custom configurations

### 4. **Production Ready**
- Comprehensive error handling
- Full test coverage
- Detailed logging

---

**Built with:** PyMuPDF • Pillow • Transformers • Neo4j • PyYAML

**Happy form filling! 🚀**
