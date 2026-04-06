from app.config.settings import get_settings
from app.models.evaluation import WorkflowFeatures, WorkflowScores, ConfidenceScore
from app.utils.metrics import clamp, weighted_sum


class ScoringEngine:
    def __init__(self) -> None:
        self.settings = get_settings()

    def compute_scores(self, features: WorkflowFeatures) -> WorkflowScores:
        clarity, clarity_notes = self._clarity_score(features)
        efficiency, efficiency_notes = self._efficiency_score(features)
        validation, validation_notes = self._validation_score(features)

        # Compute confidence scores
        clarity_confidence = self._compute_confidence(
            score=clarity,
            features=features,
            metric_type="clarity"
        )
        efficiency_confidence = self._compute_confidence(
            score=efficiency,
            features=features,
            metric_type="efficiency"
        )
        validation_confidence = self._compute_confidence(
            score=validation,
            features=features,
            metric_type="validation"
        )

        overall = weighted_sum(
            values={
                "clarity": clarity,
                "efficiency": efficiency,
                "validation": validation,
            },
            weights={
                "clarity": self.settings.weight_clarity,
                "efficiency": self.settings.weight_efficiency,
                "validation": self.settings.weight_validation,
            },
        )

        if features.solution_found:
            overall = clamp(overall + 0.4, 0, 10)

        # Overall confidence is weighted average of component confidences
        overall_confidence_value = (
            clarity_confidence.value * self.settings.weight_clarity +
            efficiency_confidence.value * self.settings.weight_efficiency +
            validation_confidence.value * self.settings.weight_validation
        )
        
        overall_confidence = ConfidenceScore(
            value=round(overall_confidence_value, 2),
            reasoning=f"Based on {features.num_turns} interactions with {self._get_data_quality_label(features)} data quality",
            data_quality=self._get_data_quality_label(features)
        )

        notes = clarity_notes + efficiency_notes + validation_notes
        if features.solution_found:
            notes.append("Added solution completion bonus (+0.4).")
        else:
            notes.append("No completion bonus: solution not clearly resolved.")

        return WorkflowScores(
            clarity_score=round(clarity, 2),
            clarity_confidence=clarity_confidence,
            efficiency_score=round(efficiency, 2),
            efficiency_confidence=efficiency_confidence,
            validation_score=round(validation, 2),
            validation_confidence=validation_confidence,
            overall_score=round(overall, 2),
            overall_confidence=overall_confidence,
            scoring_notes=notes,
        )

    def _compute_confidence(self, score: float, features: WorkflowFeatures, metric_type: str) -> ConfidenceScore:
        """Compute confidence score based on data quality and signal strength."""
        confidence_factors = []
        
        # Factor 1: Data volume (more interactions = higher confidence)
        if features.num_turns >= 10:
            volume_confidence = 0.9
            confidence_factors.append("sufficient interaction volume")
        elif features.num_turns >= 5:
            volume_confidence = 0.7
            confidence_factors.append("moderate interaction volume")
        else:
            volume_confidence = 0.5
            confidence_factors.append("limited interaction volume")
        
        # Factor 2: Signal strength (clear patterns vs ambiguous)
        if metric_type == "clarity":
            if features.num_repeated_queries == 0 and features.num_clarifications == 0:
                signal_confidence = 0.9
                confidence_factors.append("clear communication patterns")
            elif features.num_repeated_queries <= 2:
                signal_confidence = 0.7
                confidence_factors.append("some ambiguity detected")
            else:
                signal_confidence = 0.5
                confidence_factors.append("significant ambiguity")
        
        elif metric_type == "efficiency":
            if features.debug_cycles <= 1 and features.num_repeated_queries <= 1:
                signal_confidence = 0.9
                confidence_factors.append("efficient workflow patterns")
            elif features.debug_cycles <= 3:
                signal_confidence = 0.7
                confidence_factors.append("moderate iteration")
            else:
                signal_confidence = 0.5
                confidence_factors.append("high iteration count")
        
        elif metric_type == "validation":
            if features.validation_mentions >= 2:
                signal_confidence = 0.9
                confidence_factors.append("strong validation signals")
            elif features.validation_mentions >= 1:
                signal_confidence = 0.7
                confidence_factors.append("some validation activity")
            else:
                signal_confidence = 0.5
                confidence_factors.append("limited validation signals")
        else:
            signal_confidence = 0.7
        
        # Factor 3: Completeness (solution found = more confident)
        completeness_confidence = 0.9 if features.solution_found else 0.6
        if features.solution_found:
            confidence_factors.append("clear resolution")
        else:
            confidence_factors.append("unclear resolution")
        
        # Combine factors (weighted average)
        final_confidence = (
            volume_confidence * 0.4 +
            signal_confidence * 0.4 +
            completeness_confidence * 0.2
        )
        
        # Determine data quality label
        data_quality = self._get_data_quality_label(features)
        
        reasoning = f"{metric_type.capitalize()} confidence based on: {', '.join(confidence_factors)}"
        
        return ConfidenceScore(
            value=round(final_confidence, 2),
            reasoning=reasoning,
            data_quality=data_quality
        )

    def _get_data_quality_label(self, features: WorkflowFeatures) -> str:
        """Determine overall data quality label."""
        if features.num_turns >= 10 and features.avg_prompt_length >= 15:
            return "high"
        elif features.num_turns >= 5 and features.avg_prompt_length >= 8:
            return "medium"
        else:
            return "low"

    def _clarity_score(self, features: WorkflowFeatures) -> tuple[float, list[str]]:
        notes: list[str] = []
        score = 7.0

        if 8 <= features.avg_prompt_length <= 45:
            score += 1.5
            notes.append("Prompt length is within clarity sweet spot (+1.5).")
        elif features.avg_prompt_length < 8:
            score -= 2.0
            notes.append("Prompts are very short and likely underspecified (-2.0).")
        else:
            score -= 1.0
            notes.append("Prompts are long and may include noise (-1.0).")

        repetition_penalty = min(features.num_repeated_queries * 0.8, 3.0)
        clarification_penalty = min(features.num_clarifications * 0.5, 2.0)
        score -= repetition_penalty + clarification_penalty
        notes.append(f"Repeated query penalty: -{repetition_penalty:.1f}.")
        notes.append(f"Clarification penalty: -{clarification_penalty:.1f}.")

        return clamp(score, 0, 10), notes

    def _efficiency_score(self, features: WorkflowFeatures) -> tuple[float, list[str]]:
        notes: list[str] = []
        score = 8.5

        turns_penalty = min(max(features.num_turns - 8, 0) * 0.22, 3.5)
        repetition_penalty = min(features.num_repeated_queries * 0.7, 2.5)
        debug_penalty = min(max(features.debug_cycles - 1, 0) * 0.6, 2.4)

        score -= turns_penalty + repetition_penalty + debug_penalty
        notes.append(f"Turn-count penalty: -{turns_penalty:.2f}.")
        notes.append(f"Repetition penalty: -{repetition_penalty:.2f}.")
        notes.append(f"Debug cycle penalty: -{debug_penalty:.2f}.")

        if features.solution_found:
            score += 0.8
            notes.append("Found resolution signal (+0.8).")

        return clamp(score, 0, 10), notes

    def _validation_score(self, features: WorkflowFeatures) -> tuple[float, list[str]]:
        notes: list[str] = []
        score = 2.0

        if features.validation_present:
            score += 4.5
            notes.append("Validation activity detected (+4.5).")
        else:
            notes.append("No explicit validation activity detected (+0.0).")

        mentions_bonus = min(features.validation_mentions * 0.35, 2.5)
        unresolved_penalty = min(features.unresolved_mentions * 0.4, 2.5)
        score += mentions_bonus
        score -= unresolved_penalty
        notes.append(f"Validation mention bonus: +{mentions_bonus:.2f}.")
        notes.append(f"Unresolved issue penalty: -{unresolved_penalty:.2f}.")

        return clamp(score, 0, 10), notes

