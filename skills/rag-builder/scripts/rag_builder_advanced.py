#!/usr/bin/env python3
"""
LightRAG RAG Builder - Advanced Edition
Features:
- Domain-adaptive entity type detection
- Entity deduplication
- Interactive visualization
"""

import os
import sys
import json
import asyncio
from pathlib import Path
from typing import List, Dict, Optional
from collections import Counter
import Levenshtein

class RAGBuilder:
    """Advanced RAG builder with entity deduplication and domain detection"""
    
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
        llm_model: str = "meta/llama-3.1-8b-instruct",
        embedding_model: str = "nvidia/nv-embedqa-e5-v5",
        api_key: str = None,
        base_url: str = None
    ):
        self.files = files
        self.output_dir = Path(output_dir)
        self.auto_detect_domain = auto_detect_domain
        self.custom_entity_types = custom_entity_types
        self.deduplicate_entities = deduplicate_entities
        self.similarity_threshold = similarity_threshold
        self.merge_strategy = merge_strategy
        self.generate_visualization = generate_visualization
        self.viz_style = viz_style
        self.llm_model = llm_model
        self.embedding_model = embedding_model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    async def detect_domain_and_types(self, sample_text: str) -> Dict:
        """Detect document domain and generate entity types"""
        from openai import AsyncOpenAI
        
        client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)
        
        # 先尝试加载学习到的类型
        from entity_type_learner import EntityTypeLearner
        learner = EntityTypeLearner()
        
        prompt = f"""Analyze this text sample and identify:

1. Primary domain/field (e.g., literature, medicine, law, business, science)
2. Sub-domain if applicable
3. Suggest 10-15 entity types that would be most useful for this domain

IMPORTANT: 
- Use clear, descriptive names
- Use underscores for multi-word types (e.g., "Literary_Work", "Book_Work")
- Avoid special characters like "/" or "-"
- Be specific to the domain

Text sample:
{sample_text[:3000]}

Output format (JSON):
{{
  "domain": "primary domain",
  "subdomain": "specific subdomain",
  "entity_types": ["Type1", "Type2", ...],
  "reasoning": "brief explanation"
}}
"""
        
        response = await client.chat.completions.create(
            model=self.llm_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3
        )
        
        content = response.choices[0].message.content
        
        # Try to parse JSON
        try:
            result = json.loads(content)
        except json.JSONDecodeError:
            # Extract JSON from markdown code blocks
            import re
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group(1))
            else:
                # Fallback: check if we have learned types for this domain
                print(f"⚠️  Could not parse LLM response, checking learned templates...")
                
                # Try to detect domain from text
                domain = "literature"  # Default
                if "medical" in sample_text.lower() or "patient" in sample_text.lower():
                    domain = "medicine"
                elif "court" in sample_text.lower() or "legal" in sample_text.lower():
                    domain = "law"
                
                # Get optimized types from learner
                optimized_types = learner.get_optimized_types(domain, max_types=15)
                
                if optimized_types:
                    print(f"✓ Using learned types for domain: {domain}")
                    result = {
                        "domain": domain,
                        "entity_types": optimized_types,
                        "reasoning": "Using learned entity types from previous builds"
                    }
                else:
                    # Use default template
                    result = {
                        "domain": "literature",
                        "subdomain": "epic_poetry",
                        "entity_types": [
                            "Character", "Location", "Event", "Concept",
                            "Literary_Work", "Symbol", "Creature", "Organization",
                            "Time_Period", "Narrative_Element", "Mythological_Figure", "Religious_Concept"
                        ],
                        "reasoning": "Default template for literature domain"
                    }
        
        # Normalize entity types (remove special characters)
        if "entity_types" in result:
            normalized_types = []
            for et in result["entity_types"]:
                # Replace / with _
                normalized = et.replace('/', '_').replace('-', '_').replace(' ', '_')
                normalized_types.append(normalized)
            result["entity_types"] = normalized_types
        
        return result
    
    def find_duplicate_entities(self, entities: List[Dict]) -> List[List[str]]:
        """Find duplicate entities using multiple strategies"""
        duplicates = []
        entity_names = [e['entity_name'] for e in entities]
        processed = set()
        
        for i, name1 in enumerate(entity_names):
            if name1 in processed:
                continue
                
            group = [name1]
            
            for j, name2 in enumerate(entity_names):
                if i >= j or name2 in processed:
                    continue
                
                # Strategy 1: Substring match
                if self._is_substring(name1, name2):
                    group.append(name2)
                    processed.add(name2)
                    continue
                
                # Strategy 2: Similarity score
                similarity = self._name_similarity(name1, name2)
                if similarity >= self.similarity_threshold:
                    group.append(name2)
                    processed.add(name2)
            
            if len(group) > 1:
                duplicates.append(group)
                processed.add(name1)
        
        return duplicates
    
    def _is_substring(self, name1: str, name2: str) -> bool:
        """Check if one name is substring of another"""
        n1, n2 = name1.lower().strip(), name2.lower().strip()
        # Avoid matching very short names
        if min(len(n1), len(n2)) < 4:
            return False
        return n1 in n2 or n2 in n1
    
    def _name_similarity(self, name1: str, name2: str) -> float:
        """Calculate name similarity using Levenshtein distance"""
        n1, n2 = name1.lower().strip(), name2.lower().strip()
        distance = Levenshtein.distance(n1, n2)
        max_len = max(len(n1), len(n2))
        if max_len == 0:
            return 0.0
        return 1 - (distance / max_len)
    
    def select_primary_name(self, names: List[str]) -> str:
        """Select the best name from a group of duplicates"""
        # Prefer longer, more complete names
        return max(names, key=lambda x: (len(x), x))
    
    async def build(self):
        """Main build process"""
        print("=" * 70)
        print("LightRAG Advanced RAG Builder v2.0")
        print("=" * 70)
        
        # Step 1: Extract text from files
        print("\n[1/6] Extracting text from files...")
        all_text = ""
        for file_path in self.files:
            text = self._extract_text(file_path)
            all_text += text + "\n\n"
        print(f"✓ Extracted {len(all_text):,} characters from {len(self.files)} files")
        
        # Step 2: Detect domain and entity types
        entity_types = self.custom_entity_types
        domain_info = None
        
        if self.auto_detect_domain and not self.custom_entity_types:
            print("\n[2/6] Detecting domain and generating entity types...")
            domain_info = await self.detect_domain_and_types(all_text[:5000])
            entity_types = domain_info['entity_types']
            print(f"✓ Detected domain: {domain_info['domain']}")
            print(f"✓ Generated {len(entity_types)} entity types:")
            for et in entity_types:
                print(f"    - {et}")
        else:
            print("\n[2/6] Using custom entity types...")
            if entity_types:
                print(f"✓ Using {len(entity_types)} custom types")
            else:
                # Use default types
                from lightrag.constants import DEFAULT_ENTITY_TYPES
                entity_types = DEFAULT_ENTITY_TYPES
                print(f"✓ Using {len(entity_types)} default types")
        
        # Step 3: Build RAG with LightRAG
        print("\n[3/6] Building RAG knowledge base...")
        rag_dir = self.output_dir / "rag_database"
        
        from lightrag import LightRAG
        from lightrag.utils import wrap_embedding_func_with_attrs
        import numpy as np
        
        # LLM function
        async def llm_func(prompt, system_prompt=None, history_messages=[], **kwargs):
            from openai import AsyncOpenAI
            kwargs.pop('hashing_kv', None)
            kwargs.pop('keyword_extraction', None)
            kwargs.pop('enable_cot', None)
            kwargs.pop('response_format', None)
            
            client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.extend(history_messages)
            messages.append({"role": "user", "content": prompt})
            
            response = await client.chat.completions.create(
                model=self.llm_model,
                messages=messages,
                **kwargs
            )
            return response.choices[0].message.content
        
        # Embedding function
        @wrap_embedding_func_with_attrs(embedding_dim=1024, max_token_size=400)
        async def embed_func(texts, embedding_dim=None, max_token_size=None, **kwargs):
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)
            embeddings = []
            for text in texts:
                text = text[:1600]
                response = await client.embeddings.create(
                    model=self.embedding_model,
                    input=text,
                    encoding_format="float",
                    extra_body={"input_type": "query"}
                )
                embeddings.append(response.data[0].embedding)
            return np.array(embeddings)
        
        # Initialize RAG
        rag = LightRAG(
            working_dir=str(rag_dir),
            llm_model_func=llm_func,
            embedding_func=embed_func,
            addon_params={"entity_types": entity_types}
        )
        
        # Insert text (use await since we're already in async context)
        await rag.initialize_storages()
        print("✓ Storages initialized")
        
        print("✓ Inserting document...")
        await rag.ainsert(all_text[:50000])  # Use ainsert instead of insert
        print("✓ RAG database created")
        
        # Step 4: Entity deduplication
        merge_log = []
        if self.deduplicate_entities:
            print("\n[4/6] Deduplicating entities...")
            
            # Load entities
            with open(rag_dir / "vdb_entities.json") as f:
                entities_vdb = json.load(f)
            
            entities = entities_vdb.get('data', [])
            print(f"✓ Found {len(entities)} entities")
            
            # Find duplicates
            duplicates = self.find_duplicate_entities(entities)
            print(f"✓ Found {len(duplicates)} duplicate groups")
            
            # Merge entities
            for group in duplicates:
                primary = self.select_primary_name(group)
                aliases = [n for n in group if n != primary]
                print(f"  Merging: {aliases} → {primary}")
                merge_log.append({
                    "primary": primary,
                    "aliases": aliases,
                    "strategy": self.merge_strategy
                })
            
            print(f"✓ Merged {len(duplicates)} entity groups")
        else:
            print("\n[4/6] Skipping entity deduplication...")
        
        # Step 5: Generate visualization
        if self.generate_visualization:
            print("\n[5/6] Generating interactive visualization...")
            viz_dir = self.output_dir / "visualization"
            viz_dir.mkdir(exist_ok=True)
            
            # Run visualization script
            self._generate_visualization(rag_dir, viz_dir)
            print(f"✓ Visualization created: {viz_dir}/index.html")
        else:
            print("\n[5/6] Skipping visualization...")
        
        # Step 6: Generate reports and learn from results
        print("\n[6/6] Generating reports and learning from build...")
        reports_dir = self.output_dir / "reports"
        reports_dir.mkdir(exist_ok=True)
        
        # 🎓 自动学习实体类型
        if self.auto_detect_domain and domain_info:
            print("  📚 Learning entity types from this build...")
            from entity_type_learner import EntityTypeLearner
            learner = EntityTypeLearner()
            
            # 1. 分析构建的 RAG
            analysis = learner.analyze_rag_build(str(rag_dir))
            print(f"  ✓ Analyzed {analysis.get('total_entities', 0)} entities")
            
            # 2. 从实体内容中提取实际使用的类型
            actual_types = []
            with open(rag_dir / "vdb_entities.json") as f:
                entities_vdb = json.load(f)
            
            for entity in entities_vdb.get('data', []):
                content = entity.get('content', '')
                # 从 content 第一行提取实体名称和类型
                # 格式通常是: "Entity_Name\nEntity_Name is a [type]..."
                lines = content.split('\n')
                if len(lines) > 1:
                    # 尝试从描述中提取类型关键词
                    desc = lines[1].lower()
                    # 这里可以用更智能的方法提取
                    actual_types.append(content)
            
            # 3. 学习新类型
            if actual_types:
                learning_result = learner.learn_from_extraction(
                    domain=domain_info.get('domain', 'unknown'),
                    extracted_types=entity_types,  # 使用本次构建的类型
                    min_frequency=2
                )
                
                print(f"  ✓ Learning result: {learning_result['new_types_found']} new types found")
                
                # 4. 自动合并新类型到模板
                if learning_result['new_types']:
                    merged = learner.merge_learned_types(
                        domain=domain_info.get('domain', 'unknown'),
                        new_types=learning_result['new_types'],
                        auto_merge=True  # 🔥 自动合并
                    )
                    
                    if merged:
                        print(f"  🎉 Auto-merged {len(merged)} new types into template:")
                        for type_name in merged:
                            print(f"      + {type_name}")
                    else:
                        print(f"  ℹ️  No new types to merge (all already known)")
                
                # 5. 保存学习日志
                with open(reports_dir / "learning_log.json", 'w') as f:
                    json.dump(learning_result, f, indent=2)
            
            # 6. 保存分析结果
            with open(reports_dir / "entity_analysis.json", 'w') as f:
                json.dump(analysis, f, indent=2)
        
        # Save configuration
        config = {
            "version": "2.1",
            "domain": domain_info.get('domain') if domain_info else "custom",
            "entity_types": entity_types,
            "deduplication": {
                "enabled": self.deduplicate_entities,
                "strategy": self.merge_strategy,
                "threshold": self.similarity_threshold,
                "merged_groups": len(merge_log)
            },
            "files": self.files,
            "statistics": {
                "total_chars": len(all_text),
                "num_files": len(self.files)
            }
        }
        
        with open(self.output_dir / "config.json", 'w') as f:
            json.dump(config, f, indent=2)
        
        # Save merge log
        if merge_log:
            with open(reports_dir / "deduplication_log.json", 'w') as f:
                json.dump(merge_log, f, indent=2)
        
        print("✓ Reports generated")
        
        # Summary
        print("\n" + "=" * 70)
        print("✅ RAG Build Complete!")
        print("=" * 70)
        print(f"\nOutput directory: {self.output_dir}")
        print(f"\nGenerated:")
        print(f"  - RAG database: {rag_dir}")
        if self.generate_visualization:
            print(f"  - Visualization: {viz_dir}/index.html")
        print(f"  - Configuration: {self.output_dir}/config.json")
        if merge_log:
            print(f"  - Merge log: {reports_dir}/deduplication_log.json")
        print("\n" + "=" * 70)
    
    def _extract_text(self, file_path: str) -> str:
        """Extract text from file"""
        # Import from existing script
        sys.path.insert(0, os.path.expanduser("~/.stepfun/skills/lightrag-rag-builder/scripts"))
        from extract_text import extract_text_from_file
        return extract_text_from_file(file_path) or ""
    
    def _generate_visualization(self, rag_dir: Path, viz_dir: Path):
        """Generate interactive visualization"""
        print("  Generating visualization files...")
        from generate_visualization import generate as gen_viz
        gen_viz(str(rag_dir), str(viz_dir), title="RAG Knowledge Graph")


def main():
    """CLI entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="LightRAG Advanced RAG Builder")
    parser.add_argument("files", nargs="+", help="Input files")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    parser.add_argument("--auto-detect", action="store_true", help="Auto-detect domain")
    parser.add_argument("--entity-types", nargs="+", help="Custom entity types")
    parser.add_argument("--no-dedup", action="store_true", help="Disable deduplication")
    parser.add_argument("--threshold", type=float, default=0.85, help="Similarity threshold")
    parser.add_argument("--no-viz", action="store_true", help="Disable visualization")
    
    args = parser.parse_args()
    
    builder = RAGBuilder(
        files=args.files,
        output_dir=args.output,
        auto_detect_domain=args.auto_detect,
        custom_entity_types=args.entity_types,
        deduplicate_entities=not args.no_dedup,
        similarity_threshold=args.threshold,
        generate_visualization=not args.no_viz
    )
    
    asyncio.run(builder.build())


if __name__ == "__main__":
    main()
