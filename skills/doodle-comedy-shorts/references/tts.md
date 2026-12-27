# Narration (TTS)

```bash
python3 scripts/tts.py --script script.json --out voice/ --engine auto   # or gemini / kokoro
python3 scripts/tts.py --script script.json --out voice/ --only 12,40   # redo some lines
```

One WAV per line (`voice/lineNN.wav`), trimmed by loudness so each file starts where speech starts. The real
durations go to `voice/durs.json`, and the whole timeline is built from them. Never fit the voice to a fixed timeline.

## Engines

| | Gemini TTS (`gemini`) | Kokoro (`kokoro`) |
|---|---|---|
| Quality | Natural Taiwanese-Mandarin delivery, follows a style prompt | Clear but flatter, slightly mainland accent |
| Cost | Paid API (user's own key) | Free, local (sherpa-onnx, CPU) |
| Needs | `GEMINI_API_KEY` | `KOKORO_DIR` model folder (setup_env.sh downloads it) |
| Defaults | model `gemini-3.8-flash-tts`, voice `Charon` | speaker 60 (male), speed 1.06–1.12, text converted to Simplified first |

`auto` uses Gemini when a key is found, otherwise Kokoro.

### Asking before spending

Gemini costs the user money on a paid-tier key. Before the first Gemini run in a conversation, tell the user the
estimate and get a yes, unless they already asked for Gemini and supplied the key for this purpose.
A 3-minute film (88 lines) measured in December 2026: about 3,900 audio tokens out + 730 text tokens in ≈ US$0.035 at
$0.50 / $9.00 per million (in / out), the price until 2026-12-31; from 2027-01-01 it is $1.00 / $18.00, so about US$0.07. The free tier is
free but rate-limited. `tts.py` prints the estimate from the real usage after each run (`voice/usage.json`).
Re-check the price page (aistudio.google.com/docs/pricing) if the date has moved on.

### The key

`scripts/gemini_key.py` looks for `GEMINI_API_KEY` in: the environment, `--env-file`, `$DOODLE_ENV_FILE`,
then `./.env`. Ask the user to put it in a `.env` file themselves (`GEMINI_API_KEY=...`, `chmod 600`).

- Never print, log, echo, or write the key anywhere: not in scripts, notes, memory, reports, or the project.
- Keep `.env` out of every zip or deliverable: package with an exclude (`zip -r out.zip film -x '*.env' '*/.env'`)
  and grep the archive for the key before handing it over (load it with `load_key()` inside Python, compare, print only yes/no).
- If a key appears in a chat message or an uploaded file, use it only as the user asked and don't repeat it back.

### Style prompt

`voice.gemini_style` is a sentence in Chinese describing the narrator; a per-line `style` overrides it.
What worked: 「台灣口音的年輕男生，像在認真報新聞一樣一本正經，語氣平穩但帶點無奈，講到荒謬的地方不笑場」.
Per-line overrides for whispers (「小聲，像怕被聽到」) or the closing ask (「輕鬆一點，像在跟觀眾聊天」).

### Known quirks

- Gemini sometimes starts softly 0.1–0.3 s into the file; the RMS trim fixes the sync. Keep it on.
- Gemini occasionally returns a 429 or empty audio: the script retries; for stubborn lines rerun with `--only`.
- Kokoro reads 著 as zhù and stumbles on some names: rewrite the line rather than fight it.
- Both: write numbers as Chinese words.
