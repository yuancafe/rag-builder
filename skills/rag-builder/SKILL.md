---
name: rag-builder
description: "Build advanced RAG (Retrieval-Augmented Generation) knowledge bases with entity deduplication, domain-adaptive entity types, and interactive visualization. Supports multiple file inputs (PDF, DOCX, EPUB, MOBI, AZW3, PPTX, XLSX, MD, TXT, JSON, and 30+ more), automatic entity merging, and customizable entity schemas."
user-invocable: true
version: "2.2"
---

# RAG Builder - Advanced Edition

Build production-ready RAG knowledge bases with advanced features:
- 🔄 **Entity Deduplication**: Automatically merge similar entities (e.g., "Dante" + "Dante Alighieri")
- 🎯 **Domain-Adaptive Types**: Auto-generate entity types based on document domain
- 📊 **Interactive Visualization**: Built-in web-based graph explorer
- 🚀 **Multi-file Support**: Process multiple documents into unified knowledge base

## When to Use

- Build RAG systems with clean, deduplicated entities
- Extract domain-specific entity types automatically
- Create interactive knowledge graphs from documents
- Merge multiple documents into unified knowledge base

## Core Features

### 1. Entity Deduplication

**Problem**: "Dante", "Dante Alighieri", "Alighieri" treated as separate entities

**Solution**: Automatic entity merging using:
- Name similarity (Levenshtein distance)
- Alias detection
- Context-based disambiguation
- Manual merge API

**Example**:
```python
# Before: 3 separate entities
- Dante (5 connections)
- Dante Alighieri (12 connections)
- Alighieri (2 connections)

# After: 1 merged entity
- Dante Alighieri (19 connections)
  Aliases: ["Dante", "Alighieri"]
```

### 2. Domain-Adaptive Entity Types

**Problem**: Fixed entity types don't fit all domains

**Solution**: LLM-powered entity type generation

**Workflow**:
1. Analyze document sample
2. Identify domain (literature, medicine, law, etc.)
3. Generate domain-specific entity types
4. Extract entities with custom schema

**Example Domains**:

**Literature** (Divine Comedy):
```python
["Character", "Location", "Event", "Concept", 
 "Literary_Work", "Symbol", "Creature", "Organization"]
```

**Medical**:
```python
["Disease", "Symptom", "Treatment", "Drug", "Anatomy",
 "Procedure", "Test", "Pathogen", "Gene"]
```

**Legal**:
```python
["Law", "Case", "Court", "Judge", "Party", 
 "Legal_Concept", "Statute", "Precedent"]
```

**Business**:
```python
["Company", "Product", "Person", "Technology",
 "Market", "Strategy", "Metric", "Event"]
```

### 3. Interactive Visualization

**Features**:
- Click nodes to see descriptions
- Search and filter entities
- Explore relationships
- Export to various formats

**Auto-generated**:
- HTML interactive viewer
- Static network diagrams
- Entity statistics report

## Usage

### Quick Start

```python
from lightrag_builder import RAGBuilder

# Initialize with auto-detection
builder = RAGBuilder(
    files=["document.pdf"],
    output_dir="./my_rag",
    auto_detect_domain=True,      # Auto-generate entity types
    deduplicate_entities=True,     # Merge similar entities
    generate_visualization=True    # Create interactive viewer
)

# Build RAG
builder.build()

# Results:
# - ./my_rag/rag_database/      (RAG data)
# - ./my_rag/visualization/     (Interactive viewer)
# - ./my_rag/report.md          (Statistics)
```

### Advanced Configuration

```python
builder = RAGBuilder(
    files=["doc1.pdf", "doc2.txt", "doc3.md"],
    output_dir="./my_rag",
    
    # Entity Type Configuration
    auto_detect_domain=True,
    custom_entity_types=["Custom_Type_1", "Custom_Type_2"],
    min_entity_types=8,
    max_entity_types=15,
    
    # Deduplication Settings
    deduplicate_entities=True,
    similarity_threshold=0.85,
    merge_strategy="smart",  # "smart", "aggressive", "conservative"
    
    # Visualization
    generate_visualization=True,
    viz_style="enhanced",  # "basic", "enhanced", "academic"
    
    # API Configuration
    llm_model="meta/llama-3.1-8b-instruct",
    embedding_model="nvidia/nv-embedqa-e5-v5",
    api_key=os.environ["OPENAI_API_KEY"],
    base_url="https://integrate.api.nvidia.com/v1"
)

builder.build()
```

## Workflow Details

### Step 1: Domain Detection

```python
# Analyze document sample
sample = extract_text(files[0])[:5000]

# LLM prompt:
"""
Analyze this text and identify:
1. Primary domain (e.g., literature, medicine, law)
2. Key entity types that would be useful
3. Suggested entity type list (8-15 types)

Text: {sample}
"""

# Output:
{
  "domain": "literature",
  "suggested_types": [
    "Character", "Location", "Event", "Concept",
    "Literary_Work", "Symbol", "Creature", "Organization"
  ]
}
```

### Step 2: Entity Extraction

```python
# Use detected types in extraction prompt
rag = LightRAG(
    working_dir=output_dir,
    addon_params={
        "entity_types": detected_types
    }
)

# Extract entities
rag.insert(text)
```

### Step 3: Entity Deduplication

```python
# Find similar entities
duplicates = find_duplicate_entities(
    entities=all_entities,
    threshold=0.85
)

# Example duplicates found:
[
    ["Dante", "Dante Alighieri"],
    ["Virgil", "Virgilius", "Publius Vergilius Maro"],
    ["Hell", "Inferno"]
]

# Merge entities
for group in duplicates:
    primary = select_primary_name(group)
    aliases = [n for n in group if n != primary]
    
    merge_entities(
        target=primary,
        sources=aliases,
        strategy="smart"
    )
```

### Step 4: Generate Visualization

```python
# Create interactive viewer
generate_visualization(
    rag_dir=output_dir,
    style="enhanced",
    features=[
        "entity_descriptions",
        "text_snippets",
        "relationship_explorer",
        "search_filter",
        "statistics_panel"
    ]
)

# Output:
# - visualization/index.html
# - visualization/graph_data.json
# - visualization/entity_details.json
```

## Entity Deduplication Algorithms

### Algorithm 1: Name Similarity

```python
def calculate_similarity(name1, name2):
    # Levenshtein distance
    distance = levenshtein(name1.lower(), name2.lower())
    max_len = max(len(name1), len(name2))
    similarity = 1 - (distance / max_len)
    return similarity

# Example:
similarity("Dante", "Dante Alighieri")  # 0.47
similarity("Virgil", "Virgilius")       # 0.78
```

### Algorithm 2: Substring Matching

```python
def is_substring_match(name1, name2):
    # Check if one is substring of other
    n1, n2 = name1.lower(), name2.lower()
    return n1 in n2 or n2 in n1

# Example:
is_substring_match("Dante", "Dante Alighieri")  # True
is_substring_match("Virgil", "Virgilius")       # False
```

### Algorithm 3: Context-Based

```python
def context_similarity(entity1, entity2):
    # Compare entity descriptions
    desc1 = entity1.description
    desc2 = entity2.description
    
    # Use embedding similarity
    emb1 = embed(desc1)
    emb2 = embed(desc2)
    
    return cosine_similarity(emb1, emb2)

# Example:
# "Dante" description: "poet and narrator..."
# "Dante Alighieri" description: "poet and narrator of Divine Comedy..."
# Similarity: 0.95 → Merge!
```

### Merge Strategies

**Conservative** (threshold=0.90):
- Only merge very similar names
- Fewer false positives
- May miss some duplicates

**Smart** (threshold=0.85, default):
- Balance precision and recall
- Use multiple signals
- Recommended for most cases

**Aggressive** (threshold=0.75):
- Merge more aggressively
- May create false positives
- Useful for noisy data

## Domain Detection Examples

### Example 1: Literature

**Input**: Divine Comedy text

**Detected Domain**: Literature / Epic Poetry

**Generated Types**:
```python
[
    "Character",        # Dante, Virgil, Beatrice
    "Location",         # Hell, Limbo, Paradise
    "Event",            # Journey, Descent, Encounter
    "Concept",          # Sin, Virtue, Love
    "Literary_Work",    # Divine Comedy, Inferno
    "Symbol",           # Gates, Rivers, Stars
    "Creature",         # Demons, Angels, Beasts
    "Organization"      # Church, Orders
]
```

### Example 2: Medical Research

**Input**: Clinical trial paper

**Detected Domain**: Medicine / Clinical Research

**Generated Types**:
```python
[
    "Disease",          # COVID-19, Diabetes
    "Symptom",          # Fever, Cough
    "Treatment",        # Therapy, Intervention
    "Drug",             # Medication names
    "Anatomy",          # Organs, tissues
    "Procedure",        # Surgery, test
    "Biomarker",        # Lab values
    "Patient_Group",    # Demographics
    "Outcome"           # Results, endpoints
]
```

### Example 3: Legal Document

**Input**: Court case

**Detected Domain**: Law / Litigation

**Generated Types**:
```python
[
    "Case",             # Case names
    "Court",            # Supreme Court, etc.
    "Judge",            # Justices
    "Party",            # Plaintiff, defendant
    "Law",              # Statutes
    "Legal_Concept",    # Precedent, doctrine
    "Statute",          # USC sections
    "Precedent",        # Prior cases
    "Legal_Action"      # Motion, appeal
]
```

## API Reference

### RAGBuilder Class

```python
class RAGBuilder:
    def __init__(
        self,
        files: List[str],
        output_dir: str,
        auto_detect_domain: bool = True,
        custom_entity_types: List[str] = None,
        deduplicate_entities: bool = True,
        similarity_threshold: float = 0.85,
        merge_strategy: str = "smart",
        generate_visualization: bool = True,
        viz_style: str = "enhanced",
        llm_model: str = "gpt-4o-mini",
        embedding_model: str = "text-embedding-3-small",
        api_key: str = None,
        base_url: str = None
    )
    
    def build(self) -> BuildResult
    def detect_domain(self) -> DomainInfo
    def extract_entities(self) -> List[Entity]
    def deduplicate(self) -> DeduplicationResult
    def visualize(self) -> VisualizationResult
```

### Utility Functions

```python
# Merge entities manually
merge_entities(
    rag_dir="./my_rag",
    target="Dante Alighieri",
    sources=["Dante", "Alighieri"],
    strategy="smart"
)

# Detect domain
domain_info = detect_document_domain(
    text=sample_text,
    llm_model="gpt-4o-mini"
)

# Generate entity types
entity_types = generate_entity_types(
    domain="literature",
    num_types=10,
    llm_model="gpt-4o-mini"
)

# Create visualization
create_interactive_viz(
    rag_dir="./my_rag",
    output_dir="./viz",
    style="enhanced"
)
```

## Output Structure

```
my_rag/
├── rag_database/
│   ├── vdb_entities.json           # Entity vectors
│   ├── vdb_relationships.json      # Relationship vectors
│   ├── graph_*.graphml             # Knowledge graph
│   ├── kv_store_*.json             # Key-value stores
│   └── entity_aliases.json         # Merged entity aliases
├── visualization/
│   ├── index.html                  # Interactive viewer
│   ├── graph_data.json             # Graph data
│   ├── entity_details.json         # Entity details
│   └── statistics.html             # Statistics dashboard
├── reports/
│   ├── build_report.md             # Build summary
│   ├── entity_types.json           # Detected types
│   ├── deduplication_log.json      # Merge history
│   └── statistics.json             # Metrics
└── config.json                     # Build configuration
```

## Configuration File

```json
{
  "version": "2.0",
  "domain": "literature",
  "entity_types": [
    "Character", "Location", "Event", "Concept",
    "Literary_Work", "Symbol", "Creature", "Organization"
  ],
  "deduplication": {
    "enabled": true,
    "strategy": "smart",
    "threshold": 0.85,
    "merged_entities": {
      "Dante Alighieri": ["Dante", "Alighieri"],
      "Virgil": ["Virgilius"]
    }
  },
  "statistics": {
    "total_entities": 180,
    "unique_entities": 150,
    "merged_groups": 15,
    "entity_type_distribution": {
      "Character": 45,
      "Location": 30,
      "Concept": 25,
      ...
    }
  }
}
```

## Best Practices

### 1. Domain Detection
- Use representative text samples (5000+ chars)
- Review suggested entity types before building
- Combine auto-detection with domain expertise

### 2. Entity Deduplication
- Start with "smart" strategy
- Review merge suggestions before applying
- Keep merge history for rollback

### 3. Visualization
- Use "enhanced" style for presentations
- Use "basic" style for large graphs (500+ nodes)
- Export to PDF for reports

### 4. Multi-file Processing
- Process related documents together
- Use consistent naming conventions
- Merge RAGs from same domain

## Troubleshooting

### Issue: Too many entity types
**Solution**: Set `max_entity_types=10`

### Issue: Entities not merging
**Solution**: Lower `similarity_threshold=0.75`

### Issue: Wrong domain detected
**Solution**: Use `custom_entity_types` instead

### Issue: Visualization too slow
**Solution**: Use `viz_style="basic"` or filter entities

## Examples

See `examples/` directory for:
- `literature_example.py` - Divine Comedy
- `medical_example.py` - Clinical papers
- `legal_example.py` - Court cases
- `business_example.py` - Company docs

## Dependencies

```
lightrag-hku>=0.1.0
networkx>=3.0
scikit-learn>=1.0
python-Levenshtein>=0.20
```

## Version History

**v2.0** (Current):
- Entity deduplication
- Domain-adaptive types
- Interactive visualization
- Multi-file support

**v1.0**:
- Basic RAG building
- Fixed entity types
- Static visualization
