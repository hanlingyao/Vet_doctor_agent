# modules/rag_store.py
import os
from typing import List

# WebBaseLoader warns without a User-Agent; use a generic client name.
os.environ.setdefault("USER_AGENT", "vet-triage-agent/0.1")

from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

def build_vectorstore(urls: List[str], persist_dir="vet_db",
                      chunk_size=600, chunk_overlap=80,
                      embedding_model="sentence-transformers/all-MiniLM-L6-v2"):
    docs = WebBaseLoader(urls).load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks = splitter.split_documents(docs)
    embedding = HuggingFaceEmbeddings(model_name=embedding_model)

    vs = Chroma.from_documents(
        documents=chunks,
        embedding=embedding,
        persist_directory=persist_dir
    )
    return vs, chunks

def load_vectorstore(persist_dir="vet_db",
                     embedding_model="sentence-transformers/all-MiniLM-L6-v2"):
    """Open a previously built index (see scripts/build_index.py)."""
    embedding = HuggingFaceEmbeddings(model_name=embedding_model)
    return Chroma(persist_directory=persist_dir, embedding_function=embedding)

def get_retriever(vectorstore, k=4):
    return vectorstore.as_retriever(search_kwargs={"k": k})
