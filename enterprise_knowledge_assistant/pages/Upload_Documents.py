"""
Upload Documents page for the Enterprise Knowledge Assistant.
"""

import streamlit as st
import logging
from pathlib import Path
import time
import uuid
from typing import List

logger = logging.getLogger(__name__)


def process_uploaded_files(uploaded_files: List, components: dict, config) -> dict:
    """Process uploaded files and add to knowledge base."""
    results = {"success": True, "processed_files": [], "errors": [], "total_chunks": 0, "processing_time": 0}
    start_time = time.time()

    try:
        ingestion = components["ingestion"]
        chunking = components["chunking"]
        embeddings = components["embeddings"]
        vector_store = components["vector_store"]
        retriever = components["retriever"]

        all_documents = []

        for uploaded_file in uploaded_files:
            try:
                file_path = ingestion.save_uploaded_file(uploaded_file.getvalue(), uploaded_file.name, config.UPLOADS_DIR)
                if file_path:
                    document = ingestion.load_document_from_file(file_path)
                    if document:
                        all_documents.append(document)
                        results["processed_files"].append(uploaded_file.name)
                    else:
                        results["errors"].append(f"Failed to load {uploaded_file.name}")
                else:
                    results["errors"].append(f"Failed to save {uploaded_file.name}")
            except Exception as e:
                logger.error(f"Error processing {uploaded_file.name}: {e}")
                results["errors"].append(f"Error processing {uploaded_file.name}: {str(e)}")

        if all_documents:
            st.info("Creating document chunks...")
            chunks = chunking.chunk_documents(all_documents)
            results["total_chunks"] = len(chunks)

            if chunks:
                chunk_texts = chunking.get_chunk_texts(chunks)
                chunk_metadata = chunking.get_chunk_metadata(chunks)

                st.info("Generating embeddings...")
                chunk_embeddings = embeddings.generate_embeddings(chunk_texts)

                if len(chunk_embeddings) > 0:
                    st.info("Adding to vector database...")
                    upload_batch_id = uuid.uuid4().hex
                    chunk_ids = [f"chunk_{upload_batch_id}_{i}" for i in range(len(chunks))]

                    success = vector_store.add_documents(
                        texts=chunk_texts,
                        embeddings=chunk_embeddings,
                        metadatas=chunk_metadata,
                        ids=chunk_ids
                    )

                    if success:
                        st.info("Updating BM25 index...")
                        retriever.build_bm25_index(chunk_texts, chunk_metadata)
                        st.success("Documents processed and indexed successfully!")
                    else:
                        results["success"] = False
                        results["errors"].append("Failed to add documents to vector store")
                else:
                    results["success"] = False
                    results["errors"].append("Failed to generate embeddings")
            else:
                results["success"] = False
                results["errors"].append("Failed to create document chunks")
        else:
            results["success"] = False
            if not results["errors"]:
                results["errors"].append("No documents were loaded from the uploaded files")

    except Exception as e:
        logger.error(f"Error in document processing pipeline: {e}")
        results["success"] = False
        results["errors"].append(f"Processing pipeline error: {str(e)}")

    results["processing_time"] = time.time() - start_time
    return results


def render_upload_page():
    """Render the Upload Documents page."""
    st.title("📤 Upload Documents")
    st.markdown("Upload documents to add them to the enterprise knowledge base.")

    components, config = st.session_state.get("components", (None, None))

    if not components:
        st.error("System not initialized. Please return to the dashboard.")
        return

    st.subheader("📁 Document Upload")

    uploaded_files = st.file_uploader(
        "Choose files to upload",
        type=["pdf", "docx", "txt", "csv"],
        accept_multiple_files=True,
        help="Supported formats: PDF, DOCX, TXT, CSV"
    )

    col1, col2 = st.columns(2)
    with col1:
        chunk_size = st.slider("Chunk Size", min_value=256, max_value=1024,
                               value=config.CHUNK_SIZE if config else 512, step=64)
    with col2:
        chunk_overlap = st.slider("Chunk Overlap", min_value=0, max_value=200,
                                  value=config.CHUNK_OVERLAP if config else 50, step=10)

    if uploaded_files and st.button("🚀 Process Documents", type="primary"):
        if "chunking" in components:
            components["chunking"].update_config(chunk_size, chunk_overlap)

        with st.spinner("Processing documents..."):
            results = process_uploaded_files(uploaded_files, components, config)

        if results["success"]:
            st.success(f"✅ Successfully processed {len(results['processed_files'])} documents!")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Files Processed", len(results["processed_files"]))
            with col2:
                st.metric("Total Chunks Created", results["total_chunks"])
            with col3:
                st.metric("Processing Time", f"{results['processing_time']:.2f}s")
            for filename in results["processed_files"]:
                st.success(f"📄 {filename}")
        else:
            st.error("❌ Document processing failed!")

        for error in results["errors"]:
            st.error(error)

    st.markdown("---")
    st.subheader("📊 Knowledge Base Status")

    try:
        vector_info = components["vector_store"].get_collection_info()
        retrieval_stats = components["retriever"].get_retrieval_stats()

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Documents in Vector Store", vector_info.get("document_count", 0))
        with col2:
            st.metric("BM25 Indexed Documents", retrieval_stats.get("bm25_documents", 0))
        with col3:
            bm25_status = "✅ Ready" if retrieval_stats.get("bm25_indexed", False) else "❌ Not Ready"
            st.markdown(f"**BM25 Status:** {bm25_status}")

        if "embeddings" in components:
            cache_stats = components["embeddings"].get_cache_stats()
            st.info(f"Embedding Cache: {cache_stats.get('cached_embeddings', 0)} embeddings cached")

    except Exception as e:
        st.warning(f"Unable to load knowledge base status: {e}")

    st.markdown("---")
    st.subheader("📁 Documents in Data Directory")

    try:
        data_dir = Path(config.DATA_DIR) if config else Path("data")
        if data_dir.exists():
            doc_files = [f for f in data_dir.glob("*") if f.is_file() and f.suffix.lower() in ['.pdf', '.docx', '.txt', '.csv']]

            if doc_files:
                st.write(f"Found {len(doc_files)} documents in data directory:")
                for doc_file in doc_files:
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"📄 {doc_file.name}")
                    with col2:
                        st.write(f"{doc_file.stat().st_size / 1024:.1f} KB")

                if st.button("🔄 Process All Data Directory Documents"):
                    with st.spinner("Processing documents from data directory..."):
                        try:
                            documents = components["ingestion"].load_documents()
                            if documents:
                                start_time = time.time()
                                chunks = components["chunking"].chunk_documents(documents)

                                if chunks:
                                    chunk_texts = components["chunking"].get_chunk_texts(chunks)
                                    chunk_metadata = components["chunking"].get_chunk_metadata(chunks)
                                    chunk_embeddings = components["embeddings"].generate_embeddings(chunk_texts)

                                    if len(chunk_embeddings) > 0:
                                        data_batch_id = uuid.uuid4().hex
                                        chunk_ids = [f"data_chunk_{data_batch_id}_{i}" for i in range(len(chunks))]
                                        success = components["vector_store"].add_documents(
                                            texts=chunk_texts, embeddings=chunk_embeddings,
                                            metadatas=chunk_metadata, ids=chunk_ids
                                        )
                                        if success:
                                            components["retriever"].build_bm25_index(chunk_texts, chunk_metadata)
                                            st.success(f"✅ Processed {len(documents)} documents!")
                                            st.info(f"Created {len(chunks)} chunks in {time.time() - start_time:.2f}s")
                                        else:
                                            st.error("Failed to add documents to vector store")
                                    else:
                                        st.error("Failed to generate embeddings")
                                else:
                                    st.error("Failed to create chunks")
                            else:
                                st.warning("No documents found in data directory")
                        except Exception as e:
                            st.error(f"Error processing data directory documents: {e}")
            else:
                st.info("No documents found in data directory")
        else:
            st.warning("Data directory does not exist")

    except Exception as e:
        st.warning(f"Unable to scan data directory: {e}")

    st.markdown("---")
    st.subheader("💡 Tips for Better Results")
    st.info("""
    **Document Upload Best Practices:**

    1. **File Formats**: PDF and DOCX files generally provide the best text extraction quality
    2. **Chunk Size**: Smaller (256-512) = better for specific facts; Larger (512-1024) = better for context
    3. **Chunk Overlap**: Higher overlap helps maintain context between chunks
    """)
