# AGENTS

## Encoding Rules

- All source files that contain Chinese text must be saved as `UTF-8` without BOM.
- Do not use ANSI, GBK, UTF-16, or UTF-8 with BOM for any project source/config files.
- When creating or modifying i18n files (for example `messages.js`, `*.json`, `*.yaml`), keep Chinese content in UTF-8 without BOM.
- If a file has encoding issues (garbled Chinese), rewrite and re-save it as UTF-8 without BOM before committing.

## Environment Config Rules

- The only environment config file for this repository is `ops/env/.env`.
- Do not create or modify any other `.env` file under `apps/` or other directories.
- Any new configuration key introduced by code changes must be added to `ops/env/.env` in the same change.
