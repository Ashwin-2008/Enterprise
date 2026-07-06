"""
Enterprise Agents module.

Uses direct Gemini LLM calls instead of CrewAI to avoid LangChain version conflicts.
"""

from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class EnterpriseAgents:
    """Enterprise AI Agents using direct Gemini LLM calls."""

    def __init__(self, gemini_llm, hybrid_rag):
        self.gemini_llm = gemini_llm
        self.hybrid_rag = hybrid_rag

    def _run(self, system_prompt: str, query: str, agent_type: str) -> Dict[str, Any]:
        """Core method: retrieve context then generate with Gemini."""
        try:
            retrieved_docs = self.hybrid_rag.retriever.search(query, top_k=5)
            context = "\n\n".join([f"[Doc {i+1}] {doc.text}" for i, doc in enumerate(retrieved_docs)]) if retrieved_docs else "No documents found."

            prompt = f"""{system_prompt}

Context from Knowledge Base:
{context}

Query: {query}

Provide a comprehensive response:"""

            result = self.gemini_llm.generate(prompt)
            return {"success": True, "result": result, "query": query, "agent_type": agent_type}

        except Exception as e:
            logger.error(f"Error in {agent_type} query: {e}")
            return {"success": False, "error": str(e), "query": query}

    def process_policy_query(self, query: str) -> Dict[str, Any]:
        return self._run(
            """You are an Enterprise Policy Expert. Analyze the context and provide:
1. Relevant policy sections and requirements
2. Policy implications and applications  
3. Any exceptions or special considerations
4. Compliance obligations related to this policy""",
            query, "policy_analysis"
        )

    def process_analytics_query(self, query: str, data: Optional[Dict] = None) -> Dict[str, Any]:
        return self._run(
            """You are a Business Analytics Specialist. Based on the context, provide:
1. Data analysis and key insights
2. Trend identification and patterns
3. KPI assessment and metrics
4. Data-driven recommendations""",
            query, "analytics"
        )

    def process_compliance_query(self, query: str) -> Dict[str, Any]:
        return self._run(
            """You are a Compliance and Risk Management Specialist. Provide:
1. Relevant regulatory requirements
2. Compliance obligations and deadlines
3. Risk assessment and mitigation strategies
4. Required documentation and audit procedures""",
            query, "compliance"
        )

    def process_general_query(self, query: str) -> Dict[str, Any]:
        return self._run(
            """You are an Enterprise Knowledge Assistant. Based on the context, provide:
1. A clear and comprehensive answer
2. Relevant background and context
3. Applicable policies or procedures
4. Recommended next steps or resources""",
            query, "general"
        )
