"""
Query Router module.

Intelligently routes queries to appropriate handlers based on content analysis.
"""

from typing import Dict, Any, List, Optional, Tuple
import re
from enum import Enum
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


class QueryType(Enum):
    """Types of queries that can be routed."""
    POLICY = "policy"
    EMPLOYEE = "employee"
    ANALYTICS = "analytics"
    COMPLIANCE = "compliance"
    MIXED = "mixed"
    GENERAL = "general"


@dataclass
class QueryClassification:
    """Query classification result."""
    query_type: QueryType
    confidence: float
    keywords: List[str]
    reasoning: str
    suggested_handler: str


class QueryRouter:
    """Routes queries to appropriate handlers based on content analysis."""

    def __init__(self):
        """Initialize query router with keyword patterns."""

        self.patterns = {
            QueryType.POLICY: {
                "keywords": [
                    "policy", "procedure", "guideline", "rule", "regulation",
                    "standard", "protocol", "requirement", "mandate", "directive",
                    "cybersecurity", "privacy", "data protection", "code of conduct",
                    "ethics", "acceptable use", "security", "compliance policy",
                    "hr policy", "leave policy", "travel policy", "expense policy"
                ],
                "phrases": [
                    "what is the policy", "policy regarding", "according to policy",
                    "company policy", "policy states", "policy requires",
                    "procedure for", "guidelines on", "rules about"
                ],
                "confidence_boost": 0.3
            },
            QueryType.EMPLOYEE: {
                "keywords": [
                    "employee", "staff", "personnel", "worker", "team member",
                    "hire", "hiring", "onboarding", "termination", "resignation",
                    "salary", "compensation", "benefits", "vacation", "leave",
                    "performance", "review", "evaluation", "promotion",
                    "department", "manager", "supervisor", "direct report",
                    "contact information", "phone number", "email address"
                ],
                "phrases": [
                    "who is", "find employee", "employee information",
                    "contact details", "works in", "manager of",
                    "team members", "staff in", "employees in"
                ],
                "confidence_boost": 0.2
            },
            QueryType.ANALYTICS: {
                "keywords": [
                    "analytics", "metrics", "statistics", "data", "report",
                    "chart", "graph", "trend", "analysis", "insights",
                    "performance", "kpi", "dashboard", "measure", "count",
                    "total", "average", "percentage", "rate", "ratio",
                    "budget", "cost", "revenue", "profit", "expenses",
                    "productivity", "efficiency", "utilization", "growth"
                ],
                "phrases": [
                    "how many", "show me", "what is the", "generate report",
                    "analyze", "statistics on", "metrics for", "data about",
                    "performance of", "trends in", "comparison between"
                ],
                "confidence_boost": 0.25
            },
            QueryType.COMPLIANCE: {
                "keywords": [
                    "compliance", "regulatory", "audit", "risk", "governance",
                    "sox", "gdpr", "hipaa", "pci", "iso", "certification",
                    "legal", "law", "statute", "regulation", "requirement",
                    "violation", "penalty", "fine", "investigation",
                    "reporting", "documentation", "evidence", "control",
                    "security", "privacy", "data protection", "breach"
                ],
                "phrases": [
                    "compliance with", "regulatory requirement", "audit trail",
                    "risk assessment", "legal requirement", "must comply",
                    "regulatory framework", "compliance check", "audit finding"
                ],
                "confidence_boost": 0.35
            }
        }

        self.mixed_indicators = [
            "and", "also", "additionally", "furthermore", "moreover",
            "both", "either", "as well as", "along with", "including"
        ]

    def classify_query(self, query: str) -> QueryClassification:
        """Classify query into appropriate type."""
        query_lower = query.lower()
        scores = {}
        found_keywords = {}

        for query_type, patterns in self.patterns.items():
            score = 0
            keywords = []

            for keyword in patterns["keywords"]:
                if keyword in query_lower:
                    score += 1
                    keywords.append(keyword)

            for phrase in patterns["phrases"]:
                if phrase in query_lower:
                    score += 2
                    keywords.append(phrase)

            if score > 0:
                score += patterns["confidence_boost"]

            scores[query_type] = score
            found_keywords[query_type] = keywords

        mixed_score = sum(1 for indicator in self.mixed_indicators if indicator in query_lower)
        high_score_types = [t for t, s in scores.items() if s > 1.5]

        if mixed_score > 0 and len(high_score_types) > 1:
            return QueryClassification(
                query_type=QueryType.MIXED,
                confidence=0.7 + (mixed_score * 0.1),
                keywords=sum(found_keywords.values(), []),
                reasoning=f"Multiple query types detected: {[t.value for t in high_score_types]}",
                suggested_handler="mixed"
            )

        if scores:
            best_type = max(scores, key=scores.get)
            best_score = scores[best_type]

            if best_score > 1.0:
                confidence = min(best_score / 5.0, 0.95)
                return QueryClassification(
                    query_type=best_type,
                    confidence=confidence,
                    keywords=found_keywords[best_type],
                    reasoning=f"Strong match for {best_type.value} keywords",
                    suggested_handler=best_type.value
                )

        return QueryClassification(
            query_type=QueryType.GENERAL,
            confidence=0.5,
            keywords=[],
            reasoning="No specific patterns matched, defaulting to general query",
            suggested_handler="general"
        )

    def route_query(self, query: str, available_handlers: List[str] = None) -> Dict[str, Any]:
        """Route query to appropriate handler."""
        classification = self.classify_query(query)

        if available_handlers is None:
            available_handlers = ["rag", "database", "analytics", "agents", "mixed"]

        routing = {
            "query": query,
            "classification": classification,
            "primary_handler": None,
            "secondary_handlers": [],
            "processing_strategy": "single",
            "parameters": {}
        }

        if classification.query_type == QueryType.POLICY:
            routing["primary_handler"] = "rag" if "rag" in available_handlers else "agents"
            routing["parameters"] = {"query_type": "policy", "use_policy_prompt": True}

        elif classification.query_type == QueryType.EMPLOYEE:
            routing["primary_handler"] = "database" if "database" in available_handlers else "rag"
            routing["parameters"] = {"query_type": "employee", "focus_tables": ["employees", "departments"]}

        elif classification.query_type == QueryType.ANALYTICS:
            routing["primary_handler"] = "analytics" if "analytics" in available_handlers else "database"
            routing["parameters"] = {"query_type": "analytics", "generate_charts": True}

        elif classification.query_type == QueryType.COMPLIANCE:
            routing["primary_handler"] = "agents" if "agents" in available_handlers else "rag"
            routing["parameters"] = {"query_type": "compliance", "agent_type": "compliance"}

        elif classification.query_type == QueryType.MIXED:
            routing["processing_strategy"] = "mixed"
            routing["primary_handler"] = "mixed" if "mixed" in available_handlers else "agents"

            secondary = []
            if any(k in classification.keywords for k in self.patterns[QueryType.EMPLOYEE]["keywords"]):
                secondary.append("database")
            if any(k in classification.keywords for k in self.patterns[QueryType.POLICY]["keywords"]):
                secondary.append("rag")
            if any(k in classification.keywords for k in self.patterns[QueryType.ANALYTICS]["keywords"]):
                secondary.append("analytics")

            routing["secondary_handlers"] = secondary
            routing["parameters"] = {"query_type": "mixed", "combine_results": True}

        else:  # GENERAL
            routing["primary_handler"] = "rag" if "rag" in available_handlers else "agents"
            routing["parameters"] = {"query_type": "general"}

        return routing

    def analyze_query_intent(self, query: str) -> Dict[str, Any]:
        """Perform detailed analysis of query intent."""
        query_lower = query.lower()

        analysis = {
            "query": query,
            "intent_signals": {
                "question_words": [],
                "action_verbs": [],
                "entities": [],
                "time_references": [],
                "comparison_terms": []
            },
            "complexity": "simple",
            "expected_response_type": "text",
            "requires_data_access": False,
            "requires_computation": False
        }

        question_words = ["what", "who", "where", "when", "why", "how", "which", "whose"]
        analysis["intent_signals"]["question_words"] = [w for w in question_words if w in query_lower]

        action_verbs = ["show", "find", "get", "retrieve", "search", "list", "count", "calculate", "analyze", "compare"]
        analysis["intent_signals"]["action_verbs"] = [v for v in action_verbs if v in query_lower]

        time_refs = ["today", "yesterday", "this week", "last month", "this year", "recent", "current", "latest"]
        analysis["intent_signals"]["time_references"] = [t for t in time_refs if t in query_lower]

        comparison_terms = ["compare", "versus", "vs", "difference", "between", "higher", "lower", "best", "worst"]
        analysis["intent_signals"]["comparison_terms"] = [c for c in comparison_terms if c in query_lower]

        complexity_indicators = [
            len(analysis["intent_signals"]["question_words"]) > 1,
            len(analysis["intent_signals"]["comparison_terms"]) > 0,
            len(query.split()) > 10,
            " and " in query_lower or " or " in query_lower,
            "both" in query_lower or "either" in query_lower
        ]

        if sum(complexity_indicators) >= 2:
            analysis["complexity"] = "complex"
        elif sum(complexity_indicators) == 1:
            analysis["complexity"] = "moderate"

        if any(word in query_lower for word in ["how many", "count", "number of", "total"]):
            analysis["expected_response_type"] = "numeric"
        elif any(word in query_lower for word in ["list", "show all", "who are"]):
            analysis["expected_response_type"] = "list"
        elif any(word in query_lower for word in ["chart", "graph", "plot", "visualize"]):
            analysis["expected_response_type"] = "chart"

        data_indicators = ["employee", "department", "project", "ticket", "budget", "salary"]
        analysis["requires_data_access"] = any(indicator in query_lower for indicator in data_indicators)

        computation_indicators = ["calculate", "average", "sum", "total", "percentage", "rate"]
        analysis["requires_computation"] = any(indicator in query_lower for indicator in computation_indicators)

        return analysis

    def get_routing_confidence(self, query: str) -> Dict[str, float]:
        """Get confidence scores for all possible routing options."""
        classification = self.classify_query(query)
        analysis = self.analyze_query_intent(query)

        confidences = {
            "rag": 0.3,
            "database": 0.1,
            "analytics": 0.1,
            "agents": 0.2,
            "mixed": 0.1
        }

        if classification.query_type == QueryType.POLICY:
            confidences["rag"] += 0.4
            confidences["agents"] += 0.3
        elif classification.query_type == QueryType.EMPLOYEE:
            confidences["database"] += 0.5
            confidences["rag"] += 0.2
        elif classification.query_type == QueryType.ANALYTICS:
            confidences["analytics"] += 0.5
            confidences["database"] += 0.3
        elif classification.query_type == QueryType.COMPLIANCE:
            confidences["agents"] += 0.4
            confidences["rag"] += 0.3
        elif classification.query_type == QueryType.MIXED:
            confidences["mixed"] += 0.4
            confidences["agents"] += 0.3

        if analysis["requires_data_access"]:
            confidences["database"] += 0.2
        if analysis["requires_computation"]:
            confidences["analytics"] += 0.2
        if analysis["complexity"] == "complex":
            confidences["agents"] += 0.2
            confidences["mixed"] += 0.2

        max_confidence = max(confidences.values())
        if max_confidence > 1.0:
            for handler in confidences:
                confidences[handler] = confidences[handler] / max_confidence

        return confidences
