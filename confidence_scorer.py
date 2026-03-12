"""Answer confidence scoring based on retrieval quality metrics."""
from typing import List, Dict
import numpy as np
from langchain_core.documents import Document


class ConfidenceScorer:
    """Scores answer confidence based on retrieval quality metrics."""

    def __init__(
        self,
        weights: Dict[str, float] = None,
        feedback_history: Dict[str, List[str]] = None
    ):
        """Initialize the confidence scorer.

        Args:
            weights: Weight distribution for scoring factors
                - 'semantic_similarity': Weight for average semantic similarity (default: 0.40)
                - 'spread': Weight for top-k score spread (default: 0.30)
                - 'cross_encoder': Weight for cross-encoder scores (default: 0.20)
                - 'feedback_history': Weight for historical feedback (default: 0.10)
            feedback_history: Dict mapping question patterns to feedback ratings
        """
        # Default weights
        self.weights = weights or {
            'semantic_similarity': 0.40,
            'spread': 0.30,
            'cross_encoder': 0.20,
            'feedback_history': 0.10
        }

        # Normalize weights to sum to 1.0
        total = sum(self.weights.values())
        self.weights = {k: v / total for k, v in self.weights.items()}

        self.feedback_history = feedback_history or {}

    def score(
        self,
        query: str,
        documents: List[Document],
        semantic_scores: List[float] = None,
        cross_encoder_scores: List[float] = None
    ) -> Dict[str, float]:
        """Calculate confidence score for an answer.

        Args:
            query: User query string
            documents: Retrieved documents
            semantic_scores: List of semantic similarity scores (0-1)
            cross_encoder_scores: List of cross-encoder scores

        Returns:
            Dict with:
                - 'overall': Overall confidence score (0-100)
                - 'semantic_similarity': Component score
                - 'spread': Component score
                - 'cross_encoder': Component score
                - 'feedback_history': Component score
        """
        if not documents:
            return {
                'overall': 0.0,
                'semantic_similarity': 0.0,
                'spread': 0.0,
                'cross_encoder': 0.0,
                'feedback_history': 0.0
            }

        # Calculate component scores
        semantic_sim_score = self._calculate_semantic_similarity_score(semantic_scores)
        spread_score = self._calculate_spread_score(semantic_scores)
        cross_encoder_score = self._calculate_cross_encoder_score(cross_encoder_scores)
        feedback_score = self._calculate_feedback_score(query)

        # Combine scores using weights
        overall_score = (
            semantic_sim_score * self.weights.get('semantic_similarity', 0.4) +
            spread_score * self.weights.get('spread', 0.3) +
            cross_encoder_score * self.weights.get('cross_encoder', 0.2) +
            feedback_score * self.weights.get('feedback_history', 0.1)
        )

        return {
            'overall': float(overall_score),
            'semantic_similarity': float(semantic_sim_score),
            'spread': float(spread_score),
            'cross_encoder': float(cross_encoder_score),
            'feedback_history': float(feedback_score)
        }

    def _calculate_semantic_similarity_score(self, scores: List[float]) -> float:
        """Calculate semantic similarity component score.

        Higher average similarity = higher confidence.

        Args:
            scores: List of semantic similarity scores (0-1)

        Returns:
            Score from 0-100
        """
        if not scores or len(scores) == 0:
            return 0.0

        # Average of scores, scaled to 0-100
        avg_similarity = np.mean(scores)
        return float(avg_similarity * 100)

    def _calculate_spread_score(self, scores: List[float]) -> float:
        """Calculate spread component score.

        Large spread between top-1 and top-2 indicates high confidence.
        Small spread indicates uncertainty.

        Args:
            scores: List of semantic similarity scores (0-1)

        Returns:
            Score from 0-100
        """
        if not scores or len(scores) < 2:
            return 50.0  # Neutral if not enough scores

        top1 = scores[0]
        top2 = scores[1]

        # Spread: how much higher is top-1 than top-2?
        spread = top1 - top2

        # Normalize spread to 0-100
        # Max spread is ~1.0, scale it
        spread_score = min(100.0, spread * 200.0)

        return float(spread_score)

    def _calculate_cross_encoder_score(self, scores: List[float]) -> float:
        """Calculate cross-encoder component score.

        Higher cross-encoder scores = higher relevance = higher confidence.

        Args:
            scores: List of cross-encoder scores (typically 0-1 or can be higher)

        Returns:
            Score from 0-100
        """
        if not scores or len(scores) == 0:
            return 50.0  # Neutral if not available

        # Use top cross-encoder score, scale to 0-100
        top_score = scores[0]

        # Cross-encoder scores are typically 0-1 range, but can exceed 1
        # Clamp to 0-1 and scale
        clamped_score = min(1.0, max(0.0, top_score))
        cross_encoder_score = clamped_score * 100.0

        return float(cross_encoder_score)

    def _calculate_feedback_score(self, query: str) -> float:
        """Calculate feedback history component score.

        If we've seen similar questions before, use historical feedback to
        estimate confidence. Higher positive feedback = higher confidence.

        Args:
            query: User query string

        Returns:
            Score from 0-100
        """
        # Simple implementation: look for exact match or similar question
        # In production, could use semantic similarity to find similar questions

        # For now, if question not in history, return neutral score
        if query not in self.feedback_history:
            return 50.0  # Neutral

        feedback_list = self.feedback_history.get(query, [])
        if not feedback_list:
            return 50.0

        # Count positive vs negative feedback
        positive = feedback_list.count('helpful') + feedback_list.count('excellent')
        negative = feedback_list.count('not_helpful')

        if len(feedback_list) == 0:
            return 50.0

        # Positive feedback ratio scaled to 0-100
        positive_ratio = positive / len(feedback_list)
        return float(positive_ratio * 100.0)

    def update_feedback(self, query: str, rating: str):
        """Update feedback history for a query.

        Args:
            query: User query string
            rating: User feedback rating ('helpful', 'not_helpful', 'excellent')
        """
        if query not in self.feedback_history:
            self.feedback_history[query] = []

        self.feedback_history[query].append(rating)

    def get_confidence_label(self, score: float) -> str:
        """Get a human-readable label for a confidence score.

        Args:
            score: Confidence score (0-100)

        Returns:
            Label: "Very High", "High", "Medium", "Low", or "Very Low"
        """
        if score >= 80:
            return "Very High"
        elif score >= 65:
            return "High"
        elif score >= 50:
            return "Medium"
        elif score >= 35:
            return "Low"
        else:
            return "Very Low"

    def get_confidence_emoji(self, score: float) -> str:
        """Get an emoji representation of confidence.

        Args:
            score: Confidence score (0-100)

        Returns:
            Emoji representation
        """
        if score >= 80:
            return "🟢"  # Green
        elif score >= 65:
            return "🟡"  # Yellow
        elif score >= 50:
            return "🟠"  # Orange
        else:
            return "🔴"  # Red
