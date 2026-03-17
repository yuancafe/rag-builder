#!/usr/bin/env python3
"""
LightRAG RAG Builder — Simple version (legacy).
For the full-featured builder, use rag_builder_advanced.py.
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List

from lightrag import LightRAG, QueryParam
from extract_text import extract_text_from_file


def get_files_from_paths(paths: List[str]) -> List[str]:
    """Expand paths to list of files (handles directories and globs)."""
    import glob as _glob

    files = []
    for path in paths:
        if os.path.isfile(path):
            files.append(path)
        elif os.path.isdir(path):
            for root, _, filenames in os.walk(root):
                for filename in filenames:
                    files.append(os.path.join(root, filename))
        elif "*" in path:
            files.extend(_glob.glob(path))
    return files


def build_rag(input_paths: List[str], output_dir: str = "./rag_output"):
    """Build RAG from input files."""
    files = get_files_from_paths(input_paths)
    print(f"Found {len(files)} files to process")

    if not files:
        raise ValueError("No files found to process")

    rag = LightRAG(working_dir=output_dir)

    for file_path in files:
        print(f"Processing: {file_path}")
        content = extract_text_from_file(file_path)
        if content and content.strip():
            rag.insert(content)
            print(f"  ✓ Inserted {len(content)} characters")
        else:
            print(f"  ✗ No content extracted")

    print(f"\nRAG database saved to: {output_dir}")
    return rag


def query_rag(working_dir: str, query: str, mode: str = "hybrid") -> str:
    """Query existing RAG database."""
    rag = LightRAG(working_dir=working_dir)
    return rag.query(query, param=QueryParam(mode=mode))


def main():
    parser = argparse.ArgumentParser(description="LightRAG RAG Builder (simple)")
    sub = parser.add_subparsers(dest="command")

    bp = sub.add_parser("build", help="Build RAG from files")
    bp.add_argument("files", nargs="+", help="Input files or directories")
    bp.add_argument("-o", "--output", default="./rag_output", help="Output directory")

    qp = sub.add_parser("query", help="Query existing RAG")
    qp.add_argument("working_dir", help="RAG working directory")
    qp.add_argument("query", help="Query string")
    qp.add_argument("--mode", default="hybrid", choices=["naive", "local", "global", "hybrid"])

    args = parser.parse_args()

    if args.command == "build":
        build_rag(args.files, args.output)
    elif args.command == "query":
        print(query_rag(args.working_dir, args.query, args.mode))
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
