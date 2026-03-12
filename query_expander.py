"""Query expansion for generating alternative question phrasings."""
from typing import List
import os


class QueryExpander:
    """Expands queries with alternative phrasings for better retrieval coverage."""

    def __init__(self, llm=None, method: str = "llm", num_variants: int = 2):
        """Initialize the query expander.

        Args:
            llm: LangChain LLM instance (for LLM-based expansion)
            method: Expansion method - "llm" or "keyword"
            num_variants: Number of query variants to generate (plus original)
        """
        self.llm = llm
        self.method = method
        self.num_variants = num_variants

    def expand(self, query: str) -> List[str]:
        """Expand a query into multiple variants.

        Args:
            query: Original query string

        Returns:
            List of query variants (includes original)
        """
        if self.method == "llm":
            return self._expand_llm(query)
        elif self.method == "keyword":
            return self._expand_keyword(query)
        else:
            # Fallback: return original query only
            return [query]

    def _expand_llm(self, query: str) -> List[str]:
        """Expand query using LLM-based generation.

        Args:
            query: Original query string

        Returns:
            List of query variants
        """
        if self.llm is None:
            return [query]

        try:
            # Create a prompt for LLM to generate alternative phrasings
            prompt = f"""You are a query expansion expert. Given a question, generate {self.num_variants} alternative ways to ask the same question. Be concise.

Original question: {query}

Generate {self.num_variants} alternative phrasings (one per line, no numbering):"""

            # Generate variants
            response = self.llm.invoke(prompt)
            response_text = response.content if hasattr(response, "content") else str(response)

            # Parse variants
            variants = [query]  # Include original
            lines = response_text.strip().split('\n')

            for line in lines:
                # Skip empty lines and lines that look like numbering
                line = line.strip()
                if line and not line[0].isdigit():
                    variants.append(line)
                    if len(variants) >= self.num_variants + 1:  # +1 for original
                        break

            return variants[:self.num_variants + 1]

        except Exception as e:
            print(f"LLM-based expansion failed: {e}. Using original query only.")
            return [query]

    def _expand_keyword(self, query: str) -> List[str]:
        """Expand query using keyword-based synonyms.

        Args:
            query: Original query string

        Returns:
            List of query variants
        """
        # Simple keyword synonym mapping
        synonym_map = {
            "policies": ["rules", "guidelines", "regulations", "standards"],
            "what": ["tell me about", "explain", "describe"],
            "how": ["what is the process for", "in what way"],
            "why": ["what is the reason for", "explain the reason"],
            "employee": ["staff", "worker", "person"],
            "company": ["organization", "enterprise", "business"],
            "fleet": ["vehicles", "cars", "trucks"],
            "sustainability": ["environmental", "green", "eco-friendly"],
        }

        variants = [query]

        # Simple keyword replacement strategy
        query_lower = query.lower()

        for keyword, synonyms in synonym_map.items():
            if keyword in query_lower:
                for synonym in synonyms:
                    variant = query_lower.replace(keyword, synonym)
                    # Preserve original capitalization if original query had it
                    if query[0].isupper() and variant[0].islower():
                        variant = variant[0].upper() + variant[1:]
                    variants.append(variant)
                    if len(variants) >= self.num_variants + 1:
                        break

            if len(variants) >= self.num_variants + 1:
                break

        return variants[:self.num_variants + 1]

    def get_expansion_summary(self, query: str) -> str:
        """Get a human-readable summary of query expansion.

        Args:
            query: Original query string

        Returns:
            Summary string describing the expansion
        """
        variants = self.expand(query)
        if len(variants) <= 1:
            return "No expansion needed"

        summary = f"Expanded to {len(variants)} variants:\n"
        for i, variant in enumerate(variants):
            prefix = "Original:" if i == 0 else f"Variant {i}:"
            summary += f"  {prefix} {variant}\n"

        return summary.strip()
