from app.models.evaluation import WorkflowFeatures
from app.models.transcript import ParsedTranscript
from app.utils.metrics import mean
from app.utils.text_utils import contains_any, normalize_text, similar_text


class FeatureEngine:
    _CLARIFICATION_KEYWORDS = (
        "clarify",
        "can you explain",
        "what do you mean",
        "not clear",
        "still confused",
        "can you break down",
    )
    _VALIDATION_KEYWORDS = (
        "test",
        "tests",
        "run",
        "verify",
        "validated",
        "assert",
        "check output",
        "unit test",
        "integration test",
    )
    _ERROR_KEYWORDS = ("error", "exception", "traceback", "failed", "failure", "not working", "bug")
    _RESOLUTION_KEYWORDS = ("fixed", "resolved", "works now", "passed", "success", "done")
    _UNRESOLVED_KEYWORDS = ("still failing", "still broken", "doesn't work", "not working", "stuck")

    def extract_features(self, parsed: ParsedTranscript) -> WorkflowFeatures:
        user_messages = [m.content for m in parsed.messages if m.role == "user"]
        all_text = " ".join(m.content for m in parsed.messages).lower()

        avg_prompt_length = mean([len(msg.split()) for msg in user_messages]) if user_messages else 0.0
        num_repeated_queries = self._count_repeated_queries(user_messages)
        num_clarifications = self._count_clarifications(user_messages)
        validation_mentions = self._count_keyword_mentions(all_text, self._VALIDATION_KEYWORDS)
        debug_cycles = self._count_debug_cycles(parsed)
        unresolved_mentions = self._count_keyword_mentions(all_text, self._UNRESOLVED_KEYWORDS)

        solution_found = self._detect_solution_found(parsed, unresolved_mentions)
        validation_present = validation_mentions > 0

        return WorkflowFeatures(
            num_turns=len(parsed.messages),
            avg_prompt_length=round(avg_prompt_length, 2),
            num_repeated_queries=num_repeated_queries,
            num_clarifications=num_clarifications,
            validation_present=validation_present,
            debug_cycles=debug_cycles,
            solution_found=solution_found,
            validation_mentions=validation_mentions,
            unresolved_mentions=unresolved_mentions,
        )

    def _count_repeated_queries(self, user_messages: list[str]) -> int:
        normalized = [normalize_text(m) for m in user_messages if m.strip()]
        repeated_count = 0
        for idx, query in enumerate(normalized):
            for previous_query in normalized[:idx]:
                if similar_text(query, previous_query, threshold=0.9):
                    repeated_count += 1
                    break
        return repeated_count

    def _count_clarifications(self, user_messages: list[str]) -> int:
        return sum(1 for msg in user_messages if contains_any(msg.lower(), self._CLARIFICATION_KEYWORDS))

    def _count_keyword_mentions(self, text: str, keywords: tuple[str, ...]) -> int:
        return sum(text.count(keyword) for keyword in keywords)

    def _count_debug_cycles(self, parsed: ParsedTranscript) -> int:
        cycles = 0
        in_debug_run = False

        for interaction in parsed.interactions:
            interaction_text = f"{interaction.user_query} {interaction.assistant_response}".lower()
            is_debug = interaction.intent == "debug" or contains_any(interaction_text, self._ERROR_KEYWORDS)
            if is_debug and not in_debug_run:
                cycles += 1
                in_debug_run = True
            elif not is_debug:
                in_debug_run = False

        return cycles

    def _detect_solution_found(self, parsed: ParsedTranscript, unresolved_mentions: int) -> bool:
        if not parsed.messages:
            return False

        final_text = " ".join(msg.content for msg in parsed.messages[-3:]).lower()
        has_resolution_signal = contains_any(final_text, self._RESOLUTION_KEYWORDS)
        has_recent_error_signal = contains_any(final_text, self._ERROR_KEYWORDS) and unresolved_mentions > 0

        if has_recent_error_signal and not has_resolution_signal:
            return False
        return has_resolution_signal or unresolved_mentions == 0

