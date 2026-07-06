"""
Main Streamlit Application for Enterprise Knowledge Assistant.
"""

import streamlit as st
import logging
from pathlib import Path
import sys
from datetime import datetime

sys.path.append(str(Path(__file__).parent / "src"))

from src.config.config import get_config
from src.ingestion.ingestion import DocumentIngestion
from src.chunking.chunking import DocumentChunking
from src.embeddings.embeddings import EmbeddingGenerator
from src.vectorstore.vectorstore import ChromaVectorStore
from src.retrieval.retrieval import HybridRetriever
from src.hybrid_rag.hybrid_rag import HybridRAG, GeminiLLM
from src.agents.agents import EnterpriseAgents
from src.database.database import EnterpriseDatabase
from src.utils.query_router import QueryRouter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Enterprise Knowledge Assistant",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f4e79;
        text-align: center;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def initialize_system():
    """Initialize the Enterprise Knowledge Assistant system."""
    try:
        config = get_config()
        components = {}

        components["database"] = EnterpriseDatabase(config.SQLITE_DB_PATH)
        components["ingestion"] = DocumentIngestion(config.DATA_DIR)
        components["chunking"] = DocumentChunking(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP
        )
        components["embeddings"] = EmbeddingGenerator(
            model_name=config.EMBEDDING_MODEL,
            cache_dir=config.PROJECT_ROOT / "embeddings_cache",
            batch_size=config.EMBEDDING_BATCH_SIZE
        )
        components["vector_store"] = ChromaVectorStore(
            persist_directory=config.CHROMA_DB_DIR,
            collection_name=config.CHROMA_COLLECTION_NAME
        )
        components["retriever"] = HybridRetriever(
            vector_store=components["vector_store"],
            embedding_generator=components["embeddings"],
            bm25_cache_path=config.PROJECT_ROOT / "bm25_cache.pkl"
        )

        if config.GOOGLE_API_KEY:
            components["llm"] = GeminiLLM(
                api_key=config.GOOGLE_API_KEY,
                model_name=config.GEMINI_MODEL
            )
            components["rag"] = HybridRAG(
                hybrid_retriever=components["retriever"],
                llm=components["llm"]
            )
            components["agents"] = EnterpriseAgents(
                gemini_llm=components["llm"],
                hybrid_rag=components["rag"]
            )
        else:
            st.warning("Google API key not provided. RAG and AI agents will not be available.")

        components["router"] = QueryRouter()
        return components, config

    except Exception as e:
        logger.error(f"System initialization error: {e}")
        return None, None


def render_sidebar():
    """Render sidebar and return selected page key."""
    st.sidebar.title("🏢 Enterprise Knowledge Assistant")
    st.sidebar.markdown("---")

    pages = {
        "🏠 Dashboard": "dashboard",
        "📤 Upload Documents": "upload",
        "💬 Enterprise Chat": "chat",
        "📊 Analytics": "analytics",
        "⚙️ Admin": "admin"
    }
    page_keys = list(pages.keys())

    # Map current_page value back to index for selectbox default
    current = st.session_state.get("current_page", "dashboard")
    reverse = {v: k for k, v in pages.items()}
    current_label = reverse.get(current, page_keys[0])
    default_index = page_keys.index(current_label)

    selected_label = st.sidebar.selectbox("Navigate to:", page_keys, index=default_index)
    selected_page = pages[selected_label]

    # Update session state immediately when selectbox changes
    if selected_page != st.session_state.get("current_page"):
        st.session_state["current_page"] = selected_page
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.subheader("System Status")

    components, _ = st.session_state.get("components", (None, None))
    if components:
        for name, key in [("Database", "database"), ("Vector Store", "vector_store"),
                          ("Embeddings", "embeddings"), ("LLM", "llm"), ("Agents", "agents")]:
            icon = "✅" if key in components and components[key] is not None else "❌"
            st.sidebar.markdown(f"{icon} {name}")
    else:
        st.sidebar.error("System not initialized")

    return selected_page


def render_dashboard():
    """Render the main dashboard."""
    st.markdown('<h1 class="main-header">Enterprise Knowledge Assistant Dashboard</h1>', unsafe_allow_html=True)

    components, config = st.session_state.get("components", (None, None))
    if not components:
        st.error("System not properly initialized. Please check the configuration.")
        return

    try:
        db_metrics = components["database"].get_dashboard_metrics()
        vector_info = components["vector_store"].get_collection_info()

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Active Employees", db_metrics.get("active_employees", 0))
        with col2:
            st.metric("Total Departments", db_metrics.get("total_departments", 0))
        with col3:
            st.metric("Documents in Knowledge Base", vector_info.get("document_count", 0))
        with col4:
            st.metric("Open Tickets", db_metrics.get("open_tickets", 0))

        st.markdown("### Quick Actions")
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("📤 Upload Documents", use_container_width=True):
                st.session_state["current_page"] = "upload"
                st.rerun()
        with col2:
            if st.button("💬 Start Chat Session", use_container_width=True):
                st.session_state["current_page"] = "chat"
                st.rerun()
        with col3:
            if st.button("📊 View Analytics", use_container_width=True):
                st.session_state["current_page"] = "analytics"
                st.rerun()

        # System info
        st.markdown("---")
        st.markdown("### System Overview")
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"**Embedding Model:** {config.EMBEDDING_MODEL}")
            st.info(f"**LLM Model:** {config.GEMINI_MODEL}")
        with col2:
            st.info(f"**Active Projects:** {db_metrics.get('active_projects', 0)}")
            st.info(f"**Queries Today:** {db_metrics.get('today_queries', 0)}")

    except Exception as e:
        st.error(f"Error loading dashboard: {e}")
        logger.error(f"Dashboard error: {e}")


def main():
    """Main application function."""
    if "initialized" not in st.session_state:
        st.session_state["initialized"] = False
        st.session_state["current_page"] = "dashboard"

    if not st.session_state["initialized"]:
        with st.spinner("Initializing Enterprise Knowledge Assistant..."):
            components, config = initialize_system()
            if components and config:
                st.session_state["components"] = (components, config)
                st.session_state["initialized"] = True
            else:
                st.error("Failed to initialize the system. Check logs and configuration.")
                return

    current_page = render_sidebar()

    if current_page == "dashboard":
        render_dashboard()
    elif current_page == "upload":
        from pages.Upload_Documents import render_upload_page
        render_upload_page()
    elif current_page == "chat":
        from pages.Enterprise_Chat import render_chat_page
        render_chat_page()
    elif current_page == "analytics":
        from pages.Analytics import render_analytics_page
        render_analytics_page()
    elif current_page == "admin":
        from pages.Admin import render_admin_page
        render_admin_page()

    st.markdown("---")
    st.markdown(
        f"<div style='text-align:center;color:#666;font-size:0.8rem;'>"
        f"Enterprise Knowledge Assistant v1.0 | Powered by LlamaIndex, ChromaDB & Google Gemini | "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>",
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
