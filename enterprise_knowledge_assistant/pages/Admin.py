"""
Admin page for the Enterprise Knowledge Assistant.

Provides system administration and management features.
"""

import streamlit as st
import pandas as pd
import logging
import json
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

def render_admin_page():
    """Render the Admin page."""
    st.title("⚙️ System Administration")
    st.markdown("Manage and configure the Enterprise Knowledge Assistant system.")
    
    components, config = st.session_state.get("components", (None, None))
    
    if not components:
        st.error("System not initialized. Please return to the dashboard.")
        return
    
    # System Status Section
    st.subheader("🔍 System Status")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Core Components:**")
        status_items = [
            ("Database", "database" in components),
            ("Vector Store", "vector_store" in components),
            ("Embeddings", "embeddings" in components),
            ("Retrieval", "retriever" in components),
            ("LLM", "llm" in components),
            ("Agents", "agents" in components)
        ]
        
        for name, status in status_items:
            if status:
                st.success(f"✅ {name}: Active")
            else:
                st.error(f"❌ {name}: Inactive")
    
    with col2:
        st.markdown("**Configuration:**")
        if config:
            st.info(f"📁 Data Directory: {config.DATA_DIR}")
            st.info(f"🗄️ SQLite DB: {config.SQLITE_DB_PATH}")
            st.info(f"🔤 Embedding Model: {config.EMBEDDING_MODEL}")
            st.info(f"🤖 LLM Model: {config.GEMINI_MODEL}")
    
    st.markdown("---")
    
    # Vector Store Management
    st.subheader("🗃️ Vector Store Management")
    
    if "vector_store" in components:
        vector_store = components["vector_store"]
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Collection Info
            collection_info = vector_store.get_collection_info()
            st.metric("Documents in Vector Store", collection_info.get("document_count", 0))
        
        with col2:
            # View Collections
            if st.button("📋 View Collections", use_container_width=True):
                collections = vector_store.list_collections()
                st.write("Available Collections:")
                for collection in collections:
                    st.write(f"- {collection}")
        
        with col3:
            # Clear Collection
            if st.button("🗑️ Clear Vector Store", use_container_width=True, type="secondary"):
                if st.button("⚠️ Confirm Clear", key="confirm_clear"):
                    success = vector_store.clear_collection()
                    if success:
                        st.success("Vector store cleared successfully!")
                        st.rerun()
                    else:
                        st.error("Failed to clear vector store")
    
    st.markdown("---")
    
    # Database Management
    st.subheader("🗄️ Database Management")
    
    if "database" in components:
        database = components["database"]
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Database Schema:**")
            schema = database.get_database_schema()
            for table, columns in schema.items():
                with st.expander(f"Table: {table}"):
                    for col in columns:
                        st.write(f"- {col}")
        
        with col2:
            st.markdown("**Custom Query:**")
            query = st.text_area(
                "Enter SQL Query (SELECT only):",
                placeholder="SELECT * FROM employees LIMIT 10",
                height=100
            )
            
            if st.button("Execute Query"):
                if query.strip():
                    try:
                        results = database.execute_custom_query(query)
                        if results:
                            df = pd.DataFrame(results)
                            st.dataframe(df)
                        else:
                            st.info("Query returned no results")
                    except Exception as e:
                        st.error(f"Query error: {e}")
                else:
                    st.warning("Please enter a query")
    
    st.markdown("---")
    
    # File Management
    st.subheader("📁 File Management")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Data Directory Files:**")
        try:
            data_dir = Path(config.DATA_DIR) if config else Path("data")
            if data_dir.exists():
                files = list(data_dir.glob("*"))
                files = [f for f in files if f.is_file()]
                
                if files:
                    for file in files:
                        col_a, col_b = st.columns([3, 1])
                        with col_a:
                            st.write(f"📄 {file.name}")
                        with col_b:
                            if st.button("🗑️", key=f"del_{file.name}"):
                                try:
                                    file.unlink()
                                    st.success(f"Deleted {file.name}")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"Error deleting {file.name}: {e}")
                else:
                    st.info("No files in data directory")
            else:
                st.warning("Data directory does not exist")
        except Exception as e:
            st.error(f"Error accessing data directory: {e}")
    
    with col2:
        st.markdown("**Uploads Directory:**")
        try:
            uploads_dir = Path(config.UPLOADS_DIR) if config else Path("uploads")
            if uploads_dir.exists():
                files = list(uploads_dir.glob("*"))
                files = [f for f in files if f.is_file()]
                
                if files:
                    st.write(f"📁 {len(files)} uploaded files")
                    total_size = sum(f.stat().st_size for f in files)
                    st.write(f"💾 Total size: {total_size / (1024*1024):.2f} MB")
                else:
                    st.info("No uploaded files")
            else:
                st.warning("Uploads directory does not exist")
        except Exception as e:
            st.error(f"Error accessing uploads directory: {e}")
    
    st.markdown("---")
    
    # System Logs
    st.subheader("📋 System Logs")
    
    if "database" in components:
        database = components["database"]
        
        # Recent audit logs
        try:
            audit_logs = database.execute_custom_query(
                "SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT 10"
            )
            
            if audit_logs:
                st.write("**Recent Audit Logs:**")
                df = pd.DataFrame(audit_logs)
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No audit logs available")
        except Exception as e:
            st.warning(f"Could not load audit logs: {e}")
        
        # Recent queries
        try:
            query_history = database.execute_custom_query(
                "SELECT * FROM query_history ORDER BY timestamp DESC LIMIT 10"
            )
            
            if query_history:
                st.write("**Recent Query History:**")
                df = pd.DataFrame(query_history)
                st.dataframe(df, use_container_width=True)
            else:
                st.info("No query history available")
        except Exception as e:
            st.warning(f"Could not load query history: {e}")
    
    st.markdown("---")
    
    # Configuration Management
    st.subheader("⚙️ Configuration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Current Configuration:**")
        if config:
            config_dict = {
                "CHUNK_SIZE": config.CHUNK_SIZE,
                "CHUNK_OVERLAP": config.CHUNK_OVERLAP,
                "TOP_K": config.TOP_K,
                "EMBEDDING_MODEL": config.EMBEDDING_MODEL,
                "GEMINI_MODEL": config.GEMINI_MODEL
            }
            
            for key, value in config_dict.items():
                st.info(f"{key}: {value}")
    
    with col2:
        st.markdown("**System Actions:**")
        
        if st.button("🔄 Restart System", use_container_width=True):
            st.info("System restart would be implemented here")
        
        if st.button("📊 Generate System Report", use_container_width=True):
            # Generate system report
            report = {
                "timestamp": datetime.now().isoformat(),
                "system_status": {
                    "components_active": len([k for k, v in components.items() if v is not None]),
                    "total_components": len(components)
                },
                "database_metrics": database.get_dashboard_metrics() if "database" in components else {},
                "vector_store_info": components["vector_store"].get_collection_info() if "vector_store" in components else {}
            }
            
            st.download_button(
                label="📥 Download Report",
                data=json.dumps(report, indent=2),
                file_name=f"system_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
        
        if st.button("🧹 Clear All Caches", use_container_width=True):
            try:
                if "embeddings" in components:
                    components["embeddings"].clear_cache()
                st.success("Caches cleared successfully!")
            except Exception as e:
                st.error(f"Error clearing caches: {e}")
    
    st.markdown("---")
    
    # Help and Documentation
    st.subheader("📚 Help & Documentation")
    
    with st.expander("System Administration Guide", expanded=False):
        st.markdown("""
        **🔍 System Monitoring:**
        - Check component status regularly
        - Monitor database metrics
        - Review audit logs for security
        
        **🗃️ Vector Store Management:**
        - Clear and rebuild when needed
        - Monitor document count growth
        - Check collection health
        
        **🗄️ Database Management:**
        - Use custom queries for analysis
        - Monitor table sizes
        - Regular backup recommended
        
        **📁 File Management:**
        - Clean up old uploads periodically
        - Monitor disk space usage
        - Organize documents by category
        
        **⚙️ Configuration:**
        - Adjust chunk sizes based on use case
        - Update model settings as needed
        - Monitor API usage and limits
        """)