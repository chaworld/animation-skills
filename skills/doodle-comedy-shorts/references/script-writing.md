# Writing the script (the part that decides whether it is funny)

The animation can be fixed later; a script that repeats itself cannot. Spend real effort here and run
`scripts/joke_check.py` before any voice is generated.

## The format that works

A deadpan narrator treats a tiny personal problem like a government agency or a company.
Everything is said seriously; the jokes come from the gap between the tone and the stakes.

Shape for ~3 minutes (80–100 short lines):

1. **Hook (1–3 lines).** The problem, concrete and physical. 「凌晨三點，我被第七個包癢醒。」
2. **Founding (4–8 lines).** The agency is formed. Deadpan facts: staff of one, budget in exact small numbers, office = the bed.
3. **Three attempts.** Each one is a mini story: plan → why I'm confident → test → result → verdict stamp.
   **Every attempt must fail in a different way** (see below). Escalate: each attempt is bigger or stranger.
4. **Collapse / reframe.** Something from outside ends it, or the narrator realises the real enemy.
5. **Closing report.** A list of exact numbers (簽約，零份。翻譯，一句。…). Short lines, one per beat.
6. **Turn.** A sincere twist (「這可能是我這學期，讀最多的一次。」) or a callback to the hook.
7. **Comment ask.** One question to the audience plus a small self-deprecating promise.

## Joke types (tag every punchline with one)

| Type tag | What it is | Example from earlier films |
|---|---|---|
| 機構戲仿 | Formal procedure for a trivial thing | 「我向家裡的電風扇，申請了技術合作。」 |
| 一人組織 | The agency is just me | 「員工一名，就是我。」「員工沒有意見，因為員工也是我。」 |
| 精確數字 | Deadpan exact figures | 「研發預算，零元。」「信心度，百分之十二。」 |
| 土法發明 | Absurd DIY solution described seriously | 「材料是，一個碗，一條橡皮筋，跟我妹的鈴鐺。」 |
| 反效果 | The plan works too well / backwards | 「它翻得比我讀得還快。」 |
| 字面反轉 | A phrase taken literally | 「錄到了我最真實的狀態。」「蚊子，不識字。」 |
| 第三方 | Someone else reacts and changes the outcome | 「她說我再吵，就要跟媽媽講。」「室友把我的喇叭沒收了。」 |
| 三段遞進 | Rule of three, last one off | 「打到自己兩下，第三下打到室友。」 |
| 清單歪掉 | A list whose last item betrays the narrator | 「第四條，如果真的很餓，請叮室友。」 |
| 升級連發 | Each line raises the stakes of the last | 「帶了兩個朋友 → 一整個家族 → 米其林三星 → 門口排隊 → 五星評論」 |
| 誇張比喻 | A ridiculous comparison stated as fact | 「我的左腳，變成了米其林三星。」 |
| 科技戲仿 | AI / apps / data used on something silly | 「翻譯結果是：請問你是O型嗎？」 |
| 擬聲節奏 | Sound and rhythm as the joke | 「啪。啪啪。啪啪啪啪。」 |
| 視覺梗 | Only works on screen | 「頭上還戴了一個碗。因為我忘了拿下來。」 |
| 重新定義 | The real opponent was something else | 「最大的對手，不是蚊子，是國防部。」 |
| 真心反轉 | Accidental sincere win | 「這可能是我這學期，讀最多的一次。」 |
| 回呼 | Pays off an earlier joke (tag `"callback": true`) | 「牠站在蚊帳外面，好像在等我開會。」 |

Invent more types when needed; the tag just has to name the mechanism honestly.

## Rotation rules (why film 2 was the weakest)

Three films were made while this skill was written. The first (防睡研發部) was the funniest, the third (蚊子外交部) was OK,
and the second (布丁安全局) was not funny, because it used the same kind of joke too many times. Concretely:

- **布丁安全局:** all three plans fail the same way: 「隔天早上，布丁（又）不見了」 + a witty note from the roommate.
  The audience learns the pattern after the first one, so plans 2 and 3 have no surprise left.
  It also reused film 1's 一人組織 lines (局長一名，就是我；出席人數，一人).
- **防睡研發部:** three failures by three different mechanisms: the fan works *too well* (反效果), the wrong
  person wakes up (第三方), the recording captures snoring (字面反轉). Plus a visual payoff (the bowl) and a sincere turn.
- **蚊子外交部:** strong variety in the middle (科技戲仿, 升級連發, 擬聲節奏, 重新定義), but 「隔天早上」 opens
  three reveals, which flattens it a little.

So:

1. **No joke type more than twice** in a film (callbacks don't count). `joke_check.py --max 2`.
2. **Never the same type on two punchlines in a row.**
3. **At least 6 different types** in 3 minutes (≈1 punchline every 6–10 s).
4. **Each attempt fails by a different mechanism**: too effective, wrong target, someone else intervenes,
   it succeeds but creates a new problem, it is literally true but useless, the opponent adapts…
   Write the three failure mechanisms down before writing any lines.
5. **Vary how a result is revealed.** Not 「隔天早上，X不見了」 every time. Rotate: show it on screen with no words,
   a number, a third person's line, a sound, a cut straight to the consequence, a stamp.
   `joke_check.py` flags any short sentence (≤8 chars) used more than twice.
6. **Don't recycle the previous film's lines.** If a series uses the agency premise, change who the "staff"
   is or the bureaucracy being mocked (contract, treaty, market survey, customer complaint, press release…).
7. **One premise, many angles.** The institution is the frame, not the joke. Once it is set up, the
   punchlines should come from other types.

## Writing for the voice and the subtitles

- Short lines: 4–16 characters. Split on the beat: setup line, then the punchline as its own line.
- Put a comma where the narrator should pause: the timeline uses it (`commaF`) to time punch-ins.
- Add `"beat": 0.3` (seconds) after a setup line when the punchline needs a pause.
- Avoid words TTS or ASR misreads: polyphones like 著 (zhe/zhuó), names that are homophones of common words.
  `check_av.py lines` will show you which lines came out wrong.
- Numbers in Chinese words (三十五元, 百分之十二), not digits, so both engines read them right.
- Keep on-screen words few; the narration carries the story, the screen carries the visual joke.

## script.json

```json
{
  "title": "…",
  "voice": {"gemini_model": "gemini-3.8-flash-tts", "gemini_voice": "Charon",
            "gemini_style": "台灣口音的年輕男生，一本正經像在報新聞，講到荒謬的地方不笑場",
            "kokoro_sid": 60, "kokoro_speed": 1.12},
  "gap": 0.12, "lead": 0.2, "tail": 0.5,
  "lines": [
    {"shot": "room", "tts": "期末考前一晚，"},
    {"shot": "card", "tts": "員工一名，就是我。", "joke": "一人組織"},
    {"shot": "test", "tts": "實測結果，", "beat": 0.3},
    {"shot": "pages", "tts": "它翻得比我讀得還快。", "joke": "反效果"}
  ]
}
```

- `shot`: consecutive lines with the same shot name form one block in `shots.py`.
- `tts`: what is spoken. `sub` (optional): subtitle text if different (defaults to `tts` without trailing punctuation).
- `joke` / `callback`: for `joke_check.py`. `beat`: extra silence after the line.
- `style` (Gemini) or `kokoro_speed` per line override the defaults (e.g. a whisper, a shout).

Also save a readable script (Markdown table: time, line, shot) next to the video for the user; time comes from
`src/timeline.json` after the voice is made.
