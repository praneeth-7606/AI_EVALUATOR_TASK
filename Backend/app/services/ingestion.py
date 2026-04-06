import json
import re
from typing import Any

from fastapi import UploadFile
import httpx

from app.models.transcript import TranscriptInput
from app.config.settings import get_settings


class IngestionService:
    async def ingest_json_upload(self, upload_file: UploadFile) -> TranscriptInput:
        raw_bytes = await upload_file.read()
        if not raw_bytes:
            raise ValueError("Uploaded file is empty.")

        text = raw_bytes.decode("utf-8", errors="replace")

        # ── Step 1: Strip control characters that break JSON parsers ──
        # Replace literal \r\n, \r, \t inside strings with escaped versions
        text = self._sanitize_control_chars(text)

        # ── Step 2: Try standard JSON parse ──
        payload = self._try_parse(text)

        # ── Step 3: Try concatenated / JSONL parse ──
        if payload is None:
            payload = self._try_concat_parse(text)

        # ── Step 4: Try LLM-based rescue ──
        if payload is None:
            payload = await self._clean_json_with_llm(text)

        if payload is None:
            preview = text[:120]
            raise ValueError(f"Could not parse the uploaded file. Preview: {preview}")

        normalized_payload = self._normalize_payload(payload, upload_file.filename)
        return TranscriptInput.model_validate(normalized_payload)

    @staticmethod
    def _sanitize_control_chars(text: str) -> str:
        """Remove or escape control characters that break JSON parsing."""
        # Replace literal carriage returns and tabs inside strings
        # This regex-free approach is safest: just strip ALL control chars except \n
        cleaned = []
        for ch in text:
            if ch == '\n' or ch >= ' ' or ch == '\t':
                cleaned.append(ch)
            # skip \r and other control chars
        text = ''.join(cleaned)

        # Now fix unescaped newlines inside JSON string values
        # Strategy: replace real newlines with \\n only when inside quotes
        result = []
        in_string = False
        escape_next = False
        for ch in text:
            if escape_next:
                result.append(ch)
                escape_next = False
                continue
            if ch == '\\' and in_string:
                result.append(ch)
                escape_next = True
                continue
            if ch == '"':
                in_string = not in_string
                result.append(ch)
                continue
            if ch == '\n' and in_string:
                result.append('\\n')
                continue
            result.append(ch)
        return ''.join(result)

    @staticmethod
    def _try_parse(text: str) -> Any:
        """Standard JSON parse."""
        try:
            return json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return None

    @staticmethod
    def _try_concat_parse(text: str) -> list | None:
        """Parse concatenated JSON objects or JSONL."""
        try:
            payload = []
            decoder = json.JSONDecoder()
            pos = 0
            text_stripped = text.strip()
            while pos < len(text_stripped):
                obj, end = decoder.raw_decode(text_stripped, pos)
                payload.append(obj)
                pos = end
                while pos < len(text_stripped) and text_stripped[pos] in ' \t\n\r,':
                    pos += 1
            return payload if payload else None
        except (json.JSONDecodeError, ValueError):
            return None

    def _normalize_payload(self, payload: Any, filename: str | None) -> dict[str, Any]:
        if isinstance(payload, list):
            # Check if this is the OpenAI export format (mapping inside)
            if payload and isinstance(payload[0], dict) and "mapping" in payload[0]:
                return self._parse_openai_format(payload[0], filename)

            return {
                "source": "unknown",
                "session_id": self._session_id_from_filename(filename),
                "messages": payload,
            }

        if isinstance(payload, dict) and isinstance(payload.get("messages"), list):
            payload.setdefault("source", "unknown")
            payload.setdefault("session_id", self._session_id_from_filename(filename))
            return payload

        # Direct ChatGPT/OpenAI mapping check for a single conversation
        if isinstance(payload, dict) and "mapping" in payload:
            return self._parse_openai_format(payload, filename)

        raise ValueError("Transcript JSON must be a list of messages or a supported OpenAI/ChatGPT export.")

    def _parse_openai_format(self, conversation: dict[str, Any], filename: str | None) -> dict[str, Any]:
        """Parses the nested 'mapping' structure from OpenAI exports."""
        messages = []
        mapping = conversation.get("mapping", {})

        for node_id in mapping:
            node = mapping[node_id]
            msg = node.get("message")
            if not msg:
                continue

            role = msg.get("author", {}).get("role")
            content_obj = msg.get("content", {})
            parts = content_obj.get("parts", [])

            if role in ("user", "assistant") and parts:
                full_content = " ".join(p for p in parts if isinstance(p, str)).strip()
                if full_content:
                    messages.append({
                        "role": role,
                        "content": full_content
                    })

        return {
            "source": "openai_export",
            "session_id": conversation.get("id") or self._session_id_from_filename(filename),
            "messages": messages
        }

    @staticmethod
    def _session_id_from_filename(filename: str | None) -> str:
        if not filename:
            return "session"
        stem = filename.rsplit(".", maxsplit=1)[0].strip()
        return stem or "session"

    async def _clean_json_with_llm(self, text: str) -> list[dict] | None:
        """Uses Gemini to clean up arbitrary text into a JSON array of role/content messages."""
        settings = get_settings()
        if not settings.gemini_api_key:
            print("WARNING: No GEMINI_API_KEY found, skipping LLM JSON cleaning.")
            return None

        prompt = (
            "You are a strict data cleaner. Extract the chat history from the following messy text or broken JSON. "
            "Output strictly a JSON array of objects, where each object has 'role' (either 'user' or 'assistant') "
            "and 'content' (the message string). Do not include markdown formatting or backticks around the JSON.\n\n"
            f"Input text:\n{text[:10000]}"
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return None
                parts = candidates[0].get("content", {}).get("parts", [])
                if not parts:
                    return None
                llm_text = parts[0].get("text", "")
                return json.loads(llm_text)
        except Exception as e:
            print(f"WARNING: LLM JSON cleaning failed: {e}")
            return None
