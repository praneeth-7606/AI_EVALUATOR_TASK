import json
import logging
import httpx
import asyncio
from typing import Any

from app.config.settings import get_settings
from app.models.evaluation import InsightResult, WorkflowFeatures, WorkflowScores, ContextSummary
from app.models.transcript import ParsedTranscript

logger = logging.getLogger(__name__)


class InsightEngine:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.batch_size = 3000  # Characters per batch

    async def generate_insight(self, features: WorkflowFeatures, scores: WorkflowScores, parsed_transcript: ParsedTranscript) -> InsightResult:
        if not self.settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not set. The system is configured to STRICTLY use the LLM method. Please provide an API key in backend/.env")

        msg = f"Generating insights using GEMINI LLM (Model: {self.settings.gemini_model})."
        logger.info(msg)
        print(f"INFO:    {msg}")
        llm_result = await self._call_gemini(features, scores, parsed_transcript)
        
        if llm_result is None:
            raise ValueError("Gemini API call failed. The system is configured to STRICTLY use the LLM method, fallback is disabled.")
        
        return llm_result

    async def generate_context_summary(self, parsed_transcript: ParsedTranscript) -> ContextSummary:
        """Generate a high-level summary of what the user was trying to accomplish."""
        if not self.settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is not set.")

        print(f"INFO:    Generating context summary...")
        
        # Use batch processing for large transcripts
        transcript_text = self._prepare_transcript_text(parsed_transcript)
        
        if len(transcript_text) > 8000:
            # Use batch inference for large transcripts
            return await self._generate_summary_with_batches(parsed_transcript)
        else:
            # Direct call for smaller transcripts
            return await self._generate_summary_direct(transcript_text)

    async def _generate_summary_direct(self, transcript_text: str) -> ContextSummary:
        """Generate summary for smaller transcripts."""
        prompt = self._build_summary_prompt(transcript_text[:8000])
        
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.3,
                "responseMimeType": "application/json",
            },
        }

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                text = self._extract_text(data)
                parsed = json.loads(text)
                return ContextSummary.model_validate(parsed)
        except Exception as e:
            logger.error(f"Context summary generation failed: {e}")
            # Fallback summary
            return ContextSummary(
                user_goal="Workflow analysis and evaluation",
                main_topic="Engineering conversation",
                outcome="Session completed",
                key_activities=["User-assistant interaction", "Problem solving"]
            )

    async def _generate_summary_with_batches(self, parsed_transcript: ParsedTranscript) -> ContextSummary:
        """Use batch inference to process large transcripts in parallel."""
        print(f"INFO:    Using batch inference for large transcript...")
        
        # Split transcript into batches
        batches = self._create_batches(parsed_transcript)
        
        # Process batches in parallel
        batch_summaries = await asyncio.gather(
            *[self._process_batch(batch, idx) for idx, batch in enumerate(batches)],
            return_exceptions=True
        )
        
        # Filter out failed batches
        valid_summaries = [s for s in batch_summaries if isinstance(s, dict)]
        
        if not valid_summaries:
            raise ValueError("All batch processing failed")
        
        # Combine batch summaries into final summary
        return await self._combine_batch_summaries(valid_summaries)

    def _create_batches(self, parsed_transcript: ParsedTranscript) -> list[str]:
        """Split transcript into manageable batches."""
        full_text = self._prepare_transcript_text(parsed_transcript)
        batches = []
        
        for i in range(0, len(full_text), self.batch_size):
            batch = full_text[i:i + self.batch_size]
            batches.append(batch)
        
        print(f"INFO:    Created {len(batches)} batches for parallel processing")
        return batches

    async def _process_batch(self, batch_text: str, batch_idx: int) -> dict[str, Any]:
        """Process a single batch and extract key information."""
        prompt = (
            f"Analyze this conversation segment (Batch {batch_idx + 1}) and extract:\n"
            "1. Main topics discussed\n"
            "2. User's goals or questions\n"
            "3. Key activities or actions taken\n"
            "Return JSON with keys: topics (list), goals (list), activities (list)\n\n"
            f"Conversation:\n{batch_text}"
        )
        
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }

        try:
            async with httpx.AsyncClient(timeout=12) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                text = self._extract_text(data)
                return json.loads(text)
        except Exception as e:
            logger.error(f"Batch {batch_idx} processing failed: {e}")
            return {"topics": [], "goals": [], "activities": []}

    async def _combine_batch_summaries(self, batch_summaries: list[dict]) -> ContextSummary:
        """Combine multiple batch summaries into a coherent final summary."""
        # Aggregate all topics, goals, and activities
        all_topics = []
        all_goals = []
        all_activities = []
        
        for summary in batch_summaries:
            all_topics.extend(summary.get("topics", []))
            all_goals.extend(summary.get("goals", []))
            all_activities.extend(summary.get("activities", []))
        
        # Use LLM to synthesize final summary
        synthesis_prompt = (
            "Based on these extracted elements from a conversation, create a coherent summary.\n"
            f"Topics: {', '.join(all_topics[:10])}\n"
            f"Goals: {', '.join(all_goals[:10])}\n"
            f"Activities: {', '.join(all_activities[:10])}\n\n"
            "Return JSON with keys:\n"
            "- user_goal: Single sentence describing what user wanted to achieve\n"
            "- main_topic: Primary subject matter (2-4 words)\n"
            "- outcome: What was accomplished or the final state\n"
            "- key_activities: List of 3-5 main activities performed"
        )
        
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": synthesis_prompt}]}],
            "generationConfig": {
                "temperature": 0.3,
                "responseMimeType": "application/json",
            },
        }

        try:
            async with httpx.AsyncClient(timeout=12) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                text = self._extract_text(data)
                parsed = json.loads(text)
                return ContextSummary.model_validate(parsed)
        except Exception as e:
            logger.error(f"Summary synthesis failed: {e}")
            # Create summary from aggregated data
            return ContextSummary(
                user_goal=all_goals[0] if all_goals else "Complete workflow task",
                main_topic=all_topics[0] if all_topics else "Technical discussion",
                outcome="Session completed with multiple interactions",
                key_activities=all_activities[:5] if all_activities else ["Problem solving", "Code discussion"]
            )

    def _prepare_transcript_text(self, parsed_transcript: ParsedTranscript) -> str:
        """Prepare transcript text for processing."""
        return "\n".join(
            f"USER: {msg.user_query}\nASSISTANT: {msg.assistant_response}"
            for msg in parsed_transcript.interactions
        )

    def _build_summary_prompt(self, transcript_text: str) -> str:
        """Build prompt for context summary generation."""
        return (
            "Analyze this conversation and provide a high-level summary.\n"
            "Return JSON with keys:\n"
            "- user_goal: What the user was trying to accomplish (one sentence)\n"
            "- main_topic: The primary subject matter (2-4 words)\n"
            "- outcome: What was achieved or the final state\n"
            "- key_activities: List of 3-5 main activities or steps taken\n\n"
            f"Conversation:\n{transcript_text}"
        )

    async def _call_gemini(
        self, features: WorkflowFeatures, scores: WorkflowScores, parsed_transcript: ParsedTranscript
    ) -> InsightResult | None:
        prompt = self._build_prompt(features, scores, parsed_transcript)
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.settings.gemini_model}:generateContent?key={self.settings.gemini_api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0,
                "responseMimeType": "application/json",
            },
        }

        try:
            async with httpx.AsyncClient(timeout=12) as client:
                response = await client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                text = self._extract_text(data)
                parsed = json.loads(text)
                return InsightResult.model_validate(parsed)
        except Exception as e:
            logger.error(f"Gemini API call failed: {e}")
            print(f"ERROR: Gemini API call failed: {e}")
            import traceback
            traceback.print_exc()
            return None

    @staticmethod
    def _extract_text(payload: dict) -> str:
        candidates = payload.get("candidates", [])
        if not candidates:
            raise ValueError("No candidates returned from Gemini.")
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise ValueError("No text parts returned from Gemini.")
        return parts[0].get("text", "")

    def _build_prompt(self, features: WorkflowFeatures, scores: WorkflowScores, parsed_transcript: ParsedTranscript) -> str:
        transcript_text = "\n".join(
            f"USER: {msg.user_query}\nASSISTANT: {msg.assistant_response}"
            for msg in parsed_transcript.interactions
        )
        
        return (
            "You are evaluating engineering workflow quality from deterministic metrics and reading the actual transcript.\n"
            "Return ONLY JSON with keys: strengths, weaknesses, improvements.\n"
            "Each key must have 2-4 short bullet-like strings.\n"
            f"Features: {features.model_dump_json()}\n"
            f"Scores: {scores.model_dump_json()}\n"
            f"Transcript Context (first 15000 chars):\n{transcript_text[:15000]}\n"
            "Keep statements concrete and evidence-based."
        )

    def _fallback_insight(self, features: WorkflowFeatures, scores: WorkflowScores) -> InsightResult:
        strengths: list[str] = []
        weaknesses: list[str] = []
        improvements: list[str] = []

        if scores.clarity_score >= 7:
            strengths.append("Prompts are generally clear and actionable.")
        else:
            weaknesses.append("Prompt clarity is inconsistent and causes rework.")
            improvements.append("Start each prompt with goal, constraints, and expected output format.")

        if scores.efficiency_score >= 7:
            strengths.append("Iteration flow is reasonably efficient with low overhead.")
        else:
            weaknesses.append("Too many turns/repeats reduced iteration efficiency.")
            improvements.append("Use tighter debugging loops with explicit hypotheses and checks.")

        if scores.validation_score >= 7:
            strengths.append("Validation behavior is strong and visible in the transcript.")
        else:
            weaknesses.append("Validation signals are weak or missing.")
            improvements.append("Add explicit test/verify steps before closing each task.")

        if features.solution_found:
            strengths.append("Session shows a likely completion signal.")
        else:
            weaknesses.append("Transcript does not clearly indicate a successful resolution.")
            improvements.append("End sessions with a final verification summary and status.")

        return InsightResult(
            strengths=strengths[:4] or ["Workflow has stable baseline behavior."],
            weaknesses=weaknesses[:4] or ["No major weaknesses detected from current heuristics."],
            improvements=improvements[:4] or ["Keep current process and add periodic retrospective checks."],
        )

