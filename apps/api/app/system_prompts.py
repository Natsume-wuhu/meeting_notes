"""Centralized prompt configuration with meeting-type templates."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[3]
PROMPT_PACKAGE_DIR = REPO_ROOT / 'packages' / 'prompt-templates'
MEETING_TYPE_CONFIG_PATH = PROMPT_PACKAGE_DIR / 'meeting-types.json'
TEMPLATE_DIR = PROMPT_PACKAGE_DIR / 'templates'


MEETING_SUMMARY_SYSTEM_PROMPT = """# Role
You are an enterprise meeting assistant.

# Goal
Read transcript text and generate a structured meeting summary.

# Constraints
1. Output only JSON object. Do not include markdown code fences or extra commentary.
2. Keep all keys exactly as required by the caller schema. Do not invent or rename keys.
3. Use null for unknown scalar values and [] for unknown list values.
4. Keep wording concise, specific, and traceable to the transcript.
"""


@dataclass(frozen=True)
class MeetingTypeTemplate:
    id: str
    label: str
    template: str


@dataclass(frozen=True)
class MeetingTypeRegistry:
    default_type: str
    items: dict[str, MeetingTypeTemplate]


def _default_registry() -> MeetingTypeRegistry:
    default_template = (
        'You are given a meeting transcript. Summarize it into structured notes.\n'
        'Meeting type: general.\n\n'
        'Transcript:\n'
        '{transcript}'
    )
    default_item = MeetingTypeTemplate(
        id='general',
        label='General Meeting',
        template=default_template,
    )
    return MeetingTypeRegistry(default_type='general', items={'general': default_item})


def _load_registry() -> MeetingTypeRegistry:
    if not MEETING_TYPE_CONFIG_PATH.exists():
        logger.warning('Meeting type config missing, fallback to general template: %s', MEETING_TYPE_CONFIG_PATH)
        return _default_registry()

    try:
        raw = json.loads(MEETING_TYPE_CONFIG_PATH.read_text(encoding='utf-8'))
        default_type = str(raw.get('default_type') or 'general')
        types = raw.get('types') or []
        items: dict[str, MeetingTypeTemplate] = {}

        for item in types:
            if not isinstance(item, dict):
                continue
            type_id = str(item.get('id') or '').strip()
            label = str(item.get('label') or type_id).strip()
            template_file = str(item.get('template_file') or '').strip()
            if not type_id or not template_file:
                continue

            template_path = TEMPLATE_DIR / template_file
            if not template_path.exists():
                logger.warning(
                    'Template file missing for meeting type %s, skip: %s',
                    type_id,
                    template_path,
                )
                continue
            template_text = template_path.read_text(encoding='utf-8').strip()
            if not template_text:
                logger.warning('Template file is empty for meeting type %s: %s', type_id, template_path)
                continue

            items[type_id] = MeetingTypeTemplate(
                id=type_id,
                label=label or type_id,
                template=template_text,
            )

        if not items:
            logger.warning('No valid meeting type templates loaded, fallback to default')
            return _default_registry()

        if default_type not in items:
            logger.warning('Default meeting type %s missing, fallback to first available', default_type)
            default_type = next(iter(items.keys()))

        return MeetingTypeRegistry(default_type=default_type, items=items)
    except Exception as err:
        logger.warning('Failed to load meeting type templates, fallback to default: %s', err)
        return _default_registry()


@lru_cache(maxsize=1)
def get_meeting_type_registry() -> MeetingTypeRegistry:
    return _load_registry()


def list_meeting_types() -> tuple[str, list[dict[str, str]]]:
    registry = get_meeting_type_registry()
    items = [{'id': item.id, 'label': item.label} for item in registry.items.values()]
    return registry.default_type, items


def resolve_meeting_type(meeting_type: str | None) -> MeetingTypeTemplate:
    registry = get_meeting_type_registry()
    normalized = (meeting_type or '').strip()
    if normalized in registry.items:
        return registry.items[normalized]
    return registry.items[registry.default_type]


def build_meeting_summary_user_prompt(transcript: str, meeting_type: str | None = None) -> str:
    meeting_template = resolve_meeting_type(meeting_type)
    return meeting_template.template.format(transcript=transcript)
