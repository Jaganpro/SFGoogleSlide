# Google Slides Dynamic Generator

Programmatically generate Google Slides presentations with text replacement, conditional slides, automatic duplication, and data-driven content.

## 🚀 Quick Start

```bash
# Basic usage (simple text replacement)
source venv/bin/activate
python generate_slides_oauth.py

# Advanced usage (dynamic features)
# Option 1: Use example_dynamic_config.json (basic text replacement)
python generate_dynamic_example.py

# Option 2: Use test_config.json (minimal test)
python generate_dynamic_example.py test_config.json

# Option 3: Use duplication_example.json (demonstrates slide duplication)
python generate_dynamic_example.py duplication_example.json

# Option 4: Use your own config
python generate_dynamic_example.py my_config.json
```

---

## ✨ Features

### Basic Features
- ✅ OAuth2 authentication (works with enterprise Google Workspace)
- ✅ Template copying
- ✅ Text placeholder replacement (`{{Title}}` → "Q4 Report")
- ✅ Image insertion from URLs

### Advanced Dynamic Features
- ✅ **Conditional slides** - Include/exclude based on data
- ✅ **Automatic duplication** - Create multiple slides from one template
- ✅ **Tag-based filtering** - Organize slides by category
- ✅ **Per-duplicate data** - Each copy gets different values
- ✅ **Configuration-driven** - Control via JSON files

---

## 📋 Prerequisites

- Python 3.7+
- Google Cloud project with Slides API and Drive API enabled
- OAuth2 credentials (Desktop app type)

---

## 🛠️ Setup

### 1. Google Cloud Setup

**Create OAuth Credentials**:
1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Select or create a project
3. Enable APIs:
   - Google Slides API
   - Google Drive API
4. Click "+ CREATE CREDENTIALS" → "OAuth client ID"
5. Application type: "Desktop app"
6. Download JSON and save as `oauth_credentials_enterprise.json`

### 2. Prepare Your Template

1. Create or open a Google Slides template
2. Add placeholders: `{{Title}}`, `{{Name}}`, `{{Company}}`, etc.
3. (Optional) Add metadata to speaker notes for dynamic features:
   ```
   @tag:sales
   @duplicate
   @condition:budget_data
   ```

### 3. Configure

Edit `.env` file:
```bash
TEMPLATE_PRESENTATION_ID=your_template_id_here
```

---

## 📖 Usage

### Method 1: Basic Generation

**Use when**: Simple text replacement is enough

**Edit** `generate_slides_oauth.py` (lines 299-305):
```python
text_replacements = {
    'Title': 'Q4 Business Review',
    'Subtitle': 'Sales & Growth Report',
    'Name': 'John Doe',
    'Name.Title': 'VP of Sales',
    'Name.Contact': 'john@company.com'
}
```

**Run**:
```bash
python generate_slides_oauth.py
```

### Method 2: Dynamic Generation

**Use when**: You need conditional slides, duplication, or filtering

**Step 1** - Create config file (or use `example_dynamic_config.json`):
```json
{
  "presentation_title": "Q4 Sales Report",
  "template_id": "YOUR_TEMPLATE_ID",

  "slide_filters": {
    "include_tags": ["sales", "executive"],
    "exclude_tags": ["draft"]
  },

  "duplications": [
    {
      "match_title_pattern": "Regional Sales",
      "count": 4,
      "data": [
        {"Region": "North", "Revenue": "$2.5M", "Growth": "15%"},
        {"Region": "South", "Revenue": "$1.8M", "Growth": "22%"},
        {"Region": "East", "Revenue": "$3.1M", "Growth": "35%"},
        {"Region": "West", "Revenue": "$950K", "Growth": "18%"}
      ]
    }
  ],

  "text_replacements": {
    "Title": "Q4 2024 Report",
    "Date": "2025-01-15",
    "Total_Revenue": "$8.35M"
  }
}
```

**Step 2** - Run:
```bash
python generate_dynamic_example.py my_config.json
```

---

## 🏷️ Template Metadata

Add to **speaker notes** in your template slides:

| Directive | Purpose | Example |
|-----------|---------|---------|
| `@tag:name` | Categorize slides | `@tag:sales,executive` |
| `@duplicate` | Mark for duplication | `@duplicate` |
| `@condition:key` | Conditional inclusion | `@condition:budget_data` |
| `@exclude` | Always exclude | `@exclude` |
| `@order:N` | Custom sort order | `@order:5` |

---

## ⚙️ Configuration Reference

### Slide Filters
```json
"slide_filters": {
  "include_tags": ["sales", "executive"],  // Only these tags
  "exclude_tags": ["draft", "technical"]   // Never these tags
}
```

### Conditions
```json
"conditions": {
  "budget_data": true,      // Include slides with @condition:budget_data
  "forecast_data": false    // Exclude slides with @condition:forecast_data
}
```

### Duplications
```json
"duplications": [
  {
    "match_title_pattern": "Team Member",  // Find slides by title (regex)
    "count": 3,                             // Create 3 duplicates
    "data": [                               // Data for each duplicate
      {"Name": "Alice", "Title": "VP Engineering"},
      {"Name": "Bob", "Title": "Director Product"},
      {"Name": "Carol", "Title": "Head of Design"}
    ]
  }
]
```

### Text Replacements
```json
"text_replacements": {
  "Title": "Q4 2024",          // {{Title}} → "Q4 2024"
  "Company": "Acme Corp",      // {{Company}} → "Acme Corp"
  "Revenue": "$8.35M"          // {{Revenue}} → "$8.35M"
}
```

**⚠️ Case Sensitive**: `{{Title}}` ≠ `{{title}}`

---

## 💡 Use Cases

### 1. Sales Report with Regional Slides

**Template**: Add to regional slide notes:
```
@duplicate
@tag:regional
```

**Config**:
```json
{
  "duplications": [
    {
      "match_metadata": {"duplicate": true},
      "count": 4,
      "data": [
        {"Region": "North", "Revenue": "$2.5M", "Growth": "15%"},
        {"Region": "South", "Revenue": "$1.8M", "Growth": "22%"},
        {"Region": "East", "Revenue": "$3.1M", "Growth": "35%"},
        {"Region": "West", "Revenue": "$950K", "Growth": "18%"}
      ]
    }
  ]
}
```

### 2. Team Roster

**Template**: Create "Team Member" slide with:
- `{{Name}}`
- `{{Name.Title}}`
- `{{Name.Contact}}`

Add to notes: `@duplicate`

**Config**:
```json
{
  "duplications": [
    {
      "match_title_pattern": "Team Member",
      "count": 5,
      "data": [
        {
          "Name": "Alice Johnson",
          "Name.Title": "VP of Engineering",
          "Name.Contact": "alice@company.com"
        },
        // ... more team members
      ]
    }
  ],
  "advanced": {
    "delete_template_slides": true  // Remove original template slide
  }
}
```

### 3. Conditional Quarterly Report

**Template**: Add to budget slide notes:
```
@condition:budget_available
@tag:finance
```

**Config**:
```json
{
  "conditions": {
    "budget_available": true,      // Include budget slide
    "forecast_available": false    // Exclude forecast slide
  },
  "slide_filters": {
    "include_tags": ["finance", "summary"]
  }
}
```

---

## 📁 Project Structure

```
SFGoogleSlide/
├── generate_slides_oauth.py          # Basic generator
├── generate_dynamic_example.py       # Advanced generator
├── slide_manager.py                  # Core functions
├── analyze_template.py               # Template analyzer utility
├── config.py                         # Config loader
├── .env                              # Environment variables
├── oauth_credentials_enterprise.json # OAuth credentials
├── token.pickle                      # Saved auth token
├── example_dynamic_config.json       # Full example config
├── test_config.json                  # Simple test config
├── requirements.txt                  # Dependencies
└── venv/                             # Virtual environment
```

---

## 🔍 Analyzing Your Template

Before generating, analyze your template:

```bash
python analyze_template.py
```

**Output**:
```
Slide 1:
  Title: {{Title}}
  Notes: @tag:intro @order:1
  Metadata: {'tag': 'intro', 'order': 1}

Slide 2:
  Title: Regional Sales
  Notes: @duplicate @tag:sales
  Metadata: {'duplicate': True, 'tag': 'sales'}
```

---

## 🐛 Troubleshooting

### "Template not found"
**Solution**: Share template with your Google account
1. Open template in Google Slides
2. Click Share → Add your email address

### Placeholders not replaced
**Solution**: Check case sensitivity
- ✅ Template: `{{Title}}`, Config: `"Title": "value"`
- ❌ Template: `{{Title}}`, Config: `"title": "value"`

### Slides not filtered
**Solution**: Add metadata to speaker notes
1. Open template → View → Show speaker notes
2. Add `@tag:sales` to slide notes

### Blank presentation / All slides deleted
**Solution**: Check slide_filters and duplications in config
- **Problem**: Config has `"include_tags": ["sales"]` but template slides have no tags
- **Fix**: Set `"include_tags": []` (empty array) to include all slides
- **Tip**: Use `python analyze_template.py` to check if slides have metadata
- **Tip**: Start with `test_config.json` or `example_dynamic_config.json` which have safe defaults

### Authentication expired
**Solution**: Delete token and re-authenticate
```bash
rm token.pickle
python generate_slides_oauth.py
```

---

## 📚 API Functions

### Slide Analysis
```python
from slide_manager import get_slides_with_metadata

slides = get_slides_with_metadata(slides_service, presentation_id)
# Returns: List of slides with title, notes, metadata
```

### Slide Deletion
```python
from slide_manager import delete_slides

delete_slides(slides_service, presentation_id, [slide_id1, slide_id2])
```

### Slide Duplication
```python
from slide_manager import duplicate_slide_multiple_times

new_ids = duplicate_slide_multiple_times(
    slides_service, presentation_id, slide_id,
    count=3,
    data_list=[
        {"Name": "Alice", "Title": "VP"},
        {"Name": "Bob", "Title": "Director"},
        {"Name": "Carol", "Title": "Manager"}
    ]
)
```

### Slide Filtering
```python
from slide_manager import filter_slides_by_tags

keeps, deletes = filter_slides_by_tags(
    slides,
    include_tags=["sales"],
    exclude_tags=["draft"]
)
```

---

## 🎓 Best Practices

### 1. Template Organization
- Use descriptive placeholders: `{{Region_Name}}` not `{{x}}`
- Add metadata to all slides you might want to filter
- Group related slides with same tags

### 2. Configuration Management
- Create separate configs for different use cases
- Use version control (git) for configs
- Document placeholder names in template notes

### 3. Testing
- Always test with `analyze_template.py` first
- Start simple, add complexity gradually
- Keep a working test config (`test_config.json`)

### 4. Performance
- Batch operations handled automatically
- Limit duplications to < 50 slides
- Use specific filters to reduce processing

---

## 🔐 Security

- OAuth token in `token.pickle` - keep private
- `.env` file contains IDs - don't commit to git
- Credentials files in `.gitignore`
- Never share authentication files

---

## 📝 Examples Included

- **`test_config.json`** - Minimal working example (basic text replacement only)
- **`example_dynamic_config.json`** - Safe defaults with documented options (works out-of-the-box)
- **`duplication_example.json`** - Demonstrates slide duplication feature (duplicates "Agenda" slides)

---

## 🤝 Support

**Common Issues**:
1. Template not accessible → Check sharing settings
2. Authentication errors → Delete `token.pickle` and re-auth
3. Placeholders not replaced → Verify case sensitivity
4. No slides filtered → Add metadata to speaker notes
5. Blank presentation → Check `include_tags` is empty `[]` in config

**Testing**:
```bash
# Analyze your template
python analyze_template.py

# Test with simple config
python generate_dynamic_example.py test_config.json
```

---

## 📄 License

Internal tool for Salesforce use.

---

**Made with ❤️ for efficient presentation generation**
