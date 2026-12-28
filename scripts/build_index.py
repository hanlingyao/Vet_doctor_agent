"""Build (or rebuild) the Chroma knowledge base from the curated vet sources.

Usage:
    python scripts/build_index.py            # build into ./vet_db (skips if it exists)
    python scripts/build_index.py --rebuild  # delete and rebuild
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.config import KNOWLEDGE_BASE_URLS, Settings  # noqa: E402
from modules.rag_store import build_vectorstore  # noqa: E402


def main():
    settings = Settings()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--persist-dir", default=settings.persist_dir)
    parser.add_argument("--rebuild", action="store_true", help="delete any existing index first")
    args = parser.parse_args()

    persist = Path(args.persist_dir)
    if persist.exists() and any(persist.iterdir()):
        if not args.rebuild:
            print(f"Index already exists at {persist}/ - pass --rebuild to recreate it.")
            return
        shutil.rmtree(persist)

    print(f"Fetching {len(KNOWLEDGE_BASE_URLS)} sources and building index at {persist}/ ...")
    _, chunks = build_vectorstore(
        KNOWLEDGE_BASE_URLS,
        persist_dir=str(persist),
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        embedding_model=settings.embedding_model,
    )
    print(f"Done: {len(chunks)} chunks indexed.")


if __name__ == "__main__":
    main()
