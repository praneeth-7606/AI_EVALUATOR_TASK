from collections import Counter
from app.models.transcript import ParsedTranscript
from app.models.evaluation import WorkflowFeatures


class WorkflowPattern:
    """Represents a detected workflow pattern."""
    def __init__(self, name: str, confidence: float, effectiveness: float, description: str, recommendation: str):
        self.name = name
        self.confidence = confidence
        self.effectiveness = effectiveness
        self.description = description
        self.recommendation = recommendation


class PatternEngine:
    """Detects and analyzes workflow patterns."""
    
    def detect_pattern(self, parsed_transcript: ParsedTranscript, features: WorkflowFeatures, overall_score: float) -> dict:
        """Detect the dominant workflow pattern."""
        
        patterns = []
        
        # Pattern 1: Iterative Refinement
        iterative_score = self._score_iterative_refinement(parsed_transcript, features)
        if iterative_score > 0.6:
            patterns.append(WorkflowPattern(
                name="Iterative Refinement",
                confidence=iterative_score,
                effectiveness=overall_score,
                description="You make small, focused changes and validate frequently. This approach minimizes risk and builds understanding incrementally.",
                recommendation="Excellent approach! Consider adding more upfront planning to reduce total iterations."
            ))
        
        # Pattern 2: Test-Driven Development
        tdd_score = self._score_test_driven(parsed_transcript, features)
        if tdd_score > 0.6:
            patterns.append(WorkflowPattern(
                name="Test-Driven Development",
                confidence=tdd_score,
                effectiveness=overall_score,
                description="You prioritize testing and validation throughout the workflow. Tests guide your implementation decisions.",
                recommendation="Strong validation mindset! Maintain this discipline as complexity grows."
            ))
        
        # Pattern 3: Exploratory Learning
        exploratory_score = self._score_exploratory(parsed_transcript, features)
        if exploratory_score > 0.6:
            patterns.append(WorkflowPattern(
                name="Exploratory Learning",
                confidence=exploratory_score,
                effectiveness=overall_score,
                description="You ask many questions and explore different approaches before committing. This builds deep understanding.",
                recommendation="Good for learning! Once familiar, try more direct implementation to improve efficiency."
            ))
        
        # Pattern 4: Big Bang Approach
        bigbang_score = self._score_big_bang(parsed_transcript, features)
        if bigbang_score > 0.6:
            patterns.append(WorkflowPattern(
                name="Big Bang Approach",
                confidence=bigbang_score,
                effectiveness=overall_score,
                description="You make large, comprehensive changes in single iterations. This can be fast but risky.",
                recommendation="Consider breaking down into smaller, testable increments to reduce debugging time."
            ))
        
        # Pattern 5: Systematic Debugger
        systematic_score = self._score_systematic_debugging(parsed_transcript, features)
        if systematic_score > 0.6:
            patterns.append(WorkflowPattern(
                name="Systematic Debugger",
                confidence=systematic_score,
                effectiveness=overall_score,
                description="You debug methodically with clear hypotheses and targeted tests. Errors are resolved efficiently.",
                recommendation="Excellent debugging discipline! This approach scales well to complex problems."
            ))
        
        # Pattern 6: Copy-Paste Engineer (Anti-pattern)
        copypaste_score = self._score_copy_paste(parsed_transcript, features)
        if copypaste_score > 0.6:
            patterns.append(WorkflowPattern(
                name="Copy-Paste Engineering",
                confidence=copypaste_score,
                effectiveness=max(overall_score - 2.0, 0),  # Penalty
                description="You frequently repeat similar queries without adapting. This suggests limited understanding of solutions.",
                recommendation="Focus on understanding why solutions work. Ask follow-up questions about implementation details."
            ))
        
        # Return dominant pattern or default
        if patterns:
            dominant = max(patterns, key=lambda p: p.confidence)
            return {
                "pattern_name": dominant.name,
                "confidence": round(dominant.confidence, 2),
                "effectiveness": round(dominant.effectiveness, 2),
                "description": dominant.description,
                "recommendation": dominant.recommendation,
                "is_anti_pattern": dominant.name == "Copy-Paste Engineering"
            }
        
        # Default pattern
        return {
            "pattern_name": "Balanced Workflow",
            "confidence": 0.70,
            "effectiveness": round(overall_score, 2),
            "description": "You use a mix of approaches without a dominant pattern. This flexibility can be effective.",
            "recommendation": "Continue adapting your approach to the problem at hand. Consider developing stronger patterns for recurring tasks."
        }
    
    def _score_iterative_refinement(self, parsed: ParsedTranscript, features: WorkflowFeatures) -> float:
        """Score for iterative refinement pattern."""
        score = 0.0
        
        # Many interactions with moderate length
        if 8 <= features.num_turns <= 20:
            score += 0.3
        
        # Low repeated queries (not stuck)
        if features.num_repeated_queries <= 2:
            score += 0.3
        
        # Multiple debug cycles but not excessive
        if 1 <= features.debug_cycles <= 3:
            score += 0.2
        
        # Validation present
        if features.validation_present:
            score += 0.2
        
        return min(score, 1.0)
    
    def _score_test_driven(self, parsed: ParsedTranscript, features: WorkflowFeatures) -> float:
        """Score for test-driven development pattern."""
        score = 0.0
        
        # High validation mentions
        if features.validation_mentions >= 3:
            score += 0.4
        
        # Validation present
        if features.validation_present:
            score += 0.3
        
        # Check for test-related intents early in workflow
        early_validation = sum(1 for i in parsed.interactions[:len(parsed.interactions)//2] 
                              if i.intent == "validation")
        if early_validation >= 1:
            score += 0.3
        
        return min(score, 1.0)
    
    def _score_exploratory(self, parsed: ParsedTranscript, features: WorkflowFeatures) -> float:
        """Score for exploratory learning pattern."""
        score = 0.0
        
        # Many "learn" intents
        learn_count = sum(1 for i in parsed.interactions if i.intent == "learn")
        if learn_count >= 3:
            score += 0.4
        
        # Many clarifications
        if features.num_clarifications >= 2:
            score += 0.3
        
        # Longer prompts (asking detailed questions)
        if features.avg_prompt_length >= 30:
            score += 0.3
        
        return min(score, 1.0)
    
    def _score_big_bang(self, parsed: ParsedTranscript, features: WorkflowFeatures) -> float:
        """Score for big bang approach."""
        score = 0.0
        
        # Few interactions
        if features.num_turns <= 5:
            score += 0.4
        
        # Long prompts (comprehensive requests)
        if features.avg_prompt_length >= 50:
            score += 0.3
        
        # Few debug cycles
        if features.debug_cycles <= 1:
            score += 0.3
        
        return min(score, 1.0)
    
    def _score_systematic_debugging(self, parsed: ParsedTranscript, features: WorkflowFeatures) -> float:
        """Score for systematic debugging pattern."""
        score = 0.0
        
        # Multiple debug cycles but efficient
        if 2 <= features.debug_cycles <= 4:
            score += 0.3
        
        # Low repeated queries (not stuck in loops)
        if features.num_repeated_queries <= 1:
            score += 0.3
        
        # Solution found
        if features.solution_found:
            score += 0.2
        
        # Check for debugging phase
        debug_phase_count = sum(1 for i in parsed.interactions if i.phase == "debugging")
        if debug_phase_count >= 2:
            score += 0.2
        
        return min(score, 1.0)
    
    def _score_copy_paste(self, parsed: ParsedTranscript, features: WorkflowFeatures) -> float:
        """Score for copy-paste anti-pattern."""
        score = 0.0
        
        # High repeated queries
        if features.num_repeated_queries >= 4:
            score += 0.5
        
        # Many clarifications (not understanding)
        if features.num_clarifications >= 3:
            score += 0.3
        
        # High debug cycles (trial and error)
        if features.debug_cycles >= 5:
            score += 0.2
        
        return min(score, 1.0)
    
    def analyze_prompt_quality(self, parsed: ParsedTranscript) -> dict:
        """Analyze the quality of user prompts."""
        user_queries = [i.user_query for i in parsed.interactions]
        
        if not user_queries:
            return {
                "average_length": 0,
                "specificity_score": 0,
                "best_prompt": "",
                "improvement_suggestion": "No prompts to analyze"
            }
        
        # Calculate average length
        lengths = [len(q.split()) for q in user_queries]
        avg_length = sum(lengths) / len(lengths)
        
        # Specificity score (based on length and detail indicators)
        specificity_indicators = ["with", "using", "that", "should", "must", "include", "for", "to"]
        specificity_scores = []
        for query in user_queries:
            query_lower = query.lower()
            indicator_count = sum(1 for ind in specificity_indicators if ind in query_lower)
            word_count = len(query.split())
            # Score based on length and indicators
            spec_score = min((word_count / 30) * 5 + (indicator_count / 3) * 5, 10)
            specificity_scores.append(spec_score)
        
        avg_specificity = sum(specificity_scores) / len(specificity_scores) if specificity_scores else 0
        
        # Find best prompt (longest with high specificity)
        best_idx = max(range(len(user_queries)), key=lambda i: lengths[i] * specificity_scores[i])
        best_prompt = user_queries[best_idx][:100] + "..." if len(user_queries[best_idx]) > 100 else user_queries[best_idx]
        
        # Generate improvement suggestion
        if avg_length < 10:
            improvement = "Add more context and details to your prompts. Specify requirements, constraints, and expected outcomes."
        elif avg_length > 60:
            improvement = "Consider breaking down complex requests into smaller, focused prompts for better results."
        elif avg_specificity < 5:
            improvement = "Be more specific about requirements. Use phrases like 'with', 'using', 'should include' to clarify intent."
        else:
            improvement = "Your prompts are well-structured! Continue providing clear context and specific requirements."
        
        return {
            "average_length": round(avg_length, 1),
            "specificity_score": round(avg_specificity, 1),
            "best_prompt": best_prompt,
            "improvement_suggestion": improvement
        }
