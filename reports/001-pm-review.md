# PM Review 001 - JARVIS prototype (branch jarvis-v2-prototype)
Basis: code reading of README.md, jarvis/*, tests/*. 7/7 tests pass on Linux. No audio, Windows or live API run. Audio findings are from code only.

## 1. What meets the goals
- Voice in and out, Greek and English: local faster-whisper (stt.py) and edge-tts with a Greek/English voice switch (tts.py). Offline pyttsx3 fallback exists.
- Open apps: the LLM can only pick a name from a fixed dict (apps.py). No arbitrary command execution, which is good.
- Lists: add, complete, reopen, remove and delete (tools.py, lists.py). The model routes items by meaning against the existing lists. Item ids make check-off exact. History trimming keeps tool pairs intact. JSON is written atomically.
- Honest scope: the README and system prompt both say Calendar and Gmail are not built. `.env` and `data/` are git-ignored. A `--text` mode allows a first check without a mic.

## 2. Problems, by priority
### Blocker / High
1. HIGH (brain.py:38-60) One failed turn can break the session for good. If the API call or a tool raises (network drop, disk error), the history is left with an assistant `tool_use` and no `tool_result`. Every later turn then fails with a 400 error. Fix: snapshot `len(history)` at the start of `respond` and roll back in a `try/except`. Catch all exceptions in `Tools.run`. Set an `anthropic.Anthropic(timeout=30)`.
2. HIGH (__main__.py:11) "γεια" is in EXIT_WORDS, so saying "Γεια σου Jarvis" (hello) quits the program. Remove it. Use "αντίο" and "τέλος", and match exit only when the whole utterance is an exit word.
3. HIGH (stt.py:32) Whisper runs with no `language`. Short Greek commands are often detected as another language, and `small` is weak at Greek. Fix: pass the `language_probs` from `detect_language`, restrict to el/en, and retry with the better of the two. Add an `initial_prompt` with common bilingual words (list names, app names). Default to `medium`, with `small` as the "slow PC" option. Document the time cost on CPU.
4. HIGH (stt.py:12) The voice-end rule is hardcoded: RMS 0.012, 1.2 s of silence, 30 s maximum. With a quiet mic it will say "heard nothing" every time. In a noisy room it never stops. A natural pause while dictating ("milk... bread") cuts the sentence off, and a long list is cut at 30 s. Fix: measure the room noise for 0.5 s at start and set the threshold from it. Put the values in config/.env (`JARVIS_SILENCE_SECONDS` etc.). Use a longer silence (about 1.8 s) when the sentence ends mid-thought. Play a short beep when listening starts and ends.
5. HIGH (README.md:9-11) Windows first-run risks.
   - `.venv\Scripts\activate` fails in PowerShell with "running scripts is disabled". Add the workaround, or tell them to run `.venv\Scripts\python -m jarvis` and skip activating.
   - On a newly installed Python 3.13/3.14, pygame, ctranslate2 or numpy wheels may be missing, so pip tries to compile and fails. State a tested version (3.11 or 3.12) and pin the requirements. I could not test this here.
   - `.env` is easy to save as `.env.txt` in Notepad. Say how to avoid it.
   - A missing API key currently gives a raw traceback (brain.py:33). Catch it in main and print plain instructions.
   - Move `pytest` out of requirements.txt. Ship `run.bat` and `setup.bat` so the owner never touches the venv.
6. HIGH (apps.py:58-61) The app launcher reports "Opened X" even when `start` fails. `Popen(shell=True)` never reports failure, so Windows shows an error dialog and Jarvis says success. This breaks the "never claim" rule. Spotify from the Store and Word may not resolve. Fix: use `os.startfile`, or check `shutil.which` and the registry App Paths first. Support `spotify:` style URI targets. Return failure honestly.

### Medium
7. MEDIUM (apps.py:26-28) "υπολογιστής" means "computer", not "calculator". Add "κομπιουτεράκι". Lookup is exact match only. Make it accent-insensitive and case-insensitive (NFD strip, final sigma). Add a fuzzy match (difflib) with a "did you mean...?" reply. Add Greek names for chrome, word, excel and others.
8. MEDIUM (lists.py:66-73) `remove()` on an unknown list creates an empty phantom list (reproduced: `remove('ghost',['x'])` leaves `names()==['ghost']`). Use `.get` and do not assign when absent.
9. MEDIUM (lists.py:27, 49) Two problems. List names are only lowercased, so "αγορές" and "αγορες" (no accent) become two lists. Fix: strip accents for the key and keep a display name. A correct id with the wrong list name (the model slips) returns "No matching items". Fix: look the id up across all lists.
10. MEDIUM (lists.py:17-19) A corrupt `lists.json` is silently replaced by `{}` and overwritten on the next save, which loses the owner's data. Fix: rename the bad file to `lists.json.bad-<time>`, keep a rolling `.bak` of the last good save, and tell the user.
11. MEDIUM (brain.py:7-14, 44) Long lists, reading aloud, and cost. The whole store, including every done item forever, is sent on each turn. That is a privacy surface, and cost and latency grow without limit. The prompt says "one or two short sentences", which contradicts "read a list aloud". `max_tokens=600` can cut off a reply or a tool call, and `stop_reason` is never checked. Fix:
    - Add a `read_list` tool that returns open items. Read in chunks of 5-7 and ask "continue?". Voice the number of items first.
    - Send only open items plus counts, with done items on request.
    - Add an auto-archive of done items older than N days and a "clear completed" tool.
    - Handle `stop_reason == "max_tokens"`.
12. MEDIUM (tts.py) No interruption (barge-in). `speak` blocks until playback ends, and the mic is closed during playback. A long reply cannot be stopped. Keys typed while it speaks are buffered and start the next listen on their own. The whole reply is synthesised before playback starts, so latency is high. Fix: add Enter or Esc to stop (`pygame.mixer.music.stop()` from a thread). Split into sentences and play the first while synthesising the rest. Flush stdin before listening.
13. MEDIUM (tts.py:22-24) Any edge-tts error (including a pygame audio-device error) falls back to pyttsx3 without a message. A fallback after a partial playback can speak the reply twice. Windows often has no Greek offline voice, so Greek is then read by an English voice as gibberish. Fix: log the reason, tell the user when Greek is unavailable offline, and call `pygame.mixer.init()` once.
14. MEDIUM (__main__.py:51-55) The error spoken is `Something went wrong: {exc}` in English with raw text, even for a Greek user. Fix: use a short two-language message and write details to `data/jarvis.log`. Add a spoken "I did not catch that" when nothing was heard (now only printed).
15. MEDIUM (lists tools) Destructive voice actions have no confirmation: `delete_list` and `remove_items` run as soon as the model decides. A misheard "delete the list" is a data loss risk. Fix: ask "delete the shopping list with 12 items?" and wait for yes (or soft-delete with undo for 1 minute).
16. MEDIUM (privacy) The README is accurate, but does not say these things.
    - Every reply is sent to Microsoft's servers by edge-tts (an unofficial service that can break).
    - The Whisper model comes from Hugging Face on first run.
    - Anthropic receives the full list context each turn.
    Fix: add an `--offline-voice` flag or a `JARVIS_TTS=local` setting, and state these in the README. Never write audio or transcripts to disk (currently correct).

### Low
17. LOW (tools.py:66-72) `except AttributeError` also hides real bugs inside tools. If the model sends `items` as a string, `add` stores each character as an item. Validate argument types. Do not add duplicates of an open item with the same text.
18. LOW (brain.py) The prompt has no current date or time, which Calendar will need soon. Add it now. Use prompt caching for the static part.
19. LOW (README.md:14) "Press Enter, speak" is push-to-talk in a console window, with no wake word or hotkey. Acceptable for a prototype, but say so. Next: a global hotkey (Windows) or a wake word.
20. LOW (config.py) The Greek console may show `?` in old cmd.exe. Suggest Windows Terminal or `PYTHONUTF8=1`. `.env` and Notepad's BOM are untested.
21. LOW (tests) There are no tests for stt.py, the Tts fallback, `__main__`, the error rollback, a corrupt JSON file, accented Greek names, or apps.json. The test suite never touches a real mic, so a live checklist (below) is required. Add the fixes above with tests.
22. LOW The model name `claude-sonnet-5-5` is set in two places (.env.example and config.py) and can drift. The default `JARVIS_MODEL` may incur cost on every turn. Mention an approximate cost in the README.

## 3. Owner acceptance checklist (Windows, with `--text` first, then voice)
1. Follow the README only. Does `python -m jarvis --text` start with no traceback? (If not, report the exact message.)
2. Type: "open notepad". Notepad opens and Jarvis says so. Then "open spotify" (installed or not). The reply must match what really happened.
3. Voice: say "Add milk, bread and call the dentist". Expect milk and bread on shopping and the dentist on to-do. Say it again in Greek: "Πρέπει να πάρω γάλα και να τηλεφωνήσω στον γιατρό".
4. Say "I bought the milk" / "Πήρα το γάλα". It is checked off. Ask "what is left?" and it lists only open items.
5. Say "Γεια σου". Jarvis must NOT quit (known bug #2).
6. Pause for 1.5 s mid-sentence while naming three items. Are all three heard? Try a 20-item list: is it read in parts, and can you stop it?
7. Quiet room, then with the TV on. Does it ever say "heard nothing" or never stop listening?
8. Unplug the internet. Does the next turn recover when the network returns? Does a Greek reply still get a voice?
9. Restart. Are the lists still there? Open `data/lists.json` and check that it is readable.
10. Ask "what is on my calendar?". It must honestly say it is not connected.
