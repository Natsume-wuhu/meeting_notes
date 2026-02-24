import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import MeetingRecord, MeetingSummary, TranscriptResult


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FileStore:
    def __init__(self, data_dir: str):
        base = Path(__file__).resolve().parent
        self.data_dir = (base / data_dir).resolve()
        self.meetings_dir = self.data_dir / 'meetings'
        self.index_dir = self.data_dir / 'index'
        self.index_path = self.index_dir / 'meetings.json'
        self.meetings_dir.mkdir(parents=True, exist_ok=True)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_path.exists():
            self._save_index({})

    def _load_index(self) -> dict[str, Any]:
        return json.loads(self.index_path.read_text(encoding='utf-8'))

    def _save_index(self, payload: dict[str, Any]) -> None:
        self.index_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8'
        )

    def create_meeting(self, record: MeetingRecord) -> None:
        idx = self._load_index()
        idx[record.meeting_id] = record.model_dump(mode='json')
        self._save_index(idx)

        root = self.meetings_dir / record.meeting_id
        for part in ['audio', 'transcript', 'summary', 'artifacts']:
            (root / part).mkdir(parents=True, exist_ok=True)

    def update_meeting(self, record: MeetingRecord) -> None:
        idx = self._load_index()
        idx[record.meeting_id] = record.model_dump(mode='json')
        self._save_index(idx)

    def list_meetings(self) -> list[MeetingRecord]:
        idx = self._load_index()
        records = [MeetingRecord.model_validate(v) for v in idx.values()]
        return sorted(records, key=lambda r: r.created_at, reverse=True)

    def get_meeting(self, meeting_id: str) -> MeetingRecord | None:
        idx = self._load_index()
        raw = idx.get(meeting_id)
        if not raw:
            return None
        return MeetingRecord.model_validate(raw)

    def save_audio(self, meeting_id: str, filename: str, content: bytes) -> str:
        suffix = Path(filename).suffix or '.wav'
        path = self.meetings_dir / meeting_id / 'audio' / f'source{suffix}'
        path.write_bytes(content)
        return str(path)

    def get_audio_path(self, meeting_id: str) -> Path | None:
        audio_dir = self.meetings_dir / meeting_id / 'audio'
        for p in audio_dir.glob('source.*'):
            return p
        return None

    def save_transcript(self, meeting_id: str, transcript: TranscriptResult) -> str:
        path = self.meetings_dir / meeting_id / 'transcript' / 'transcript.v1.json'
        path.write_text(
            json.dumps(transcript.model_dump(mode='json'), ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        return str(path)

    def load_transcript(self, meeting_id: str) -> TranscriptResult | None:
        path = self.meetings_dir / meeting_id / 'transcript' / 'transcript.v1.json'
        if not path.exists():
            return None
        return TranscriptResult.model_validate(json.loads(path.read_text(encoding='utf-8')))

    def save_summary(self, meeting_id: str, summary: MeetingSummary) -> str:
        path = self.meetings_dir / meeting_id / 'summary' / 'summary.standard.v1.json'
        path.write_text(
            json.dumps(summary.model_dump(mode='json'), ensure_ascii=False, indent=2),
            encoding='utf-8',
        )
        return str(path)

    def load_summary(self, meeting_id: str) -> MeetingSummary | None:
        path = self.meetings_dir / meeting_id / 'summary' / 'summary.standard.v1.json'
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding='utf-8'))
        try:
            return MeetingSummary.model_validate(payload)
        except Exception:
            if not isinstance(payload, dict):
                return None
            legacy_topics = payload.get('topics') or []
            legacy_risks = payload.get('risks') or []
            actions = []
            for item in payload.get('action_items') or []:
                if not isinstance(item, dict):
                    continue
                actions.append(
                    {
                        'task': item.get('task'),
                        'owner': item.get('owner'),
                        'deadline': item.get('due_date'),
                    }
                )
            normalized = {
                'meeting_info': {
                    'title': str(legacy_topics[0]) if legacy_topics else None,
                    'date': None,
                    'attendees': [],
                    'host': None,
                },
                'executive_summary': payload.get('abstract'),
                'discussions': [],
                'decisions': payload.get('decisions') or [],
                'action_items': actions,
                'next_steps': [str(v) for v in legacy_risks if v] if isinstance(legacy_risks, list) else [],
            }
            return MeetingSummary.model_validate(normalized)
