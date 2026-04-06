from collections import Counter
from app.models.evaluation import PhaseBreakdown
from app.models.transcript import ParsedTranscript


class TimelineEngine:
    """Generate timeline breakdown of workflow phases."""
    
    def generate_timeline(self, parsed_transcript: ParsedTranscript) -> list[PhaseBreakdown]:
        """Create phase breakdown for timeline visualization."""
        if not parsed_transcript.interactions:
            return []
        
        # Group interactions by phase
        phase_groups = self._group_by_phase(parsed_transcript)
        
        # Calculate breakdown for each phase
        timeline = []
        total_interactions = len(parsed_transcript.interactions)
        
        for phase, interactions in phase_groups.items():
            # Get primary intent for this phase
            intents = [i.intent for i in interactions]
            primary_intent = Counter(intents).most_common(1)[0][0] if intents else "other"
            
            # Calculate confidence based on phase consistency
            confidence = self._calculate_phase_confidence(interactions)
            
            timeline.append(PhaseBreakdown(
                phase=phase,
                duration_percent=round((len(interactions) / total_interactions) * 100, 1),
                interaction_count=len(interactions),
                primary_intent=primary_intent,
                confidence=round(confidence, 2)
            ))
        
        # Sort by typical workflow order
        phase_order = {"planning": 0, "implementation": 1, "debugging": 2}
        timeline.sort(key=lambda x: phase_order.get(x.phase, 3))
        
        return timeline
    
    def _group_by_phase(self, parsed_transcript: ParsedTranscript) -> dict:
        """Group interactions by their phase."""
        phase_groups = {}
        
        for interaction in parsed_transcript.interactions:
            phase = interaction.phase or "unknown"
            if phase not in phase_groups:
                phase_groups[phase] = []
            phase_groups[phase].append(interaction)
        
        return phase_groups
    
    def _calculate_phase_confidence(self, interactions: list) -> float:
        """Calculate confidence in phase classification."""
        if not interactions:
            return 0.0
        
        # Confidence factors:
        # 1. Intent consistency within phase
        intents = [i.intent for i in interactions]
        intent_counts = Counter(intents)
        most_common_count = intent_counts.most_common(1)[0][1] if intent_counts else 0
        intent_consistency = most_common_count / len(interactions)
        
        # 2. Phase length (longer phases = more confident)
        length_factor = min(len(interactions) / 5, 1.0)  # Cap at 5 interactions
        
        # 3. Clear transitions (first/last interactions match phase)
        # This is a simplified heuristic
        transition_clarity = 0.8  # Default assumption
        
        # Weighted combination
        confidence = (
            intent_consistency * 0.5 +
            length_factor * 0.3 +
            transition_clarity * 0.2
        )
        
        return confidence
