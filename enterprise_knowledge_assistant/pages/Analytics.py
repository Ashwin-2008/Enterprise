"""
Analytics page for the Enterprise Knowledge Assistant.

Provides business intelligence dashboards and data visualization.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import logging

logger = logging.getLogger(__name__)

def render_analytics_page():
    """Render the Analytics page."""
    st.title("📊 Analytics Dashboard")
    st.markdown("Comprehensive analytics and business intelligence for enterprise data.")
    
    components, config = st.session_state.get("components", (None, None))
    
    if not components:
        st.error("System not initialized. Please return to the dashboard.")
        return
    
    try:
        database = components["database"]
        
        # Get dashboard metrics
        metrics = database.get_dashboard_metrics()
        
        # Key Metrics Overview
        st.subheader("📈 Key Performance Indicators")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        with col1:
            st.metric("Active Employees", metrics.get("active_employees", 0))
        
        with col2:
            st.metric("Total Departments", metrics.get("total_departments", 0))
        
        with col3:
            st.metric("Active Projects", metrics.get("active_projects", 0))
        
        with col4:
            st.metric("Open Tickets", metrics.get("open_tickets", 0))
        
        with col5:
            st.metric("Queries Today", metrics.get("today_queries", 0))
        
        st.markdown("---")
        
        # Charts Section
        st.subheader("📊 Data Visualizations")
        
        # Get data for charts
        employees = database.get_employees()
        departments = database.get_departments()
        projects = database.get_projects()
        tickets = database.get_tickets()
        
        # Employee Distribution Chart
        if departments:
            col1, col2 = st.columns(2)
            
            with col1:
                dept_df = pd.DataFrame(departments)
                fig1 = px.bar(
                    dept_df, x='name', y='employee_count',
                    title='Employee Distribution by Department',
                    color='employee_count'
                )
                st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                if projects:
                    proj_df = pd.DataFrame(projects)
                    status_counts = proj_df['status'].value_counts()
                    fig2 = px.pie(
                        values=status_counts.values,
                        names=status_counts.index,
                        title='Project Status Distribution'
                    )
                    st.plotly_chart(fig2, use_container_width=True)
        
        # Data Tables
        st.markdown("---")
        st.subheader("📋 Data Overview")
        
        tab1, tab2, tab3, tab4 = st.tabs(["👥 Employees", "🏢 Departments", "🚀 Projects", "🎫 Tickets"])
        
        with tab1:
            if employees:
                df = pd.DataFrame(employees)
                st.dataframe(df, use_container_width=True)
        
        with tab2:
            if departments:
                df = pd.DataFrame(departments)
                st.dataframe(df, use_container_width=True)
        
        with tab3:
            if projects:
                df = pd.DataFrame(projects)
                st.dataframe(df, use_container_width=True)
        
        with tab4:
            if tickets:
                df = pd.DataFrame(tickets)
                st.dataframe(df, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error loading analytics: {e}")
        logger.error(f"Analytics page error: {e}")