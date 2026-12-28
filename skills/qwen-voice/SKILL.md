---
name: qwen-voice
description: Speak lines in natural Mandarin (and English, Japanese, Korean and six more languages) with Qwen3-TTS on the user's own computer, free, without an account or a graphics card — one WAV per line, checked by a speech recogniser and spoken again when a word was misread, ready to drop into any film of this plugin. Use this whenever the user asks for 配音, 旁白, 換聲音, 換配音, 聲音太機械, 中文語音合成, 台詞轉語音, Qwen TTS, 免費配音, 本機 TTS, text to speech, voice-over, narration, a better or warmer voice for a video, or dubbing a film made with ink-explainer, glow-figures, retro-tv-shopping, doodle-comedy-shorts or manga-story-shorts, even if they only say the current voice sounds robotic.
---

# A better free voice: Qwen3-TTS

The film skills of this plugin speak with Kokoro: small, quick, a little flat. Qwen3-TTS sounds more like a person, breathes and pauses, and runs on the same computer. It costs patience instead of money:

| Measured, same 12 Chinese lines, 4-core Xeon, no graphics card | Work for 1 s of voice | Memory | Right at first try | After retries |
|---|---|---|---|---|
| Qwen 1.7B, Serena | 3.2 s | 11.1 GB | 12 of 12 | 12 |
| Qwen 0.6B, Vivian | 2.2 s | 7.3 GB | 11 of 12 | 12 |
| Qwen 0.6B, Serena (the default) | 2.4 s | about 7 GB | 9 of 12 | 11 |
| Qwen 0.6B, Uncle_Fu | 3.2 s | about 7 GB | 9 of 12 | 12 |
| Kokoro, voice 58 | 1.2 s | 0.8 GB | 9 of 12 | not retried |

"Right" means that a recogniser wrote down the same sounds. It does not hear tones and it can be wrong itself, so somebody has to listen once.

## Workflow

`S` is this skill's folder.

1. **Install** in an environment of its own: `references/setup.md`. Then `python $S/scripts/say.py setup` (2.6 GB) and `doctor`.
2. **Let the user choose the voice.** Speak the film's first two lines with two or three voices, give them the files, ask. You cannot hear which one fits; they can.
   `python $S/scripts/say.py text two-lines.txt -o try/serena --voice Serena`
3. **Speak everything.** One of:
   - a film of this plugin: `say.py film my-film --voice Serena`, or a voice for each speaker: `--map NARRATOR=Serena,P=Vivian,B=Uncle_Fu`. The names are those in the film: `who` or `v` of a line, or the voice name behind it
     (`WOMAN`, `SMALL`); `NARRATOR` is whoever speaks without a name. The files land in `my-film/voice/`, where the film skills look first;
   - any other text: `say.py text lines.txt -o out`, one line of text per file, plus `all.wav` with everything in a row.
4. **Read the report.** Lines marked "listen to this one" were misread in every try. Usually a number, an English name or a rare character: write the sounds in `tts` ("GPU" → "G P U", "2026" → "二零二六"), keep `say` or `text` as it should be read on the screen, run the same command again: unchanged lines, voices and good takes are kept.
   A single line that sounds wrong: `--seed 2 --only copy_1`.
5. **Make the film again, in the film skill's own environment**, not in this one: `make.py plan my-film`, read its notes, then `make.py all my-film`. For doodle-comedy-shorts: `tts.py --engine files`, `timeline.py`, then as usual. Cues that hang on words follow the new voice; times written as plain numbers do not, so look at those. Qwen takes its time: 30 lines that lasted 46 s with Kokoro lasted 62 s with Qwen's Vivian, 14 s became 21 s with Uncle_Fu. `--speed 1.12` takes part of that back without changing the pitch, and needs no new reading.

## Voices

| Voice | |
|---|---|
| `Serena` | warm, gentle young woman; the best first choice for explaining |
| `Vivian` | bright, slightly edgy young woman |
| `Uncle_Fu` | seasoned man, low and mellow; misreads a little more often |
| `Dylan` · `Eric` | young man with a Beijing accent · lively man with a Sichuan accent |
| `Ryan` `Aiden` · `Ono_Anna` · `Sohee` | made for English · Japanese · Korean |

There is no voice with a Taiwanese accent. Say so before the user finds out.

`--model 1.7b` is calmer and follows an instruction: `--style "像跟朋友聊天一样，轻松、自然"`, or a `style` for a single line in the JSON list. The small model ignores it, so the program refuses it there.

## Good to know

- **Traditional characters** are turned into simplified ones only for reading; words stay as they are.
- **A recording of the user** beats every model: put `my-film/voice/<line id>.wav` (or `.flac`, `.mp3`) there. This program leaves every file alone that it did not make, and says so; `--replace` overrides that, for example when a doodle film still holds the old Kokoro files.
- **It takes a while and is quiet meanwhile.** 30 lines need 3 to 6 minutes on 4 cores, several times that beside a running render. Start long jobs in the background with a log file, and not while a film is being drawn.
- **Very short lines** ("早睡！") are often misheard by the recogniser even when they are right; listen before you change them.
- **The first line of a batch may differ in mood from the last.** If a film sounds uneven, speak all lines again with another `--seed`, not single ones.
- **The voices are the model's own nine.** This skill does not copy the voice of a real person.
- Tell the audience if it matters to them: some platforms ask for a note on synthetic voices.
