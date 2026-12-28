# 動畫短片 skill：用 Claude Code 做 Reels、Shorts 直式短片

想做 IG Reels、YouTube Shorts 或 TikTok 短片，但不會剪片、不會畫動畫？裝上這組 Claude Code skill，說一句話，它就幫你寫劇本、配音、畫動畫、放上畫面文字和配樂，做完再檢查，輸出 1080×1920 的 MP4。五種風格，加一個配音工具。

除了 Claude Code 本身，不需要其他付費服務或金鑰。**唯一的例外：漫畫風的鏡頭如果想用 AI 影片模型來做，要用你自己的 Google Flow（或 Kling 之類）帳號和點數。** 同一支 skill 也能用 3D 墨線畫，那條路免費。

Claude Code skills that turn a one-line idea into an animated vertical video for Instagram Reels, YouTube Shorts or TikTok: script, voice-over, animation, on-screen text, music and checks, exported as a 1080×1920 MP4. Five styles and a free local text-to-speech voice. No paid service or API key is needed beyond Claude Code itself, except if you choose to make manga shots with an AI video model: that uses **your own Google Flow (or similar) account and credits**. Narration is in Traditional Chinese (Mandarin). [Read more in English](#english)

| 手繪慢解說 `ink-explainer` | 漫畫風劇情 `manga-story-shorts` | 黑底發光小人 `glow-figures` |
|---|---|---|
| ![手繪解說範例](docs/ink-explainer.gif) | ![漫畫風短片範例](docs/manga-story-shorts.gif) | ![黑底發光小人範例](docs/glow-figures.gif) |
| 米色紙、會抖的墨線、便利貼和小角色，一句話配一個畫面。適合把一篇文章或一個觀念慢慢講清楚。 | 墨線、平塗、像翻漫畫。靠動作和表情說故事，只有字幕，沒有旁白。 | 黑色舞台、會發光的小角色、地板倒影，大字跟著聲音一個一個亮起來。適合把一個觀念或一件小事演成故事。 |
| 30 秒到 3 分鐘。有旁白、配樂、音效、資料來源註記。 | 15–90 秒。有字幕、配樂、音效。 | 15–75 秒。有旁白、角色對話、配樂、音效。 |

| 復古電視購物風 `retro-tv-shopping` | 手繪塗鴉搞笑 `doodle-comedy-shorts` | 免費中文配音 `qwen-voice` |
|---|---|---|
| ![復古電視購物風範例](docs/retro-tv-shopping.gif) | ![手繪塗鴉範例](docs/doodle-comedy-shorts.gif) | 不是風格，是聲音。用 Qwen3-TTS 在自己的電腦上配音，比內建的聲音自然。每句唸完會自動聽寫核對，唸錯就重唸。 |
| 主持人大喊、金色立體大字、放射光、跑馬燈、錄影帶雜訊。把任何東西當成深夜購物台的商品來賣。 | 一本正經的旁白，把一件小事當成公司或政府機關在處理。歪歪的線、純色塊、推鏡頭。 | 一個指令就能幫上面有旁白的四種風格換聲音，也可以單獨拿來把台詞轉成語音檔。 |
| 20–70 秒。有旁白、配樂、音效。 | 15 秒到 3 分鐘。有旁白和字幕，沒有配樂。 | 不用帳號、不用顯示卡，但要等。 |

預覽都是用這個 repo 從頭做的。

## 我該用哪一個

- 想**把一件事講清楚**：`ink-explainer`（慢、溫和）或 `glow-figures`（暗、有戲）。
- 想**說一個小故事，不靠旁白**：`manga-story-shorts`。
- 想**好笑**：`retro-tv-shopping`（吵）或 `doodle-comedy-shorts`（冷）。
- 手上已經有一堆 **AI 影片片段**想剪成一支：`manga-story-shorts` 只用剪接的部分也可以。
- 覺得**聲音太機械**：`qwen-voice`。

不用記名字，直接跟 Claude 說你要什麼，它會自己挑。

## 需要什麼

- [Claude Code](https://code.claude.com/docs)，讓它照 skill 做；自己下指令也可以。
- 第一次要連網下載套件和語音模型。都不需要顯示卡。

| | Python | 其他 | 硬碟 |
|---|---|---|---|
| 手繪慢解說 | 3.10 以上 | ffmpeg | 約 0.8 GB |
| 漫畫風，在自己電腦上畫 | 一定要 **3.13** | ffmpeg | 約 2 GB |
| 漫畫風，用 AI 影片模型 | 3.10 以上 | ffmpeg，**你自己的 Google Flow 之類的帳號和點數** | 約 0.2 GB |
| 黑底發光小人 | 3.10 以上 | ffmpeg | 約 0.8 GB |
| 復古電視購物風 | 一定要 **3.13** | ffmpeg | 約 2 GB |
| 手繪塗鴉搞笑 | 3.10 以上 | ffmpeg、curl、tar、Node.js（20.19 以上、22.13 以上或 24 以上） | 約 1.5 GB |
| Qwen 配音 | 3.10 到 3.13 | 8 GB 可用記憶體（大模型 12 GB） | 約 10 GB |

**只在 Linux（Ubuntu 24.04）實際跑過。** macOS（要 3D 的那兩支需要 Apple 晶片）和 Windows 上套件都有，但沒測過。塗鴉的安裝腳本是 bash，Windows 請用 WSL。

## 安裝

在 Claude Code 裡輸入：

```
/plugin marketplace add chaworld/animation-skills
/plugin install animation-skills@chaworld-animation
```

或在終端機：

```bash
claude plugin marketplace add chaworld/animation-skills
claude plugin install animation-skills@chaworld-animation
```

不想裝外掛的話，把 `skills/` 裡的資料夾複製到 `~/.claude/skills/` 也行。

## 做第一支片

開一個新的空資料夾，在裡面打開 Claude Code，直接說你要什麼：

> 用手繪解說的風格做一支 45 秒的短片，講「時鐘為什麼往右轉」。

> 做一支 20 秒的漫畫風短片：兩個陌生人在雨天搶最後一把傘。用 3D 畫，不要花點數。

> 我有 Google Flow 的帳號，幫我把這個故事寫成分鏡和提示詞，我生成片段後你幫我剪。

> 做一支 30 秒的黑底發光小人短片，講「備份要真的還原過一次才算數」。

> 做一支 30 秒的復古電視購物風短片，賣「出門記得帶傘」。

> 做一支 15 秒的塗鴉搞笑短片，講我為了省洗碗發明的方法。

> 這支片的聲音太機械了，換成 Qwen 的聲音，先給我聽兩種。

第一次 Claude 會先裝需要的套件（時間看網速，用到哪支裝哪支）。之後它會寫劇本、配音、畫圖，做完逐格檢查，再把 MP4 給你。

劇本先看過再讓它往下做，好不好看幾乎都在這一步決定。

### 自己下指令

除了塗鴉，每種風格都是同一套：一支片是一個資料夾，裡面一個 JSON，`make.py` 負責其他的。

```bash
git clone https://github.com/chaworld/animation-skills
S=$PWD/animation-skills/skills/ink-explainer      # 或 glow-figures、retro-tv-shopping

python3 -m venv ink && . ink/bin/activate         # retro-tv-shopping 要用 python3.13
pip install -r $S/scripts/requirements.txt
python $S/scripts/make.py setup                   # 下載語音模型，只要一次
python $S/scripts/make.py new my-film             # 複製一份範例，改 my-film/film.json
python $S/scripts/make.py stills my-film          # 先看靜態畫面
python $S/scripts/make.py all my-film             # 成品在 my-film/out/final.mp4
```

漫畫風：`story.json` 是分鏡、字幕和聲音，`shots.py` 是每一鏡誰做什麼。

```bash
S=$PWD/animation-skills/skills/manga-story-shorts

python3.13 -m venv manga && . manga/bin/activate
pip install -r $S/scripts/requirements-draw.txt   # 只剪 AI 影片的話，裝 requirements.txt 就好
python $S/scripts/make.py new my-film             # 想用 AI 影片就加 --clips
python $S/scripts/make.py look my-film            # 每一鏡看一張
python $S/scripts/make.py all my-film             # 成品在 my-film/out/final.mp4
```

Qwen 配音：裝在自己的環境裡，做完再回去重做影片。

```bash
S=$PWD/animation-skills/skills/qwen-voice

python3 -m venv voice && . voice/bin/activate
pip install -r $S/scripts/requirements.txt
python $S/scripts/say.py setup                    # 下載 2.6 GB，只要一次
python $S/scripts/say.py film my-film --voice Serena
```

手繪塗鴉搞笑：先把附的 15 秒範例跑出來，再改成自己的。

```bash
S=$PWD/animation-skills/skills/doodle-comedy-shorts

python3 -m venv doodle && . doodle/bin/activate
bash $S/scripts/setup_env.sh                  # 套件、語音模型、字型，只要一次
bash $S/scripts/new_project.sh film           # 建一個 Remotion 專案
cp $S/assets/example/* film/ && cd film
python $S/scripts/tts.py --script script.json --out voice --engine kokoro
python $S/scripts/timeline.py --script script.json --voice voice --project .
DOODLE_SCRIPTS=$S/scripts python draw_assets.py public/img
python $S/scripts/build_shots.py --project . --shots shots.py
npx remotion render Doodle out/video.mp4      # 成品在 film/out/video.mp4
```

JSON 怎麼寫，每支 skill 的 `references/` 裡有完整說明和圖鑑。那些文件是英文的，因為主要是給 Claude 讀。

## 費用

- 配音預設用免費的本機語音 Kokoro，想要更自然就用免費的 Qwen3-TTS。都不用金鑰，文字也不會傳出去。用 Claude Code 本身的費用另計。
- **漫畫風用 AI 影片模型時，花的是你自己的點數。** 2026 年 12 月用 Google Flow 實際做過一支 76 秒、16 鏡的片：Omni 1.2 Flash 每秒約 3 點，成片的鏡頭加起來 315 點，重試另計。價格會變，以按鈕上寫的為準。這個 skill 不會替你登入，也不會替你按生成。
- 塗鴉 skill 可以改用 Gemini 配音。2026 年 12 月實測，一支 3 分鐘的片約 0.035 美元；依 Google 公布的價格，2027 年起約 0.07 美元。用之前先看[最新價格](https://aistudio.google.com/docs/pricing)。
- 金鑰放在自己的 `.env`，不要貼進對話，也不要放進 repo。這個 repo 的 `.gitignore` 已經排除 `.env`。

## 做不到的事

- **聲音要自己聽。** 檢查程式會量音量、用語音辨識核對每句台詞，但聽不出語氣好不好。
- **本機語音沒有台灣腔。** Kokoro 和 Qwen 都是中國口音，Kokoro 情緒也比較平。
- **算圖要等。** 4 核心的電腦上，30 秒的手繪解說約 2 分鐘，發光小人約 3 到 4 分鐘，復古風第一次約 6 到 10 分鐘，漫畫風用 3D 畫約 20 到 40 分鐘。Qwen 配音每 1 秒聲音要算 2 到 3 秒。
- **漫畫風的 3D 人物比較簡單。** 頭髮和衣服不會像 AI 影片那樣飄；反過來，AI 影片會有東西突然消失、臉變掉，要一鏡一鏡挑。
- **主要為繁體中文設計。** 英文片沒測過。

## 發片之前

- 復古風是惡搞。片尾請註明「惡搞短片，不是官方廣告」，價格和條件要是真的，免得有人當真。
- 用了 AI 影片模型的鏡頭，文案裡寫一句是哪個模型做的，有些服務要求標示。
- 不要拿來冒充真的品牌、頻道或真人，也不要照抄別人的角色和分鏡。

## 授權

這個 repo 的程式和文件用 [Apache License 2.0](LICENSE)，可以改、可以商用。你做出來的片是你的。

執行時下載的東西有各自的授權，列在 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。**最需要注意的是 Remotion**（只有塗鴉 skill 用到）：個人、非營利組織和 3 人以下的公司免費，更大的公司要向 Remotion 買授權。

---

## English

Five [Claude Code](https://code.claude.com/docs) skills that make vertical (1080×1920) short videos from a one-line request, and one that speaks. Script, narration, pictures, music and checks are included.

- **`ink-explainer`**: a slow hand-drawn explainer. Trembling ink lines on beige paper, small characters, sticky notes, source footnotes, a quiet piano score. For articles, concepts, tools, history. Python 3.10+ and ffmpeg.
- **`manga-story-shorts`**: a short story told in manga-style pictures with subtitles instead of a narrator. Shots are drawn on your computer from 3D figures (free, needs Python **3.13**), **or** come from an AI video model such as Google Flow (Omni, Veo), Kling or Wan **with your own account and credits**; the skill writes the storyboard and prompts, checks the clips and cuts them.
- **`glow-figures`**: small glowing characters on a black stage act out an idea or an everyday moment. A reflecting floor, words that light up as they are spoken, character voices and an original score. Python 3.10+ and ffmpeg.
- **`retro-tv-shopping`**: a loud 1990s late-night TV-shopping parody for any subject. Gold 3D headlines, sunbursts, vinyl-toy props, disco music, VHS wear. Python **3.13** and ffmpeg; 3D is rendered by Blender's `bpy` package.
- **`doodle-comedy-shorts`**: deadpan narration over crude doodles, treating a tiny problem like a government agency. Python 3.10+, Node 20.19+ and ffmpeg; rendered with Remotion.
- **`qwen-voice`**: a more natural free voice for all of them. Qwen3-TTS on your own processor, every line checked by a speech recogniser and spoken again when misread.

```
/plugin marketplace add chaworld/animation-skills
/plugin install animation-skills@chaworld-animation
```

Then open Claude Code in an empty folder and ask, for example: *"Make a 45-second hand-drawn explainer about why clocks turn to the right"* or *"Turn these AI clips into a manga-style short with subtitles and music."* To run the scripts by hand, use the commands in the Chinese section above; they are the same in any language.

**Limits:** built for Traditional Chinese narration and headlines; English films are untested. Tested on Ubuntu 24.04 only, not on macOS or Windows. The free local voices have mainland-Chinese accents.

**Licence:** Apache 2.0 for this repo. Things it downloads keep their own licences, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Remotion is free for individuals, non-profits and companies of up to three people; larger companies need a company licence.
