# JARVIS

A personal voice assistant for your own computer. You talk in Greek or English, it understands, acts, and answers out loud.

**Works now (prototype):** voice in, voice out, open apps, smart lists (to-do, shopping, ideas, any list you name; it files items by meaning and checks them off when you say you finished).
**Not yet:** Google Calendar and Gmail (planned next), start with Windows, wake word.

## Run on Windows
1. Install **Python 3.11 or 3.12** from python.org (tick "Add Python to PATH"). Newer versions may lack some packages.
2. Double-click `setup.bat`. Then open the new `.env` file with Notepad, paste your Anthropic API key after `ANTHROPIC_API_KEY=` and save. (Make sure it is not saved as `.env.txt`.)
3. Double-click `run.bat` for voice, or `run.bat --text` to type instead (good for a first check).

Press Enter, wait for the beep, speak, then stop talking; it answers. Say "exit" or "αντίο" to quit. The first voice run downloads the speech model (about 500 MB for `small`). For better Greek on a fast PC set `JARVIS_WHISPER_MODEL=medium` in `.env`.
If listening cuts you off or never stops, tune `JARVIS_SILENCE_SECONDS` and `JARVIS_SPEECH_RATIO` in `.env`.

## Privacy
Speech recognition and your lists run on your PC. Sent over the internet: the text of what you say and your open list items (to Anthropic, to understand you), and each spoken reply (to Microsoft's edge-tts voice service; without internet it falls back to offline Windows voices, which may lack Greek). The speech model is downloaded once from Hugging Face. No audio or transcripts are saved. Typical cost is a few cents per day.

## Custom apps
Add `data/apps.json`, e.g. `{"steam": "C:\\Program Files (x86)\\Steam\\steam.exe"}`.

## Team workflow
`reports/` holds project-manager review reports; the engineer reads them and works through the findings.
