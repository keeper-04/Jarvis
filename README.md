# JARVIS

A personal voice assistant for your own computer. You talk in Greek or English, it understands, acts, and answers out loud.

**Works now (prototype):** voice in, voice out, open apps, smart lists (to-do, shopping, ideas, any list you name; it files items by meaning and checks them off when you say you finished).
**Not yet:** Google Calendar and Gmail (planned next), start with Windows, wake word.

## Run on Windows
1. Install Python 3.11+ from python.org (tick "Add to PATH").
2. In this folder: `python -m venv .venv`, then `.venv\Scripts\activate`, then `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and paste your Anthropic API key.
4. `python -m jarvis` (voice) or `python -m jarvis --text` (typing, good for a first check).

Press Enter, speak, stop talking; it answers. Say "exit" to quit. The first voice run downloads the speech model (about 500 MB for `small`).

## Privacy
Speech recognition and your lists run on your PC. Only the text of what you say, plus your list contents, is sent to the Claude API to understand it. Spoken replies use Microsoft's online neural voices (edge-tts) and fall back to offline Windows voices without internet.

## Custom apps
Add `data/apps.json`, e.g. `{"steam": "C:\\Program Files (x86)\\Steam\\steam.exe"}`.

## Team workflow
`reports/` holds project-manager review reports; the engineer reads them and works through the findings.
