# Architecture Notes

## Backend stages

The backend processes each uploaded image through these stages:

1. `validating`: file type, dimensions, readability, and basic contrast checks.
2. `preprocessing`: grayscale normalization and contour preparation.
3. `rebuilding`: track boundary extraction and normalization into a shared geometry model.
4. `analyzing`: centerline, width profile, and heuristic racing-line generation.
5. `rendering`: PNG and GIF artifact export.

Task status is stored as JSON under `data/tasks`, while generated files live in `data/outputs/<task_id>`.

## Frontend flow

The frontend keeps the client simple:

- upload a file
- receive a `task_id`
- poll task status until completion or failure
- render normalized output previews and download links

## Key tradeoffs

- File-backed task storage keeps deployment simple for the MVP.
- The detection pipeline is heuristic rather than ML-based.
- Rendering uses Pillow to avoid heavy plotting dependencies.
