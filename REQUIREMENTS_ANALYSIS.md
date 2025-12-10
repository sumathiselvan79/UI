# DocuMind - Required Process vs Current Implementation

## REQUIRED 5-STEP PROCESS

### Step 1: Upload PDF & Generate Hash
**Required**:
- Upload PDF file
- Display PDF contents in viewer
- Generate unique hash key for PDF
- Identify domain (e.g., Healthcare, Finance, Legal)
- Store hash + domain for caching

**Current Status**: ❌ Missing
- ✓ PDF upload works
- ✗ No hash generation
- ✗ No domain identification
- ✗ No caching mechanism

---

### Step 2: Extract Fields with Checkbox
**Required**:
- Click "Extract" button
- Extract all fields from PDF
- Display as checklist with checkboxes
- Allow select/deselect individual fields

**Current Status**: ✓ Partially Working
- ✓ Extract button works
- ✓ Fields displayed with checkboxes
- ✗ No confirmation mechanism

---

### Step 3: Confirm Fields & Fetch from Neo4j
**Required**:
- User selects specific fields
- User confirms field selection
- System fetches data from Neo4j for the selected fields based on person name
- Track confirmation count for each PDF + person + field combo

**Current Status**: ❌ Missing
- ✗ No field confirmation step
- ✗ No Neo4j integration
- ✗ No confirmation tracking
- ✗ Fields are never "locked in"

---

### Step 4: Fill PDF with Neo4j Data
**Required**:
- System uses selected fields from Step 3
- Queries Neo4j for data matching those fields
- Automatically fills PDF fields with Neo4j data
- Shows filled PDF content inline in the same upload area

**Current Status**: ❌ Missing
- ✗ No Neo4j integration
- ✗ No automatic field filling
- ✗ PDF fills with mock person data (wrong approach)
- ✗ No inline display of filled PDF

---

### Step 5: Edit & Download Filled PDF
**Required**:
- Show filled PDF in the upload area (editable)
- Allow user to make edits if needed
- Download filled PDF

**Current Status**: ❌ Missing
- ✗ No inline PDF editing
- ✗ Download functionality broken
- ✗ No way to view filled PDF before download

---

## SPECIAL RULE: 4x CONFIRMATION CACHING

**Required**:
- If same PDF (same hash) + same person + same fields are confirmed 3 times already
- 4th time: Skip Steps 2 & 3 (no Extract, no Select)
- Auto-fill with previously confirmed fields
- Jump directly to Step 5 (Edit & Download)

**Current Status**: ❌ Not Implemented

---

## COMPARISON TABLE

| Requirement | Current | Status | Notes |
|------------|---------|--------|-------|
| PDF Upload | ✓ | Working | - |
| Hash Generation | ✗ | Missing | Need SHA256 of PDF content |
| Domain Identification | ✗ | Missing | Need to analyze PDF structure |
| Field Extraction | ✓ | Working | Mostly correct |
| Field Checkboxes | ✓ | Working | - |
| Field Confirmation | ✗ | Missing | Need explicit "Confirm" step |
| Neo4j Integration | ✗ | Missing | Critical feature |
| Confirmation Tracking | ✗ | Missing | Cache per PDF+Person+Fields |
| Auto-fill on 4x | ✗ | Missing | Skip steps for repeated workflows |
| Inline PDF Editing | ✗ | Missing | Replace download-only approach |
| Filled PDF Display | ✗ | Missing | Show in same upload area |
| Download Functionality | ✗ | Broken | Currently not working |

---

## REQUIRED CHANGES

### Backend (Python/FastAPI)

1. **PDF Hash Service**
   ```
   POST /api/pdf/hash
   - Calculate SHA256 hash of uploaded PDF
   - Store hash + metadata
   - Return hash + domain
   ```

2. **Domain Detection**
   ```
   POST /api/pdf/detect-domain
   - Analyze PDF structure
   - Return domain (Healthcare, Finance, Legal, etc.)
   ```

3. **Neo4j Field Lookup**
   ```
   GET /api/fields/from-neo4j?fields=field1,field2&person=john
   - Query Neo4j for matching person data
   - Return values for selected fields
   ```

4. **Confirmation Cache**
   ```
   POST /api/confirmations/track
   - Track field confirmations
   - Return confirmation count
   - Check if auto-fill should trigger (count >= 3)
   ```

### Frontend (React)

1. **New 5-Step Workflow**
   - Step 1: Upload + Show Hash + Domain
   - Step 2: Extract + Select (or skip if cached)
   - Step 3: Confirm Fields
   - Step 4: Search Person + Fill from Neo4j
   - Step 5: Edit Inline + Download

2. **Inline PDF Viewer/Editor**
   - Replace separate PDF viewer
   - Show filled PDF with editable fields
   - Allow direct field editing

3. **Caching UI**
   - Show message if 4x confirmation triggered
   - Auto-complete Steps 2-3
   - Jump to Step 5 directly

### Database (Neo4j)

1. **Person Data Storage**
   - Store person records with all fields
   - Index by name for fast lookup

2. **Field Mapping**
   - Store field definitions
   - Map PDF field names to Neo4j properties

---

## IMPLEMENTATION PRIORITY

### Phase 1 (Critical)
- [ ] PDF hash generation
- [ ] Field confirmation tracking
- [ ] Neo4j basic integration
- [ ] Inline PDF filling (mock data first)

### Phase 2 (Important)
- [ ] Domain identification
- [ ] Neo4j full data retrieval
- [ ] Confirmation caching (3x rule)
- [ ] Inline PDF editor

### Phase 3 (Nice-to-Have)
- [ ] Advanced domain detection
- [ ] Batch processing
- [ ] Field validation rules
- [ ] Audit logging

---

## DECISION NEEDED

The current implementation is significantly different from requirements.

**Options:**

1. **Minimal Changes**: Keep most code, add hash + Neo4j + caching
2. **Full Refactor**: Rebuild with new architecture (recommended)
3. **Hybrid**: Keep PDF extraction, rebuild workflow + Neo4j integration

**Recommended**: Option 2 (Full Refactor) - Will be cleaner and more maintainable

Which approach would you like me to implement?
