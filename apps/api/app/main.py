from __future__ import annotations

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .config import Settings, get_settings
from .jobs import JobManager, JobTask
from .models import (
    ASRConfigRequest,
    ASRConfigResponse,
    JobRecord,
    MeetingCreate,
    MeetingListResponse,
    MeetingRecord,
    MeetingTypeListResponse,
    MeetingTypeOption,
)
from .service import MeetingService
from .system_prompts import list_meeting_types

app = FastAPI(title='Meeting Notes API', version='0.1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

job_manager = JobManager()


def get_service(settings: Settings = Depends(get_settings)) -> MeetingService:
    return MeetingService(settings)


@app.get('/health')
def health():
    return {'status': 'ok'}


def _asr_engine_from_settings(settings: Settings) -> str:
    if settings.asr_provider == 'volcengine':
        return 'volcengine'
    return 'openai_compatible'


def _build_asr_config_response(settings: Settings) -> ASRConfigResponse:
    return ASRConfigResponse(
        asr_engine=_asr_engine_from_settings(settings),
        openai_asr_url=settings.remote_asr_url,
        openai_asr_api_key=settings.remote_asr_api_key,
        volc_submit_url=settings.volc_asr_submit_url,
        volc_query_url=settings.volc_asr_query_url,
        volc_app_key=settings.volc_asr_app_key,
        volc_access_key=settings.volc_asr_access_key,
        volc_resource_id=settings.volc_asr_resource_id,
        volc_audio_url_template=settings.volc_asr_audio_url_template,
    )


@app.get('/config/asr', response_model=ASRConfigResponse)
def get_asr_config(settings: Settings = Depends(get_settings)):
    return _build_asr_config_response(settings)


@app.put('/config/asr', response_model=ASRConfigResponse)
def update_asr_config(req: ASRConfigRequest, settings: Settings = Depends(get_settings)):
    if req.asr_engine == 'volcengine':
        settings.asr_provider = 'volcengine'
    else:
        settings.asr_provider = 'remote'

    if req.openai_asr_url is not None:
        settings.remote_asr_url = req.openai_asr_url
    if req.openai_asr_api_key is not None:
        settings.remote_asr_api_key = req.openai_asr_api_key
    if req.volc_submit_url is not None:
        settings.volc_asr_submit_url = req.volc_submit_url
    if req.volc_query_url is not None:
        settings.volc_asr_query_url = req.volc_query_url
    if req.volc_app_key is not None:
        settings.volc_asr_app_key = req.volc_app_key
    if req.volc_access_key is not None:
        settings.volc_asr_access_key = req.volc_access_key
    if req.volc_resource_id is not None:
        settings.volc_asr_resource_id = req.volc_resource_id
    if req.volc_audio_url_template is not None:
        settings.volc_asr_audio_url_template = req.volc_audio_url_template

    return _build_asr_config_response(settings)


@app.post('/meetings', response_model=MeetingRecord)
def create_meeting(req: MeetingCreate, svc: MeetingService = Depends(get_service)):
    return svc.create_meeting(req)


@app.get('/config/meeting-types', response_model=MeetingTypeListResponse)
def get_meeting_types():
    default_type, items = list_meeting_types()
    return MeetingTypeListResponse(
        default_type=default_type,
        items=[MeetingTypeOption(**item) for item in items],
    )


@app.get('/meetings', response_model=MeetingListResponse)
def list_meetings(svc: MeetingService = Depends(get_service)):
    return MeetingListResponse(items=svc.list_meetings())


@app.get('/meetings/{meeting_id}', response_model=MeetingRecord)
def get_meeting(meeting_id: str, svc: MeetingService = Depends(get_service)):
    rec = svc.get_meeting(meeting_id)
    if not rec:
        raise HTTPException(status_code=404, detail='meeting not found')
    return rec


@app.post('/meetings/{meeting_id}/audio')
async def upload_audio(meeting_id: str, file: UploadFile = File(...), svc: MeetingService = Depends(get_service)):
    rec = svc.get_meeting(meeting_id)
    if not rec:
        raise HTTPException(status_code=404, detail='meeting not found')
    content = await file.read()
    saved = svc.save_audio(meeting_id, file.filename, content, file.content_type)
    return {
        'audio_asset_id': f'{meeting_id}:source',
        'path': saved['path'],
        'public_url': saved['public_url'],
        'r2_error': saved['r2_error'],
    }


@app.post('/meetings/{meeting_id}/jobs/transcribe', response_model=JobRecord)
def create_transcribe_job(meeting_id: str, svc: MeetingService = Depends(get_service)):
    if not svc.get_meeting(meeting_id):
        raise HTTPException(status_code=404, detail='meeting not found')
    return job_manager.create_job(
        meeting_id, 'TRANSCRIBE_JOB', JobTask(fn=lambda meeting_id: {'ok': bool(svc.run_transcribe(meeting_id))}, kwargs={'meeting_id': meeting_id})
    )


@app.post('/meetings/{meeting_id}/jobs/summarize', response_model=JobRecord)
def create_summarize_job(meeting_id: str, svc: MeetingService = Depends(get_service)):
    if not svc.get_meeting(meeting_id):
        raise HTTPException(status_code=404, detail='meeting not found')
    return job_manager.create_job(
        meeting_id, 'SUMMARY_JOB', JobTask(fn=lambda meeting_id: {'ok': bool(svc.run_summarize(meeting_id))}, kwargs={'meeting_id': meeting_id})
    )


@app.post('/meetings/{meeting_id}/jobs/full-pipeline', response_model=JobRecord)
def create_pipeline_job(meeting_id: str, svc: MeetingService = Depends(get_service)):
    if not svc.get_meeting(meeting_id):
        raise HTTPException(status_code=404, detail='meeting not found')
    return job_manager.create_job(
        meeting_id, 'FULL_PIPELINE_JOB', JobTask(fn=svc.run_full_pipeline, kwargs={'meeting_id': meeting_id})
    )


@app.get('/jobs/{job_id}', response_model=JobRecord)
def get_job(job_id: str):
    rec = job_manager.get_job(job_id)
    if not rec:
        raise HTTPException(status_code=404, detail='job not found')
    return rec


@app.get('/meetings/{meeting_id}/transcript')
def get_transcript(meeting_id: str, svc: MeetingService = Depends(get_service)):
    return svc.get_transcript(meeting_id)


@app.get('/meetings/{meeting_id}/summary')
def get_summary(meeting_id: str, svc: MeetingService = Depends(get_service)):
    return svc.get_summary(meeting_id)
