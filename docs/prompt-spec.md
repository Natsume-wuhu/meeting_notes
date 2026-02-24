# Prompt Spec

- Meeting type mapping config: `packages/prompt-templates/meeting-types.json`
- Template files directory: `packages/prompt-templates/templates/`
- Structured output is validated by backend `MeetingSummary` schema and parser constraints.

## Built-in Meeting Types

- `general`
- `project_sync`
- `retrospective`
- `interview`

## Add New Meeting Type

1. Add a template file under `packages/prompt-templates/templates/`.
2. Register the type in `packages/prompt-templates/meeting-types.json` with:
   - `id`
   - `label`
   - `template_file`
