# ReelForge AI development

The Windows studio runs in one FastAPI process with a durable SQLite queue and a single background renderer. UI source is in `web/src`, served from `web/static`. The API lives in `app/main.py`, with migrations in `app/migrations`. Use `studio_director` for scripts, research and provider work. Keep media composition, timing and validation inside `engine`. Operator skills in `skills` are independent of the running application. See SKILLS.md for discovery.

Use the project-local Python 3.12 environment. Run `.venv\Scripts\python.exe -m pytest -q` and `.venv\Scripts\python.exe -m engine.demo both`. From web, type-check and run `node build.mjs` after UI edits. Exercise project creation, render, revision, archive import and playback through the API and verify actual frames in both languages.

Work from IMPLEMENTATION_STATUS.md and CONTINUE.md. Record test evidence and limitations. Keep source licenses alongside inputs, encode only server-resolved local media, use argument arrays and bounded subprocesses. Preserve earlier project versions. Add forward-only numbered migrations. Check the server-owned ledger before paid operations. Never enable spending or publishing during development. Keep credentials in server environment variables. Test at zero cost first.
