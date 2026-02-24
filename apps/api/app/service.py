from __future__ import annotations

import json
from datetime import datetime, timezone
import logging
from uuid import uuid4

from .config import Settings
from .models import MeetingCreate, MeetingRecord, MeetingSummary, TranscriptResult
from .providers import (
    ASRProvider,
    LLMProvider,
    LocalWhisperASRProvider,
    OllamaLLMProvider,
    RemoteASRProvider,
    RemoteLLMProvider,
    VolcengineASRProvider,
)
from .r2_storage import R2AudioStorage
from .storage import FileStore
from .system_prompts import resolve_meeting_type
from .workflow import build_pipeline

logger = logging.getLogger(__name__)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MeetingService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.store = FileStore(settings.data_dir)
        self.r2 = R2AudioStorage(settings)
        self.asr = self._build_asr(settings)
        self.llm = self._build_llm(settings)
        self.pipeline = build_pipeline(self.run_transcribe, self.run_summarize)

    def _build_asr(self, settings: Settings) -> ASRProvider:
        if settings.asr_provider in {'whisper', 'funasr'}:
            return LocalWhisperASRProvider()
        if settings.asr_provider == 'volcengine':
            return VolcengineASRProvider(
                submit_url=settings.volc_asr_submit_url,
                query_url=settings.volc_asr_query_url,
                app_key=settings.volc_asr_app_key,
                access_key=settings.volc_asr_access_key,
                resource_id=settings.volc_asr_resource_id,
                audio_url_template=settings.volc_asr_audio_url_template,
                uid=settings.volc_asr_uid,
                language=settings.volc_asr_language,
                model_name=settings.volc_asr_model_name,
                model_version=settings.volc_asr_model_version,
                enable_itn=settings.volc_asr_enable_itn,
                enable_punc=settings.volc_asr_enable_punc,
                enable_ddc=settings.volc_asr_enable_ddc,
                show_utterances=settings.volc_asr_show_utterances,
                enable_speaker_info=settings.volc_asr_enable_speaker_info,
                poll_interval_seconds=settings.volc_asr_poll_interval_seconds,
                timeout_seconds=settings.volc_asr_timeout_seconds,
            )
        return RemoteASRProvider(settings.remote_asr_url, settings.remote_asr_api_key)

    def _build_llm(self, settings: Settings) -> LLMProvider:
        if settings.llm_provider == 'ollama':
            return OllamaLLMProvider(
                settings.ollama_url,
                settings.ollama_model,
                settings.llm_timeout_seconds,
            )
        return RemoteLLMProvider(
            settings.remote_llm_url,
            settings.remote_llm_api_key,
            settings.remote_llm_model,
            settings.llm_timeout_seconds,
        )

    def create_meeting(self, req: MeetingCreate) -> MeetingRecord:
        now = utcnow()
        meeting_type = resolve_meeting_type(req.meeting_type).id
        rec = MeetingRecord(
            meeting_id=uuid4().hex,
            title=req.title,
            meeting_type=meeting_type,
            scheduled_at=req.scheduled_at,
            participants=req.participants,
            created_at=now,
            updated_at=now,
        )
        self.store.create_meeting(rec)
        return rec

    def list_meetings(self) -> list[MeetingRecord]:
        return self.store.list_meetings()

    def get_meeting(self, meeting_id: str) -> MeetingRecord | None:
        return self.store.get_meeting(meeting_id)

    def save_audio(self, meeting_id: str, filename: str, content: bytes, content_type: str | None = None) -> dict[str, str | None]:
        path = self.store.save_audio(meeting_id, filename, content)
        public_url: str | None = None
        r2_error: str | None = None
        if self.r2.enabled:
            try:
                public_url = self.r2.upload_audio(meeting_id, filename, content, content_type)
            except Exception as err:
                r2_error = str(err)
                if self.settings.r2_upload_required:
                    raise
                logger.warning('R2 upload failed, fallback to local audio: %s', r2_error)

        rec = self.store.get_meeting(meeting_id)
        if rec:
            rec.has_audio = True
            rec.audio_public_url = public_url
            rec.updated_at = utcnow()
            self.store.update_meeting(rec)
        return {'path': path, 'public_url': public_url, 'r2_error': r2_error}

    def run_transcribe(self, meeting_id: str) -> TranscriptResult:
        audio = self.store.get_audio_path(meeting_id)
        if not audio:
            raise ValueError('audio file not found')
        rec = self.store.get_meeting(meeting_id)
        audio_input = str(audio)
        if self.settings.asr_provider == 'volcengine' and rec and rec.audio_public_url:
            audio_input = rec.audio_public_url

        tr = self.asr.transcribe(audio_input)
        self.store.save_transcript(meeting_id, tr)
        if self.r2.enabled:
            try:
                payload = json.dumps(
                    tr.model_dump(mode='json'),
                    ensure_ascii=False,
                    indent=2,
                ).encode('utf-8')
                self.r2.upload_transcript(meeting_id, payload)
            except Exception as err:
                logger.warning('R2 transcript upload failed: %s', err)

        if rec:
            rec.latest_transcript_at = utcnow()
            rec.updated_at = utcnow()
            self.store.update_meeting(rec)
        return tr

    def run_summarize(self, meeting_id: str, transcript: TranscriptResult | None = None) -> MeetingSummary:
        tr = transcript or self.store.load_transcript(meeting_id)
        if not tr:
            raise ValueError('transcript not found')
        rec = self.store.get_meeting(meeting_id)
        summary = self.llm.summarize(tr, meeting_type=rec.meeting_type if rec else 'general')
        self.store.save_summary(meeting_id, summary)

        if rec:
            rec.latest_summary_at = utcnow()
            rec.updated_at = utcnow()
            self.store.update_meeting(rec)
        return summary

    def run_full_pipeline(self, meeting_id: str) -> dict:
        output = self.pipeline.invoke({'meeting_id': meeting_id})
        return {
            'meeting_id': meeting_id,
            'transcript_chars': len(output['transcript'].raw_text),
            'summary_topics': len(output['summary'].topics),
        }

    def get_transcript(self, meeting_id: str) -> TranscriptResult | None:
        local = self.store.load_transcript(meeting_id)
        if local:
            return local
        if not self.r2.enabled:
            return None
        try:
            raw = self.r2.download_transcript(meeting_id)
            if not raw:
                return None
            payload = json.loads(raw.decode('utf-8'))
            transcript = TranscriptResult.model_validate(payload)
            self.store.save_transcript(meeting_id, transcript)
            return transcript
        except Exception as err:
            logger.warning('R2 transcript fallback load failed: %s', err)
            return None

    def get_summary(self, meeting_id: str) -> MeetingSummary | None:
        return self.store.load_summary(meeting_id)
