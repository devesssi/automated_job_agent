import re

def calculate_semantic_score(target: str, candidate: str) -> float:
    """
    Problem-Agnostic Semantic Matcher with Absolute Anchors (+91, +1).
    Returns a score from 0.0 to 1.0.
    """
    target = target.lower().strip()
    candidate = candidate.lower().strip()
    
    if not target or not candidate:
        return 0.0
        
    # RULE 1: Exact Match (Absolute)
    if target == candidate:
        return 1.0
        
    # RULE 2: Country / Dial Code Anchor (Absolute Proof)
    # If target matches a country, and candidate contains the dial code, it's 100%
    dial_codes = {
        "india": "+91",
        "united states": "+1",
        "usa": "+1",
        "united kingdom": "+44",
        "uk": "+44",
        "canada": "+1",
        "australia": "+61"
    }
    
    if target in dial_codes and dial_codes[target] in candidate:
        return 1.0 # UPGRADED TO 1.0
        
    # RULE 3: Keyword Overlap (Stemming-like)
    target_words = set(re.findall(r'\w+', target))
    candidate_words = set(re.findall(r'\w+', candidate))
    
    # Pre-processing: Strip common suffixes (Agnostic Stemming)
    def stem(word):
        suffixes = ["ing", "ed", "s", "es", "ly", "er", "est"]
        for s in suffixes:
            if word.endswith(s) and len(word) > 4:
                return word[:-len(s)]
        return word
        
    t_stems = {stem(w) for w in target_words}
    c_stems = {stem(w) for w in candidate_words}
    
    intersection = t_stems.intersection(c_stems)
    if intersection:
        # RULE 3a: Whole keyword match (Absolute Priority)
        # If the target is 'India' and candidate contains 'India' as a word
        if target in candidate_words:
             return 0.98

        # Score based on how many target words are matched in the candidate
        overlap_score = len(intersection) / len(t_stems)
        # Length penalty to avoid 'Indian Ocean' matching 'India'
        length_ratio = min(len(target) / len(candidate), 1.0)
        return overlap_score * 0.7 + length_ratio * 0.3
        
    # RULE 4: Starts With (High Priority)
    if candidate.startswith(target):
        return 0.9
        
    # RULE 5: Substring match (Lowest priority)
    if target in candidate:
        return 0.4
        
    return 0.0
