import json
import re
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any
from urllib.parse import quote
from uuid import uuid4

import requests
from langchain_core.output_parsers import PydanticOutputParser

from .models import ActionItem, MeetingSummary, TranscriptResult, TranscriptSegment
from .system_prompts import MEETING_SUMMARY_SYSTEM_PROMPT, build_meeting_summary_user_prompt


class ASRProvider(ABC):
    @abstractmethod
    def transcribe(self, audio_path: str) -> TranscriptResult:
        raise NotImplementedError


class LLMProvider(ABC):
    @abstractmethod
    def summarize(self, transcript: TranscriptResult, meeting_type: str | None = None) -> MeetingSummary:
        raise NotImplementedError


class RemoteASRProvider(ASRProvider):
    def __init__(self, url: str, api_key: str):
        self.url = url.strip()
        self.api_key = api_key.strip()

    def transcribe(self, audio_path: str) -> TranscriptResult:
        if not self.url:
            return TranscriptResult(
                raw_text='REMOTE_ASR_URL is not configured; returning placeholder transcript.',
                confidence=0.1,
                segments=[
                    TranscriptSegment(
                        speaker='Speaker A',
                        start_ms=0,
                        end_ms=10000,
                        text='REMOTE_ASR_URL is not configured; this is placeholder text.',
                    )
                ],
            )

        with open(audio_path, 'rb') as f:
            files = {'file': f}
            headers = {'Authorization': f'Bearer {self.api_key}'} if self.api_key else {}
            resp = requests.post(self.url, files=files, headers=headers, timeout=120)
        resp.raise_for_status()
        payload = resp.json()

        if 'segments' in payload and 'text' in payload:
            segments = [TranscriptSegment.model_validate(s) for s in payload['segments']]
            return TranscriptResult(
                language=payload.get('language', 'zh'),
                raw_text=payload.get('text', ''),
                confidence=float(payload.get('confidence', 0.0)),
                segments=segments,
            )

        text = payload.get('text') or json.dumps(payload, ensure_ascii=False)
        return TranscriptResult(
            raw_text=text,
            confidence=0.5,
            segments=[TranscriptSegment(speaker='Speaker A', start_ms=0, end_ms=30000, text=text)],
        )


class LocalWhisperASRProvider(ASRProvider):
    def transcribe(self, audio_path: str) -> TranscriptResult:
        # Placeholder local mode for Whisper/FunASR integration.
        message = f'Local ASR placeholder result for {audio_path}'
        return TranscriptResult(
            raw_text=message,
            confidence=0.3,
            segments=[
                TranscriptSegment(
                    speaker='Speaker A',
                    start_ms=0,
                    end_ms=15000,
                    text='This is local ASR placeholder output. Replace with Whisper/FunASR implementation.',
                )
            ],
        )


class VolcengineASRProvider(ASRProvider):
    def __init__(
        self,
        submit_url: str,
        query_url: str,
        app_key: str,
        access_key: str,
        resource_id: str,
        audio_url_template: str,
        uid: str,
        language: str,
        model_name: str,
        model_version: str,
        enable_itn: bool,
        enable_punc: bool,
        enable_ddc: bool,
        show_utterances: bool,
        enable_speaker_info: bool,
        poll_interval_seconds: float,
        timeout_seconds: int,
    ):
        self.submit_url = submit_url.strip()
        self.query_url = query_url.strip()
        self.app_key = app_key.strip()
        self.access_key = access_key.strip()
        self.resource_id = resource_id.strip()
        self.audio_url_template = audio_url_template.strip()
        self.uid = uid.strip() or 'meeting-notes-agent'
        self.language = language.strip()
        self.model_name = model_name.strip() or 'bigmodel'
        self.model_version = model_version.strip()
        self.enable_itn = enable_itn
        self.enable_punc = enable_punc
        self.enable_ddc = enable_ddc
        self.show_utterances = show_utterances
        self.enable_speaker_info = enable_speaker_info
        self.poll_interval_seconds = max(0.2, float(poll_interval_seconds))
        self.timeout_seconds = max(10, int(timeout_seconds))

    def transcribe(self, audio_path: str) -> TranscriptResult:
        if not self.submit_url or not self.query_url:
            raise ValueError('Volcengine ASR URL is not configured')
        if not self.app_key or not self.access_key:
            raise ValueError('Volcengine ASR app_key/access_key is not configured')

        request_id = str(uuid4())
        audio_url = self._build_audio_url(audio_path)

        headers = {
            'X-Api-App-Key': self.app_key,
            'X-Api-Access-Key': self.access_key,
            'X-Api-Resource-Id': self.resource_id or 'volc.bigasr.auc',
            'X-Api-Request-Id': request_id,
            'X-Api-Sequence': '-1',
            'Content-Type': 'application/json',
        }
        submit_payload = {
            'user': {'uid': self.uid},
            'audio': {'url': audio_url},
            'request': {
                'model_name': self.model_name,
                'enable_itn': self.enable_itn,
                'enable_punc': self.enable_punc,
                'enable_ddc': self.enable_ddc,
                'show_utterances': self.show_utterances,
                'enable_speaker_info': self.enable_speaker_info,
            },
        }
        if self.language:
            submit_payload['request']['language'] = self.language
        if self.model_version:
            submit_payload['request']['model_version'] = self.model_version

        submit_resp = requests.post(self.submit_url, headers=headers, json=submit_payload, timeout=60)
        submit_resp.raise_for_status()
        submit_status = int(submit_resp.headers.get('X-Api-Status-Code', '0') or 0)
        if submit_status != 20000000:
            raise RuntimeError(
                f'Volcengine submit failed: status={submit_status}, '
                f'message={submit_resp.headers.get("X-Api-Message", "")}, '
                f'body={submit_resp.text}'
            )

        try:
            submit_data = submit_resp.json()
        except ValueError:
            submit_data = {}

        task_id = self._extract_task_id(
            submit_data,
            submit_resp.headers,
            submit_resp.text,
            request_id,
        )
        if not task_id:
            raise RuntimeError(
                'Volcengine submit missing task id. '
                f'status={submit_status}, '
                f'message={submit_resp.headers.get("X-Api-Message", "")}, '
                f'headers_appid={submit_resp.headers.get("X-Api-Appid", "")}, '
                f'body={submit_resp.text}'
            )

        query_payload = {'id': task_id}
        for key in ('appid', 'token', 'cluster'):
            value = submit_data.get(key)
            if value is None and isinstance(submit_data.get('data'), dict):
                value = submit_data['data'].get(key)
            if value:
                query_payload[key] = value

        started = time.monotonic()
        while True:
            if time.monotonic() - started > self.timeout_seconds:
                raise TimeoutError(
                    f'Volcengine query timeout after {self.timeout_seconds}s, task id={task_id}'
                )

            query_resp = requests.post(self.query_url, headers=headers, json=query_payload, timeout=60)
            query_resp.raise_for_status()
            query_status = int(query_resp.headers.get('X-Api-Status-Code', '0') or 0)

            if query_status in (20000001, 20000002):
                time.sleep(self.poll_interval_seconds)
                continue
            if query_status != 20000000:
                raise RuntimeError(
                    f'Volcengine query failed: status={query_status}, '
                    f'message={query_resp.headers.get("X-Api-Message", "")}, '
                    f'body={query_resp.text}'
                )

            return self._to_transcript_result(query_resp.json())

    def _build_audio_url(self, audio_path: str) -> str:
        if audio_path.startswith('http://') or audio_path.startswith('https://'):
            return audio_path
        if not self.audio_url_template:
            raise ValueError(
                'volc_asr_audio_url_template is required for local audio path; '
                'example: https://example.com/audio/{filename}'
            )

        normalized_path = audio_path.replace('\\', '/')
        return self.audio_url_template.format(
            filename=quote(Path(audio_path).name),
            filepath=quote(normalized_path),
        )

    def _to_transcript_result(self, data: dict[str, Any]) -> TranscriptResult:
        result = data.get('result') or {}
        raw_text = str(result.get('text') or '').strip()
        utterances = result.get('utterances') or []

        segments: list[TranscriptSegment] = []
        for item in utterances:
            seg_text = str(item.get('text') or '').strip()
            if not seg_text:
                continue

            additions = item.get('additions') or {}
            speaker = (
                additions.get('speaker')
                or additions.get('speaker_id')
                or item.get('speaker')
                or 'default'
            )
            start_ms = int(item.get('start_time') or 0)
            end_ms = int(item.get('end_time') or start_ms)
            segments.append(
                TranscriptSegment(
                    speaker=str(speaker),
                    start_ms=start_ms,
                    end_ms=end_ms,
                    text=seg_text,
                )
            )

        if not segments and raw_text:
            segments.append(
                TranscriptSegment(speaker='default', start_ms=0, end_ms=30000, text=raw_text)
            )

        confidence = 0.0
        if isinstance(result.get('confidence'), (int, float)):
            confidence = float(result['confidence'])

        return TranscriptResult(
            language=self.language or 'zh',
            raw_text=raw_text or json.dumps(data, ensure_ascii=False),
            confidence=confidence,
            segments=segments,
        )

    def _extract_task_id(
        self,
        payload: dict[str, Any],
        headers: Any,
        body_text: str,
        request_id: str,
    ) -> str | None:
        if not isinstance(payload, dict):
            payload = {}

        candidates = [
            payload.get('id'),
            payload.get('task_id'),
            payload.get('taskId'),
        ]
        data = payload.get('data')
        if isinstance(data, dict):
            candidates.extend([data.get('id'), data.get('task_id'), data.get('taskId')])
            task = data.get('task')
            if isinstance(task, dict):
                candidates.extend([task.get('id'), task.get('task_id'), task.get('taskId')])

        # Some gateways return task id in response headers instead of JSON body.
        header_candidates = []
        if headers:
            for key in (
                'X-Api-Task-Id',
                'X-Task-Id',
                'Task-Id',
                'X-Api-Id',
                'X-Request-Id',
            ):
                value = headers.get(key)
                if value:
                    header_candidates.append(value)
        candidates.extend(header_candidates)

        # Fallback: extract id-like fields from raw response body.
        if body_text:
            for pattern in (
                r'"id"\s*:\s*"([^"]+)"',
                r'"task_id"\s*:\s*"([^"]+)"',
                r'"taskId"\s*:\s*"([^"]+)"',
            ):
                matched = re.search(pattern, body_text)
                if matched:
                    candidates.append(matched.group(1))

        for value in candidates:
            if value:
                return str(value)

        # Last fallback: some backends only echo request id and accept it in query.
        # Try request_id as task id to avoid immediate hard-fail on empty "{}" submit body.
        if request_id:
            return request_id
        return None


class RemoteLLMProvider(LLMProvider):
    def __init__(self, url: str, api_key: str, model: str, timeout_seconds: int = 300):
        self.url = url.strip()
        self.api_key = api_key.strip()
        self.model = model
        self.timeout_seconds = max(30, int(timeout_seconds))

    def summarize(self, transcript: TranscriptResult, meeting_type: str | None = None) -> MeetingSummary:
        if not self.url:
            return MeetingSummary(
                meeting_info={'title': None, 'date': None, 'attendees': [], 'host': None},
                executive_summary='REMOTE_LLM_URL is not configured; returning placeholder summary.',
                discussions=[],
                decisions=['Configure REMOTE_LLM_URL to generate real output'],
                action_items=[ActionItem(task='Configure REMOTE_LLM_URL', owner='Owner', deadline=None)],
                next_steps=['Set REMOTE_LLM_URL and retry summarize'],
                raw_output='REMOTE_LLM_URL is not configured; returning placeholder summary.',
            )

        parser = PydanticOutputParser(pydantic_object=MeetingSummary)
        prompt = _build_structured_summary_prompt(
            build_meeting_summary_user_prompt(transcript.raw_text, meeting_type),
            parser,
        )
        headers = (
            {'Authorization': f'Bearer {self.api_key}', 'Content-Type': 'application/json'}
            if self.api_key
            else {'Content-Type': 'application/json'}
        )
        payload: dict[str, Any] = {
            'model': self.model,
            'messages': [
                {'role': 'system', 'content': MEETING_SUMMARY_SYSTEM_PROMPT},
                {'role': 'user', 'content': prompt},
            ],
            'temperature': 0.2,
        }
        resp = requests.post(
            self.url,
            headers=headers,
            json=payload,
            timeout=self.timeout_seconds,
        )
        resp.raise_for_status()
        data = resp.json()
        content = data['choices'][0]['message']['content']
        return _parse_summary_with_langchain(content, parser)


class OllamaLLMProvider(LLMProvider):
    def __init__(self, ollama_url: str, model: str, timeout_seconds: int = 300):
        self.url = ollama_url.rstrip('/') + '/api/generate'
        self.model = model
        self.timeout_seconds = max(30, int(timeout_seconds))

    def summarize(self, transcript: TranscriptResult, meeting_type: str | None = None) -> MeetingSummary:
        parser = PydanticOutputParser(pydantic_object=MeetingSummary)
        prompt = _build_structured_summary_prompt(
            build_meeting_summary_user_prompt(transcript.raw_text, meeting_type),
            parser,
        )
        payload = {
            'model': self.model,
            'prompt': prompt,
            'format': 'json',
            'stream': False,
            'options': {'temperature': 0.2},
        }
        resp = requests.post(self.url, json=payload, timeout=self.timeout_seconds)
        resp.raise_for_status()
        data = resp.json()
        return _parse_summary_with_langchain(str(data.get('response', '{}')), parser)


def _build_structured_summary_prompt(
    base_prompt: str,
    parser: PydanticOutputParser,
) -> str:
    return (
        f'{base_prompt}\n\n'
        'Follow these structured-output constraints exactly:\n'
        f'{parser.get_format_instructions()}'
    )


def _parse_summary_with_langchain(
    content: str,
    parser: PydanticOutputParser,
) -> MeetingSummary:
    text = content.strip()
    if text.startswith('```'):
        text = re.sub(r'^```[a-zA-Z]*\n?', '', text)
        text = re.sub(r'\n?```$', '', text)
    try:
        parsed = parser.parse(text)
        if isinstance(parsed, MeetingSummary):
            parsed.raw_output = content
            return parsed
        result = MeetingSummary.model_validate(parsed)
        result.raw_output = content
        return result
    except Exception:
        return _parse_summary_json(content)

def _parse_summary_json(content: str) -> MeetingSummary:
    try:
        text = content.strip()
        if text.startswith('```'):
            text = re.sub(r'^```[a-zA-Z]*\n?', '', text)
            text = re.sub(r'\n?```$', '', text)
        if not text.startswith('{'):
            start = text.find('{')
            end = text.rfind('}')
            if start >= 0 and end > start:
                text = text[start : end + 1]

        obj = json.loads(text)
        if isinstance(obj, dict) and any(k in obj for k in ('abstract', 'topics', 'risks')):
            legacy_title = None
            legacy_topics = obj.get('topics') or []
            legacy_risks = obj.get('risks') or []
            if legacy_topics:
                legacy_title = str(legacy_topics[0])
            next_steps: list[str] = []
            if isinstance(legacy_risks, list):
                next_steps = [str(v) for v in legacy_risks if v]

            legacy_actions = []
            for item in obj.get('action_items') or []:
                if not isinstance(item, dict):
                    continue
                legacy_actions.append(
                    {
                        'task': item.get('task'),
                        'owner': item.get('owner'),
                        'deadline': item.get('due_date'),
                    }
                )
            normalized = {
                'meeting_info': {
                    'title': legacy_title,
                    'date': None,
                    'attendees': [],
                    'host': None,
                },
                'executive_summary': obj.get('abstract'),
                'discussions': [],
                'decisions': obj.get('decisions') or [],
                'action_items': legacy_actions,
                'next_steps': next_steps,
                'raw_output': content,
            }
            return MeetingSummary.model_validate(normalized)

        if isinstance(obj, dict) and 'raw_output' not in obj:
            obj['raw_output'] = content
        return MeetingSummary.model_validate(obj)
    except Exception:
        return MeetingSummary(
            meeting_info={'title': None, 'date': None, 'attendees': [], 'host': None},
            executive_summary=content[:400],
            discussions=[],
            decisions=[],
            action_items=[],
            next_steps=['Model did not return valid JSON'],
            raw_output=content,
        )
