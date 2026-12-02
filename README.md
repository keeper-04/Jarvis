# JARVIS

A private voice assistant that runs completely on your own computer. You talk, it understands, acts, and answers out loud. No accounts, no API keys, no internet needed after setup.

**Works now:** voice in, voice out (English), open apps, smart lists (to-do, shopping, ideas, any list you name; it files items by meaning and checks them off when you say you finished).
**Not yet:** Google Calendar and Gmail, wake word, start with Windows.

## How it works
- **Listening:** Whisper (faster-whisper) turns your speech into text.
- **Understanding:** a small language model running in Ollama decides what to do (default `qwen2.5:7b`).
- **Speaking:** Piper reads the answer aloud.

## Run on Windows
1. Install **Python 3.11 or 3.12** from python.org (tick "Add Python to PATH") and **Ollama** from ollama.com.
2. Double-click `setup.bat`. It installs the packages and downloads the language model (about 5 GB, once).
3. Double-click `run.bat` for voice, or `run.bat --text` to type instead (good for a first check). `run.bat` starts Ollama if needed and runs setup if you skipped it; the window stays open so you can read any message.
4. If something does not work, open a terminal in this folder and run `.venv\Scripts\python -m jarvis --check`. It says which part is missing: packages, Ollama, the model or the microphone.

Press Enter, wait for the beep, speak, then stop talking; it answers. Say "exit" to quit. The first voice run downloads the speech model (about 250 MB) and the voice (about 60 MB); after that it works offline.

A PC with 16 GB of RAM runs the default model fine. If it feels slow, set `JARVIS_LLM=qwen2.5:3b` in a `.env` file (copy `.env.example`) and run `ollama pull qwen2.5:3b`. Small models can misunderstand now and then; a bigger one (for example `qwen2.5:14b`) is more reliable if your PC can take it.
If listening cuts you off or never stops, tune `JARVIS_SILENCE_SECONDS` and `JARVIS_SPEECH_RATIO` in `.env`.

## Privacy
Nothing leaves your PC while JARVIS runs. The only downloads are the one-time model files (language model from Ollama, speech model and voice from Hugging Face). No audio or transcripts are saved. Your lists are in `data/lists.json`.

## Custom apps
Add `data/apps.json`, e.g. `{"steam": "C:\\Program Files (x86)\\Steam\\steam.exe"}`.

## Team workflow
`reports/` holds project-manager review reports; the engineer reads them and works through the findings.
