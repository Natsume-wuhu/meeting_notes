from datetime import datetime
from enum import Enum
from typing import Literal
from typing import Any

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = 'PENDING'
    RUNNING = 'RUNNING'
    SUCCEEDED = 'SUCCEEDED'
    FAILED = 'FAILED'
    RETRYING = 'RETRYING'


class TranscriptSegment(BaseModel):
    speaker: str
    start_ms: int
    end_ms: int
    text: str


class TranscriptResult(BaseModel):
    language: str = 'zh'
    raw_text: str
    confidence: float = 0.0
    segments: list[TranscriptSegment] = Field(default_factory=list)


class ActionItem(BaseModel):
    task: str
    owner: str
    deadline: str | None = None


class MeetingInfo(BaseModel):
    title: str | None = None
    date: str | None = None
    attendees: list[str] = Field(default_factory=list)
    host: str | None = None


class DiscussionPoint(BaseModel):
    speaker: str | None = None
    content: str | None = None


class DiscussionItem(BaseModel):
    topic: str | None = None
    context: str | None = None
    points: list[DiscussionPoint] = Field(default_factory=list)
    conclusion: str | None = None


class MeetingSummary(BaseModel):
    meeting_info: MeetingInfo = Field(default_factory=MeetingInfo)
    executive_summary: str | None = None
    discussions: list[DiscussionItem] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)
    action_items: list[ActionItem] = Field(default_factory=list)
    next_steps: list[str] = Field(default_factory=list)
    raw_output: str | None = None


class MeetingCreate(BaseModel):
    title: str
    meeting_type: str = 'general'
    scheduled_at: datetime | None = None
    participants: list[str] = Field(default_factory=list)


class MeetingRecord(BaseModel):
    meeting_id: str
    title: str
    meeting_type: str = 'general'
    scheduled_at: datetime | None = None
    participants: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    has_audio: bool = False
    audio_public_url: str | None = None
    latest_transcript_at: datetime | None = None
    latest_summary_at: datetime | None = None


class MeetingListResponse(BaseModel):
    items: list[MeetingRecord]


class MeetingTypeOption(BaseModel):
    id: str
    label: str


class MeetingTypeListResponse(BaseModel):
    default_type: str
    items: list[MeetingTypeOption]


class JobRecord(BaseModel):
    job_id: str
    meeting_id: str
    job_type: str
    status: JobStatus
    created_at: datetime
    updated_at: datetime
    error: str | None = None
    result: dict[str, Any] | None = None


AsrEngine = Literal['volcengine', 'openai_compatible']


class ASRConfigRequest(BaseModel):
    asr_engine: AsrEngine
    openai_asr_url: str | None = None
    openai_asr_api_key: str | None = None
    volc_submit_url: str | None = None
    volc_query_url: str | None = None
    volc_app_key: str | None = None
    volc_access_key: str | None = None
    volc_resource_id: str | None = None
    volc_audio_url_template: str | None = None


class ASRConfigResponse(BaseModel):
    asr_engine: AsrEngine
    openai_asr_url: str = ''
    openai_asr_api_key: str = ''
    volc_submit_url: str = ''
    volc_query_url: str = ''
    volc_app_key: str = ''
    volc_access_key: str = ''
    volc_resource_id: str = ''
    volc_audio_url_template: str = ''
