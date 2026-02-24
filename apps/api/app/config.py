from functools import lru_cache
from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = (Path(__file__).resolve().parents[3] / 'ops' / 'env' / '.env').as_posix()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'meeting-notes-api'
    data_dir: str = '../../data'
    r2_enabled: bool = False
    r2_account_id: str = ''
    r2_bucket: str = ''
    r2_access_key_id: str = ''
    r2_secret_access_key: str = ''
    # Set to your R2 public development URL base, e.g. https://pub-xxxx.r2.dev
    r2_public_base_url: str = ''
    r2_key_prefix: str = 'meeting-audio'
    r2_region: str = 'auto'
    r2_upload_required: bool = False

    asr_provider: str = Field(default='remote')  # remote|whisper|funasr|volcengine
    llm_provider: str = Field(default='remote')  # remote|ollama

    remote_asr_url: str = ''
    remote_asr_api_key: str = ''
    volc_asr_submit_url: str = 'https://openspeech.bytedance.com/api/v3/auc/bigmodel/submit'
    volc_asr_query_url: str = 'https://openspeech.bytedance.com/api/v3/auc/bigmodel/query'
    volc_asr_app_key: str = ''
    volc_asr_access_key: str = ''
    volc_asr_resource_id: str = 'volc.bigasr.auc'
    volc_asr_audio_url_template: str = ''
    volc_asr_uid: str = 'meeting-notes-agent'
    volc_asr_language: str = ''
    volc_asr_model_name: str = 'bigmodel'
    volc_asr_model_version: str = ''
    volc_asr_enable_itn: bool = True
    volc_asr_enable_punc: bool = True
    volc_asr_enable_ddc: bool = False
    volc_asr_show_utterances: bool = True
    volc_asr_enable_speaker_info: bool = False
    volc_asr_poll_interval_seconds: float = 2.0
    volc_asr_timeout_seconds: int = 300
    remote_llm_url: str = ''
    remote_llm_api_key: str = ''
    remote_llm_model: str = 'gpt-4o-mini'
    llm_timeout_seconds: int = 300

    ollama_url: str = 'http://localhost:11434'
    ollama_model: str = 'qwen2.5:7b'


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
