"""
Enterprise Chat page for the Enterprise Knowledge Assistant.
"""

import streamlit as st
import logging
import time
import json
from datetime import datetime
from typing import Dict, Any

logger = logging.getLogger(__name__)


def process_query(query: str, components: dict, config) -> Dict[str, Any]:
    """Process user query using appropriate handler."""
    start_time = time.time()
    try:
        router = components["router"]
        routing = router.route_query(query)
        classification = routing["classification"]

        response = {
            "query": query,
            "classification": classification,
            "routing": routing,
            "answer": "",
            "sources": [],
            "reasoning": "",
            "processing_time": 0,
            "success": True,
            "error": None
        }

        primary_handler = routing["primary_handler"]

        if primary_handler == "rag" and "rag" in components:
            rag_response = components["rag"].query(question=query, top_k=5, include_sources=True)
            response["answer"] = rag_response.answer
            response["sources"] = rag_response.sources
            response["reasoning"] = f"Used RAG system for {classification.query_type.value} query"

        elif primary_handler == "database" and "database" in components:
            response = process_database_query(query, components, response)

        elif primary_handler == "analytics" and "database" in components:
            response = process_analytics_query(query, components, response)

        elif primary_handler == "agents" and "agents" in components:
            response = process_agent_query(query, components, response, classification)

        elif primary_handler == "mixed":
            response = process_mixed_query(query, components, response, routing)

        else:
            response["answer"] = "I'm sorry, I'm unable to process your query. Please ensure the system is configured with API keys."
            response["reasoning"] = f"Handler '{primary_handler}' not available"

        if "database" in components:
            components["database"].log_query(
                user_id=1,
                query_text=query,
                query_type=classification.query_type.value,
                response_summary=response["answer"][:200],
                execution_time=time.time() - start_time
            )

    except Exception as e:
        logger.error(f"Error processing query: {e}")
        response = {
            "query": query,
            "answer": f"I encountered an error: {str(e)}",
            "sources": [],
            "reasoning": "Error in query processing",
            "processing_time": 0,
            "success": False,
            "error": str(e)
        }

    response["processing_time"] = time.time() - start_time
    return response


def process_database_query(query: str, components: dict, response: Dict) -> Dict:
    try:
        database = components["database"]
        q = query.lower()

        if "employee" in q:
            employees = database.get_employees()
            if "count" in q or "how many" in q:
                response["answer"] = f"There are {len(employees)} active employees in the organization."
            else:
                lines = [f"• {e['first_name']} {e['last_name']} - {e['position']} ({e['department_name']})" for e in employees[:10]]
                response["answer"] = "Here are the employees:\n\n" + "\n".join(lines)
                if len(employees) > 10:
                    response["answer"] += f"\n\n... and {len(employees) - 10} more."
            response["sources"] = [{"type": "database", "table": "employees", "count": len(employees)}]

        elif "department" in q:
            departments = database.get_departments()
            lines = [f"• {d['name']} - {d['employee_count']} employees (Manager: {d['manager_name'] or 'TBD'})" for d in departments]
            response["answer"] = "Here are the departments:\n\n" + "\n".join(lines)
            response["sources"] = [{"type": "database", "table": "departments", "count": len(departments)}]

        elif "project" in q:
            projects = database.get_projects()
            active = [p for p in projects if p['status'] == 'active']
            lines = [f"• {p['name']} - {p['status']} (Manager: {p['project_manager_name'] or 'TBD'})" for p in active]
            response["answer"] = "Here are the active projects:\n\n" + "\n".join(lines)
            response["sources"] = [{"type": "database", "table": "projects", "count": len(active)}]

        elif "ticket" in q:
            tickets = database.get_tickets()
            open_tickets = [t for t in tickets if t['status'] != 'resolved']
            lines = [f"• {t['ticket_number']}: {t['title']} - {t['priority']} (Assigned: {t['assignee_name'] or 'Unassigned'})" for t in open_tickets[:5]]
            response["answer"] = f"There are {len(open_tickets)} open tickets:\n\n" + "\n".join(lines)
            if len(open_tickets) > 5:
                response["answer"] += f"\n\n... and {len(open_tickets) - 5} more."
            response["sources"] = [{"type": "database", "table": "tickets", "count": len(open_tickets)}]

        else:
            metrics = database.get_dashboard_metrics()
            response["answer"] = f"""Here's a summary of the organization:

• **Employees**: {metrics.get('active_employees', 0)} active
• **Departments**: {metrics.get('total_departments', 0)}
• **Active Projects**: {metrics.get('active_projects', 0)}
• **Open Tickets**: {metrics.get('open_tickets', 0)}
• **Queries Today**: {metrics.get('today_queries', 0)}"""
            response["sources"] = [{"type": "database", "table": "multiple"}]

        response["reasoning"] = "Retrieved from enterprise database"
    except Exception as e:
        response["answer"] = f"Error accessing database: {str(e)}"
        response["success"] = False
    return response


def process_analytics_query(query: str, components: dict, response: Dict) -> Dict:
    try:
        if "agents" in components:
            agent_response = components["agents"].process_analytics_query(query)
            if agent_response["success"]:
                response["answer"] = agent_response["result"]
                response["reasoning"] = "Generated by AI analytics agent"
            else:
                response["answer"] = f"Analytics error: {agent_response.get('error', 'Unknown error')}"
                response["success"] = False
        else:
            metrics = components["database"].get_dashboard_metrics()
            response["answer"] = f"""**Analytics Summary**

• Active Employees: {metrics.get('active_employees', 0)}
• Total Departments: {metrics.get('total_departments', 0)}
• Active Projects: {metrics.get('active_projects', 0)}
• Open Tickets: {metrics.get('open_tickets', 0)}
• Queries Today: {metrics.get('today_queries', 0)}"""
            response["reasoning"] = "Basic analytics from database"
        response["sources"] = [{"type": "analytics", "source": "enterprise_metrics"}]
    except Exception as e:
        response["answer"] = f"Error processing analytics: {str(e)}"
        response["success"] = False
    return response


def process_agent_query(query: str, components: dict, response: Dict, classification) -> Dict:
    try:
        agents = components["agents"]
        qtype = classification.query_type.value
        if qtype == "policy":
            agent_response = agents.process_policy_query(query)
        elif qtype == "compliance":
            agent_response = agents.process_compliance_query(query)
        elif qtype == "analytics":
            agent_response = agents.process_analytics_query(query)
        else:
            agent_response = agents.process_general_query(query)

        if agent_response["success"]:
            response["answer"] = agent_response["result"]
            response["reasoning"] = f"Processed using {agent_response.get('agent_type', 'general')} agent"
            response["sources"] = [{"type": "agents", "agent_type": agent_response.get("agent_type")}]
        else:
            response["answer"] = f"Agent error: {agent_response.get('error', 'Unknown error')}"
            response["success"] = False
    except Exception as e:
        response["answer"] = f"Error with AI agents: {str(e)}"
        response["success"] = False
    return response


def process_mixed_query(query: str, components: dict, response: Dict, routing: Dict) -> Dict:
    try:
        results = []
        for handler in routing["secondary_handlers"]:
            if handler == "database" and "database" in components:
                r = process_database_query(query, components, {"answer": "", "sources": []})
                results.append(f"**Database:**\n{r['answer']}")
            elif handler == "rag" and "rag" in components:
                r = components["rag"].query(query, top_k=3)
                results.append(f"**Knowledge Base:**\n{r.answer}")
            elif handler == "analytics":
                r = process_analytics_query(query, components, {"answer": "", "sources": []})
                results.append(f"**Analytics:**\n{r['answer']}")

        if "agents" in components and results:
            synth = f"Synthesize to answer '{query}':\n\n" + "\n\n".join(results)
            ar = components["agents"].process_general_query(synth)
            response["answer"] = ar["result"] if ar["success"] else "\n\n".join(results)
        else:
            response["answer"] = "\n\n".join(results) if results else "Unable to process mixed query."

        response["reasoning"] = f"Combined: {', '.join(routing['secondary_handlers'])}"
        response["sources"] = [{"type": "mixed", "handlers": routing["secondary_handlers"]}]
    except Exception as e:
        response["answer"] = f"Error in mixed query: {str(e)}"
        response["success"] = False
    return response


def render_chat_page():
    """Render the Enterprise Chat page."""
    st.title("💬 Enterprise Chat")
    st.markdown("Ask questions about policies, employees, projects, or any enterprise-related topics.")

    components, config = st.session_state.get("components", (None, None))
    if not components:
        st.error("System not initialized. Please return to the dashboard.")
        return

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "query_count" not in st.session_state:
        st.session_state.query_count = 0

    # Display chat history
    for message in st.session_state.chat_history:
        if message["role"] == "user":
            st.markdown(f"**You:** {message['content']}")
        else:
            st.markdown(f"**Assistant:** {message['content']}")
            if message.get("sources"):
                with st.expander("📚 Sources", expanded=False):
                    for j, source in enumerate(message["sources"]):
                        if "text_preview" in source:
                            st.markdown(f"**Source {j+1}** (Score: {source.get('score', 0):.3f})")
                            st.text(source["text_preview"])
                        else:
                            st.json(source)
            if message.get("reasoning"):
                with st.expander("🧠 Reasoning", expanded=False):
                    st.markdown(message["reasoning"])
        st.markdown("---")

    # Input form — using st.form avoids widget key conflicts entirely
    with st.form(key="chat_form", clear_on_submit=True):
        # Pre-fill with pending sample question if set
        default_val = st.session_state.pop("pending_input", "")
        user_query = st.text_input(
            "Ask a question:",
            value=default_val,
            placeholder="e.g., What is the cybersecurity policy? Who works in IT?"
        )
        send_button = st.form_submit_button("Send 💬", type="primary", use_container_width=True)

    if send_button and user_query.strip():
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_query,
            "timestamp": datetime.now().isoformat()
        })
        with st.spinner("Processing your question..."):
            response = process_query(user_query, components, config)

        assistant_message = {
            "role": "assistant",
            "content": response["answer"],
            "timestamp": datetime.now().isoformat(),
            "sources": response.get("sources", []),
            "reasoning": response.get("reasoning", ""),
            "processing_time": response.get("processing_time", 0)
        }
        if "classification" in response:
            assistant_message["classification"] = response["classification"]

        st.session_state.chat_history.append(assistant_message)
        st.session_state.query_count += 1
        st.rerun()

    # Controls
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.chat_history = []
            st.session_state.query_count = 0
            st.rerun()
    with col2:
        if st.button("📥 Export Chat", use_container_width=True):
            if st.session_state.chat_history:
                st.download_button(
                    label="Download Chat History",
                    data=json.dumps({
                        "exported_at": datetime.now().isoformat(),
                        "query_count": st.session_state.query_count,
                        "messages": st.session_state.chat_history
                    }, indent=2, default=str),
                    file_name=f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json"
                )
            else:
                st.warning("No chat history to export")
    with col3:
        st.metric("Queries in Session", st.session_state.query_count)

    # Sample questions
    st.markdown("---")
    st.subheader("💡 Sample Questions")
    sample_questions = [
        "What is the company's cybersecurity policy?",
        "How many employees work in the IT department?",
        "Show me all active projects",
        "What are the current compliance requirements?",
        "Who is the manager of the Finance department?",
        "Generate analytics for employee distribution",
        "What tickets are currently open?",
        "Explain the process for requesting time off"
    ]
    cols = st.columns(2)
    for i, question in enumerate(sample_questions):
        with cols[i % 2]:
            if st.button(f"💬 {question}", key=f"sample_{i}", use_container_width=True):
                st.session_state["pending_input"] = question
                st.rerun()

    # Routing info
    st.markdown("---")
    st.subheader("🔍 Query Routing")
    st.info("""
    - 🔖 **Policy** → RAG System
    - 👥 **Employee** → Database
    - 📊 **Analytics** → Analytics Agent
    - ⚖️ **Compliance** → Compliance Agent
    - 🔄 **Mixed** → Multi-handler
    - 🤖 **General** → RAG System
    """)

    if not config or not config.GOOGLE_API_KEY:
        st.warning("⚠️ Google API key not configured. AI responses unavailable. Database queries still work.")
