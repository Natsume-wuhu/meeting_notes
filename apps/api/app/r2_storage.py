from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from .config import Settings


class R2AudioStorage:
    def __init__(self, settings: Settings):
        self.enabled = bool(settings.r2_enabled)
        self.bucket = settings.r2_bucket.strip()
        self.account_id = settings.r2_account_id.strip()
        self.public_base_url = settings.r2_public_base_url.strip().rstrip('/')
        self.key_prefix = settings.r2_key_prefix.strip().strip('/')

        self._client = None
        if self.enabled:
            self._validate_settings(settings)
            # Lazy import to avoid requiring boto3 when R2 is disabled.
            from botocore.client import Config as BotoConfig
            import boto3

            endpoint = f'https://{self.account_id}.r2.cloudflarestorage.com'
            self._client = boto3.client(
                's3',
                endpoint_url=endpoint,
                aws_access_key_id=settings.r2_access_key_id.strip(),
                aws_secret_access_key=settings.r2_secret_access_key.strip(),
                region_name=settings.r2_region.strip() or 'auto',
                config=BotoConfig(signature_version='s3v4'),
            )

    def _validate_settings(self, settings: Settings) -> None:
        required = {
            'r2_account_id': settings.r2_account_id,
            'r2_bucket': settings.r2_bucket,
            'r2_access_key_id': settings.r2_access_key_id,
            'r2_secret_access_key': settings.r2_secret_access_key,
            'r2_public_base_url': settings.r2_public_base_url,
        }
        missing = [k for k, v in required.items() if not str(v or '').strip()]
        if missing:
            raise ValueError(f'R2 is enabled but missing settings: {", ".join(missing)}')

    def upload_audio(self, meeting_id: str, filename: str, content: bytes, content_type: str | None) -> str:
        if not self.enabled or self._client is None:
            raise RuntimeError('R2 upload called while R2 is disabled')

        suffix = Path(filename).suffix or '.wav'
        key = self._build_key(meeting_id, f'source{suffix}')

        self._client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType=(content_type or 'application/octet-stream'),
        )
        return self.build_public_url(key)

    def upload_transcript(self, meeting_id: str, content: bytes) -> str:
        if not self.enabled or self._client is None:
            raise RuntimeError('R2 upload called while R2 is disabled')
        key = self._build_key(meeting_id, 'transcript.v1.json')
        self._client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=content,
            ContentType='application/json; charset=utf-8',
        )
        return self.build_public_url(key)

    def download_transcript(self, meeting_id: str) -> bytes | None:
        if not self.enabled or self._client is None:
            return None
        key = self._build_key(meeting_id, 'transcript.v1.json')
        try:
            resp = self._client.get_object(Bucket=self.bucket, Key=key)
        except Exception:
            return None
        body = resp.get('Body')
        if body is None:
            return None
        return body.read()

    def build_public_url(self, key: str) -> str:
        encoded_key = quote(key, safe='/')
        return f'{self.public_base_url}/{encoded_key}'

    def _build_key(self, meeting_id: str, filename: str) -> str:
        key_parts = [p for p in [self.key_prefix, meeting_id, filename] if p]
        return '/'.join(key_parts)
