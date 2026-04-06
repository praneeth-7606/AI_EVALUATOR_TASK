from app.models.transcript import Interaction, ParsedTranscript, TranscriptInput
from app.utils.text_utils import contains_any


class ParserService:
    _DEBUG_KEYWORDS = ("bug", "error", "traceback", "exception", "not working", "fix")
    _FEATURE_KEYWORDS = ("build", "create", "implement", "add", "feature", "endpoint")
    _REFACTOR_KEYWORDS = ("refactor", "cleanup", "optimize", "improve", "restructure")
    _LEARN_KEYWORDS = ("explain", "why", "how does", "teach", "understand")
    _TEST_KEYWORDS = ("test", "verify", "validate", "assert", "unit test")

    def parse_transcript(self, transcript: TranscriptInput) -> ParsedTranscript:
        interactions: list[Interaction] = []
        pending_user_query: str | None = None
        assistant_parts: list[str] = []
        step_index = 1

        for message in transcript.messages:
            if message.role == "user":
                if pending_user_query is not None:
                    interaction = self._build_interaction(step_index, pending_user_query, " ".join(assistant_parts))
                    interactions.append(interaction)
                    step_index += 1
                    assistant_parts = []
                pending_user_query = message.content
                continue

            if message.role == "assistant" and pending_user_query is not None:
                assistant_parts.append(message.content)

        if pending_user_query is not None:
            interactions.append(
                self._build_interaction(step_index, pending_user_query, " ".join(assistant_parts))
            )

        # Post-process to assign phases
        self._assign_phases(interactions)

        return ParsedTranscript(
            source=transcript.source,
            session_id=transcript.session_id,
            messages=transcript.messages,
            interactions=interactions,
        )

    def _build_interaction(self, step_index: int, user_query: str, assistant_response: str) -> Interaction:
        intent = self._classify_intent(user_query, assistant_response)
        return Interaction(
            step_index=step_index,
            user_query=user_query,
            assistant_response=assistant_response.strip(),
            intent=intent,
        )

    def _assign_phases(self, interactions: list[Interaction]) -> None:
        """Heuristic-based phase assignment: Planning -> Implementation -> Debugging."""
        if not interactions:
            return

        current_phase = "planning"
        has_met_impl = False

        for inter in interactions:
            text = f"{inter.user_query} {inter.assistant_response}".lower()
            
            # Debugging is a terminal/late phase usually
            if inter.intent == "debug" or contains_any(text, self._DEBUG_KEYWORDS):
                current_phase = "debugging"
                has_met_impl = True # Once debugging starts, we consider implementation 'touched'
            
            # If we see feature/build keywords and we were in planning, move to implementation
            elif current_phase == "planning" and (inter.intent == "feature_dev" or contains_any(text, self._FEATURE_KEYWORDS)):
                current_phase = "implementation"
                has_met_impl = True
            
            # Maintain implementation if we already started it and not debugging
            elif has_met_impl and current_phase != "debugging":
                current_phase = "implementation"
            
            inter.phase = current_phase

    def _classify_intent(self, user_query: str, assistant_response: str) -> str:
        text = f"{user_query} {assistant_response}".lower()
        if contains_any(text, self._DEBUG_KEYWORDS):
            return "debug"
        if contains_any(text, self._FEATURE_KEYWORDS):
            return "feature_dev"
        if contains_any(text, self._REFACTOR_KEYWORDS):
            return "refactor"
        if contains_any(text, self._TEST_KEYWORDS):
            return "validation"
        if contains_any(text, self._LEARN_KEYWORDS):
            return "learn"
        return "other"

