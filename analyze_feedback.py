"""Analyze user feedback to improve RAG system performance."""
import json
from pathlib import Path
from collections import Counter
from datetime import datetime


def analyze_feedback():
    """Analyze feedback logged from the Streamlit app."""
    feedback_file = Path("feedback_log.jsonl")

    if not feedback_file.exists():
        print("No feedback log found yet. Run the app and provide feedback!")
        return

    # Read feedback entries
    entries = []
    with open(feedback_file, "r") as f:
        for line in f:
            try:
                entry = json.loads(line.strip())
                entries.append(entry)
            except json.JSONDecodeError:
                continue

    if not entries:
        print("No feedback entries to analyze.")
        return

    # Analyze feedback
    ratings = [e["rating"] for e in entries]
    rating_counts = Counter(ratings)

    print("=" * 60)
    print("FEEDBACK ANALYSIS")
    print("=" * 60)
    print(f"\nTotal Feedback Entries: {len(entries)}\n")

    print("Rating Distribution:")
    print(f"  👍 Helpful:       {rating_counts.get('helpful', 0):3d} ({rating_counts.get('helpful', 0)/len(entries)*100:5.1f}%)")
    print(f"  👎 Not Helpful:   {rating_counts.get('not_helpful', 0):3d} ({rating_counts.get('not_helpful', 0)/len(entries)*100:5.1f}%)")
    print(f"  ⭐ Excellent:     {rating_counts.get('excellent', 0):3d} ({rating_counts.get('excellent', 0)/len(entries)*100:5.1f}%)")

    print(f"\nSatisfaction Rate: {(rating_counts.get('helpful', 0) + rating_counts.get('excellent', 0)) / len(entries) * 100:.1f}%")

    print("\n" + "-" * 60)
    print("Recent Questions (Last 5):\n")

    for i, entry in enumerate(entries[-5:], 1):
        timestamp = entry.get("timestamp", "Unknown")
        question = entry.get("question", "Unknown")
        rating = entry.get("rating", "Unknown")

        rating_emoji = {
            "helpful": "👍",
            "not_helpful": "👎",
            "excellent": "⭐"
        }.get(rating, "❓")

        print(f"{i}. {rating_emoji} [{timestamp}]")
        print(f"   Q: {question[:70]}{'...' if len(question) > 70 else ''}\n")

    print("=" * 60)
    print("\nRecommendations:")
    print("-" * 60)

    if rating_counts.get("not_helpful", 0) > rating_counts.get("helpful", 0):
        print("\n⚠️  Low satisfaction detected. Consider:")
        print("   • Increasing chunk size for more context")
        print("   • Adjusting embedding model to more powerful option")
        print("   • Checking if documents are relevant to questions")
        print("   • Increasing number of retrieved documents")
    elif rating_counts.get("excellent", 0) > len(entries) * 0.5:
        print("\n✅ High satisfaction! System is performing well.")
        print("   Keep the current configuration and add more documents.")
    else:
        print("\n✓ Moderate satisfaction. System is working reasonably well.")
        print("   Monitor performance and adjust parameters as needed.")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    analyze_feedback()
