"""
Vector store and hybrid RAG implementation using Chroma + BM25.
Provides semantic and keyword search with Reciprocal Rank Fusion (RRF).
"""

import os
import pickle
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
from rank_bm25 import BM25Okapi
from backend.config import CHROMA_PERSIST_DIR, BM25_INDEX_PATH, EMBEDDING_MODEL_NAME


# Global variables for lazy loading
_embedding_model = None
_chroma_client = None
_chroma_collection = None
_bm25_index = None
_bm25_documents = []  # Store documents for BM25


def get_embedding_model():
    """Lazy load and return the SentenceTransformer model."""
    global _embedding_model
    if _embedding_model is None:
        print(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_chroma_client():
    """Lazy load and return the Chroma client."""
    global _chroma_client
    if _chroma_client is None:
        print(f"Initializing Chroma client at {CHROMA_PERSIST_DIR}")
        # Create directory if it doesn't exist
        os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
        _chroma_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    return _chroma_client


def get_chroma_collection():
    """Lazy load and return the Chroma collection."""
    global _chroma_collection
    if _chroma_collection is None:
        client = get_chroma_client()
        # Try to get or create collection
        try:
            _chroma_collection = client.get_or_create_collection(
                name="business_content",
                metadata={"description": "Business website content for RAG"}
            )
            print(f"Chroma collection loaded with {_chroma_collection.count()} documents")
        except Exception as e:
            print(f"Error loading Chroma collection: {e}")
            _chroma_collection = None
    return _chroma_collection


def load_bm25_index():
    """Load BM25 index from disk if it exists."""
    global _bm25_index, _bm25_documents
    if os.path.exists(BM25_INDEX_PATH):
        try:
            with open(BM25_INDEX_PATH, 'rb') as f:
                data = pickle.load(f)
                _bm25_index = data['index']
                _bm25_documents = data['documents']
            print(f"BM25 index loaded with {len(_bm25_documents)} documents")
        except Exception as e:
            print(f"Error loading BM25 index: {e}")
            _bm25_index = None
            _bm25_documents = []
    else:
        print(f"BM25 index not found at {BM25_INDEX_PATH}")


def initialize_vector_store():
    """
    Initialize the vector store by loading all components.
    Called on server startup.
    """
    print("Initializing vector store...")
    get_embedding_model()
    get_chroma_collection()
    load_bm25_index()

    if _chroma_collection is None or _chroma_collection.count() == 0:
        print("WARNING: Vector database is empty. Run scraper.py to populate it.")
    if _bm25_index is None:
        print("WARNING: BM25 index is empty. Run scraper.py to populate it.")


def index_documents(chunks: List[Dict[str, Any]]):
    """
    Index documents into both Chroma and BM25.

    Args:
        chunks: List of dictionaries with keys: {text, url, page_title, chunk_index}
    """
    if not chunks:
        print("No chunks to index")
        return

    print(f"Indexing {len(chunks)} chunks...")

    # Get components
    model = get_embedding_model()
    collection = get_chroma_collection()

    # Prepare data for Chroma
    texts = [chunk['text'] for chunk in chunks]
    ids = [f"chunk_{i}" for i in range(len(chunks))]
    metadatas = [
        {
            "url": chunk['url'],
            "page_title": chunk['page_title'],
            "chunk_index": chunk['chunk_index']
        }
        for chunk in chunks
    ]

    # Generate embeddings
    print("Generating embeddings...")
    embeddings = model.encode(texts, show_progress_bar=True)

    # Add to Chroma
    print("Adding to Chroma...")
    collection.add(
        ids=ids,
        embeddings=embeddings.tolist(),
        documents=texts,
        metadatas=metadatas
    )

    # Build BM25 index
    print("Building BM25 index...")
    global _bm25_index, _bm25_documents

    # Tokenize documents for BM25 (simple whitespace tokenization)
    tokenized_docs = [doc.lower().split() for doc in texts]
    _bm25_index = BM25Okapi(tokenized_docs)

    # Store documents with metadata for retrieval
    _bm25_documents = [
        {
            "id": ids[i],
            "text": texts[i],
            "url": chunks[i]['url'],
            "page_title": chunks[i]['page_title'],
            "chunk_index": chunks[i]['chunk_index']
        }
        for i in range(len(chunks))
    ]

    # Save BM25 index to disk
    print(f"Saving BM25 index to {BM25_INDEX_PATH}...")
    os.makedirs(os.path.dirname(BM25_INDEX_PATH), exist_ok=True)
    with open(BM25_INDEX_PATH, 'wb') as f:
        pickle.dump({
            'index': _bm25_index,
            'documents': _bm25_documents
        }, f)

    print(f"Successfully indexed {len(chunks)} chunks")


def hybrid_search(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Perform hybrid search using both vector similarity and BM25 keyword search.
    Results are fused using Reciprocal Rank Fusion (RRF).

    Args:
        query: Search query string
        top_k: Number of top results to return (default 5)

    Returns:
        List of dictionaries with keys: {text, url, page_title, score}
    """
    if _chroma_collection is None or _bm25_index is None:
        print("Vector store not initialized or empty. Returning empty results.")
        return []

    try:
        # 1. Vector search via Chroma
        model = get_embedding_model()
        query_embedding = model.encode([query])[0]

        vector_results = _chroma_collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=min(10, _chroma_collection.count())
        )

        # Extract vector search results
        vector_docs = {}
        if vector_results['ids'] and len(vector_results['ids'][0]) > 0:
            for i, doc_id in enumerate(vector_results['ids'][0]):
                vector_docs[doc_id] = {
                    'text': vector_results['documents'][0][i],
                    'url': vector_results['metadatas'][0][i]['url'],
                    'page_title': vector_results['metadatas'][0][i]['page_title'],
                    'rank': i
                }

        # 2. BM25 keyword search
        tokenized_query = query.lower().split()
        bm25_scores = _bm25_index.get_scores(tokenized_query)

        # Get top 10 BM25 results
        bm25_top_indices = sorted(
            range(len(bm25_scores)),
            key=lambda i: bm25_scores[i],
            reverse=True
        )[:10]

        bm25_docs = {}
        for rank, idx in enumerate(bm25_top_indices):
            doc = _bm25_documents[idx]
            bm25_docs[doc['id']] = {
                'text': doc['text'],
                'url': doc['url'],
                'page_title': doc['page_title'],
                'rank': rank
            }

        # 3. Reciprocal Rank Fusion (RRF)
        # Formula: score = sum(1 / (k + rank)) where k=60
        k = 60
        fused_scores = {}

        # Add vector search scores
        for doc_id, doc_data in vector_docs.items():
            fused_scores[doc_id] = 1 / (k + doc_data['rank'])

        # Add BM25 scores
        for doc_id, doc_data in bm25_docs.items():
            if doc_id in fused_scores:
                fused_scores[doc_id] += 1 / (k + doc_data['rank'])
            else:
                fused_scores[doc_id] = 1 / (k + doc_data['rank'])

        # Sort by fused score
        sorted_doc_ids = sorted(
            fused_scores.keys(),
            key=lambda x: fused_scores[x],
            reverse=True
        )[:top_k]

        # Build final results
        results = []
        for doc_id in sorted_doc_ids:
            # Get document data from either source
            doc_data = vector_docs.get(doc_id) or bm25_docs.get(doc_id)
            if doc_data:
                results.append({
                    'text': doc_data['text'],
                    'url': doc_data['url'],
                    'page_title': doc_data['page_title'],
                    'score': fused_scores[doc_id]
                })

        return results

    except Exception as e:
        print(f"Error during hybrid search: {e}")
        return []
