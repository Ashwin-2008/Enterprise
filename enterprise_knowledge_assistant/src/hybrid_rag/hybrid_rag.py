"""
Hybrid RAG module.

Orchestrates document retrieval and answer generation using Google Gemini.
"""

from typing import List, Dict, Any, Optional
import google.generativeai as genai
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class RAGResponse:
    """Represents a RAG response with sources."""
    answer: str
    sources: List[Dict[str, Any]]
    query: str
    reasoning: str = ""
    confidence_score: float = 0.0


class GeminiLLM:
    """Google Gemini LLM wrapper."""

    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash"):
        self.api_key = api_key
        self.model_name = model_name
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(model_name)
        logger.info(f"Initialized Gemini model: {model_name}")

    def generate(self, prompt: str, temperature: float = 0.7) -> str:
        try:
            response = self.model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=2048
                )
            )
            return response.text
        except Exception as e:
            logger.error(f"Error generating with Gemini: {e}")
            return "Error: Unable to generate response."

    def chat(self, messages: List[Dict[str, str]]) -> str:
        try:
            prompt_parts = [f"{msg.get('role', 'user')}: {msg.get('content', '')}" for msg in messages]
            return self.generate("\n".join(prompt_parts))
        except Exception as e:
            logger.error(f"Error in chat generation: {e}")
            return "Error: Unable to generate response."


class HybridRAG:
    """Hybrid RAG system combining retrieval and generation."""

    def __init__(self, hybrid_retriever, llm: GeminiLLM, max_context_length: int = 4000):
        self.retriever = hybrid_retriever
        self.llm = llm
        self.max_context_length = max_context_length

    def query(self, question: str, top_k: int = 5, include_sources: bool = True,
              system_prompt: str = None) -> RAGResponse:
        try:
            retrieved_docs = self.retriever.search(question, top_k=top_k)

            if not retrieved_docs:
                return RAGResponse(
                    answer="I couldn't find any relevant information to answer your question.",
                    sources=[], query=question
                )

            context = self._prepare_context(retrieved_docs)
            answer = self._generate_answer(question, context, system_prompt)
            sources = self._prepare_sources(retrieved_docs) if include_sources else []

            return RAGResponse(
                answer=answer,
                sources=sources,
                query=question,
                confidence_score=self._calculate_confidence(retrieved_docs)
            )

        except Exception as e:
            logger.error(f"Error in RAG query: {e}")
            return RAGResponse(answer="Error: Unable to process your question.", sources=[], query=question)

    def _prepare_context(self, retrieved_docs: List) -> str:
        context_parts = []
        current_length = 0
        for i, doc in enumerate(retrieved_docs):
            doc_text = f"[Document {i+1}] {doc.text}\n"
            if current_length + len(doc_text) > self.max_context_length:
                break
            context_parts.append(doc_text)
            current_length += len(doc_text)
        return "\n".join(context_parts)

    def _generate_answer(self, question: str, context: str, system_prompt: str = None) -> str:
        if system_prompt is None:
            system_prompt = self._get_default_system_prompt()
        prompt = f"""{system_prompt}

Context:
{context}

Question: {question}

Answer based on the provided context:"""
        return self.llm.generate(prompt)

    def _get_default_system_prompt(self) -> str:
        return """You are an Enterprise Knowledge Assistant. Your task is to provide accurate, helpful, and well-sourced answers based on the provided context documents.

Instructions:
1. Answer the question based ONLY on the information provided in the context documents
2. If the context doesn't contain enough information to answer the question, say so clearly
3. Be concise but comprehensive in your response
4. Maintain a professional tone appropriate for enterprise use
5. Do not make up information not present in the context"""

    def _prepare_sources(self, retrieved_docs: List) -> List[Dict[str, Any]]:
        return [{
            "id": doc.id,
            "text_preview": doc.text[:200] + "..." if len(doc.text) > 200 else doc.text,
            "score": doc.score,
            "source": doc.source,
            "metadata": doc.metadata
        } for doc in retrieved_docs]

    def _calculate_confidence(self, retrieved_docs: List) -> float:
        if not retrieved_docs:
            return 0.0
        top_scores = [doc.score for doc in retrieved_docs[:3]]
        return min(sum(top_scores) / len(top_scores), 1.0)

    def answer_policy_question(self, question: str) -> RAGResponse:
        return self.query(question, top_k=5, system_prompt="""You are a Policy Expert Assistant.
1. Provide clear, accurate policy information based on the context
2. Include relevant policy numbers or sections when available
3. Maintain strict adherence to documented policies""")

    def answer_employee_question(self, question: str) -> RAGResponse:
        return self.query(question, top_k=5, system_prompt="""You are an HR Assistant.
1. Provide helpful information about employee procedures, benefits, and policies
2. Be empathetic and professional in tone
3. Ensure confidentiality and privacy guidelines are followed""")

    def answer_compliance_question(self, question: str) -> RAGResponse:
        return self.query(question, top_k=5, system_prompt="""You are a Compliance Expert Assistant.
1. Provide precise compliance information with attention to regulatory requirements
2. Highlight critical compliance obligations and deadlines
3. Reference specific regulations or frameworks when applicable""")

    def get_rag_stats(self) -> Dict[str, Any]:
        retrieval_stats = self.retriever.get_retrieval_stats()
        return {
            "llm_model": self.llm.model_name,
            "max_context_length": self.max_context_length,
            **retrieval_stats
        }
