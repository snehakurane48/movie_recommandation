"""Utility to generate human‑readable reasons for hybrid recommendations.

The function decides which component contributed most to the final hybrid score.
If both scores are equal we fall back to a generic explanation.
"""

def generate_reason(content_score: float, collaborative_score: float) -> str:
    """Return an explanation string based on the relative contribution.

    * If the content score is strictly higher than the collaborative score, the
      recommendation is presented as being based on *similar content*.
    * If the collaborative score is higher, we say it reflects *users with similar
      preferences*.
    * If they are equal (or within a tiny epsilon) we give a neutral message.
    """
    eps = 1e-5
    if content_score - collaborative_score > eps:
        return "Recommended because its content is similar to movies you like."
    if collaborative_score - content_score > eps:
        return "Recommended based on preferences of similar users."
    return "Recommended based on combined content and collaborative signals."
