# 動畫短片 skill：用 Claude Code 做 Reels、Shorts 直式短片

想做 IG Reels、YouTube Shorts 或 TikTok 短片，但不會剪片、不會畫動畫？裝上這組 Claude Code skill，說一句話，它就幫你寫劇本、配音、畫動畫、放上畫面文字，做完再檢查，輸出 1080×1920 的 MP4。除了 Claude Code 本身，不需要其他付費服務或金鑰。

Claude Code skills that turn a one-line idea into an animated vertical video for Instagram Reels, YouTube Shorts or TikTok: script, voice-over, animation, on-screen text and checks, exported as a 1080×1920 MP4. Beyond Claude Code itself, no paid service or API key is needed. Narration is in Traditional Chinese (Mandarin). [Read more in English](#english)

| 黑底發光小人 `glow-figures` | 復古電視購物風 `retro-tv-shopping` | 手繪塗鴉搞笑 `doodle-comedy-shorts` |
|---|---|---|
| ![黑底發光小人範例](docs/glow-figures.gif) | ![復古電視購物風範例](docs/retro-tv-shopping.gif) | ![手繪塗鴉範例](docs/doodle-comedy-shorts.gif) |
| 黑色舞台、會發光的小角色、地板倒影，大字跟著聲音一個一個亮起來。適合把一個觀念或一件小事演成故事。 | 主持人大喊、金色立體大字、放射光、跑馬燈、錄影帶雜訊。把任何東西當成深夜購物台的商品來賣。 | 一本正經的旁白，把一件小事當成公司或政府機關在處理。歪歪的線、純色塊、推鏡頭。 |
| 15–75 秒。有旁白、角色對話、配樂、音效。 | 20–70 秒。有旁白、配樂、音效。 | 15 秒到 3 分鐘。有旁白和字幕，沒有配樂。 |

三支預覽都是用這個 repo 從頭做的。

## 需要什麼

- [Claude Code](https://code.claude.com/docs)，讓它照 skill 做；自己下指令也可以。
- 硬碟空間：發光小人約 0.8 GB，復古風約 2 GB，塗鴉約 1.5 GB。第一次要連網下載套件和語音模型，不需要顯示卡。
- 每支 skill 各自的工具：

| | 黑底發光小人 | 復古電視購物風 | 手繪塗鴉搞笑 |
|---|---|---|---|
| Python | 3.10 以上 | 一定要 **3.13** | 3.10 以上 |
| Node.js | 不用 | 不用 | 20.19 以上、22.13 以上或 24 以上 |
| 其他 | ffmpeg | ffmpeg | ffmpeg、curl、tar |
| 金鑰 | 不用 | 不用 | 不用；想要更自然的聲音，可以放自己的 Gemini 金鑰（要付費） |

**只在 Linux（Ubuntu 24.04）實際跑過。** 發光小人和復古風在 macOS（復古風要 Apple 晶片）和 Windows 上套件都有，但沒測過。塗鴉的安裝腳本是 bash，macOS 應該能跑，Windows 請用 WSL，這兩個也沒測過。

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

> 做一支 30 秒的黑底發光小人短片，講「備份要真的還原過一次才算數」。

> 做一支 30 秒的復古電視購物風短片，賣「出門記得帶傘」。

> 做一支 15 秒的塗鴉搞笑短片，講我為了省洗碗發明的方法。

第一次 Claude 會先裝需要的套件（時間看網速，每支 skill 分開裝，用到哪支裝哪支）。之後它會寫劇本、配音、畫圖，做完逐格檢查，再把 MP4 給你。

劇本先看過再讓它往下做，好不好看幾乎都在這一步決定。

### 自己下指令

黑底發光小人：一支片就是一個 `film.json`，誰在第幾個字做什麼動作都寫在裡面。

```bash
git clone https://github.com/chaworld/animation-skills
S=$PWD/animation-skills/skills/glow-figures

python3 -m venv glow && . glow/bin/activate
pip install -r $S/scripts/requirements.txt
python $S/scripts/make.py setup            # 下載語音模型，只要一次
python $S/scripts/make.py new my-film      # 複製一份範例
# 改 my-film/film.json
python $S/scripts/make.py stills my-film   # 先看靜態畫面
python $S/scripts/make.py all my-film      # 成品在 my-film/out/final.mp4
```

復古電視購物風：也是一個 `film.json`，指令一樣，只是多了 3D 的字和道具，Python 要用 3.13。

```bash
S=$PWD/animation-skills/skills/retro-tv-shopping

python3.13 -m venv tv && . tv/bin/activate
pip install -r $S/scripts/requirements.txt
python $S/scripts/make.py setup            # 下載語音模型，只要一次
python $S/scripts/make.py new my-film      # 複製一份範例
# 改 my-film/film.json
python $S/scripts/make.py stills my-film   # 先看靜態畫面，不用等 3D
python $S/scripts/make.py all my-film      # 成品在 my-film/out/final.mp4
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

怎麼寫 `film.json`、`shots.py`，每支 skill 的 `references/` 裡有完整說明。那些文件是英文的，因為主要是給 Claude 讀。

## 費用

- 三支 skill 預設都用免費的本機語音 Kokoro，不用金鑰，文字也不會傳出去。用 Claude Code 本身的費用另計。
- 塗鴉 skill 可以改用 Gemini 配音。2026 年 12 月實測，一支 3 分鐘的片約 0.035 美元；依 Google 公布的價格，2027 年起約 0.07 美元。用之前先看[最新價格](https://aistudio.google.com/docs/pricing)。
- 金鑰放在自己的 `.env`，不要貼進對話，也不要放進 repo。這個 repo 的 `.gitignore` 已經排除 `.env`。

## 做不到的事

- **聲音要自己聽。** 檢查程式會量音量、用語音辨識核對每句台詞，但聽不出語氣好不好。
- **本機語音不是台灣腔。** Kokoro 偏中國口音，情緒也比較平。
- **算圖要等。** 4 核心的電腦上，30 秒的發光小人約 3 到 4 分鐘；30 秒的復古風第一次約 6 到 10 分鐘，之後只重算改過的部分。
- **主要為繁體中文設計。** 復古風的大字最適合 2 到 4 個中文字，英文片沒測過。

## 發片之前

- 復古風是惡搞。片尾請註明「惡搞短片，不是官方廣告」，價格和條件要是真的，免得有人當真。
- 不要拿來冒充真的品牌、頻道或真人，也不要照抄別人的角色和分鏡。

## 授權

這個 repo 的程式和文件用 [Apache License 2.0](LICENSE)，可以改、可以商用。你做出來的片是你的。

執行時下載的東西有各自的授權，列在 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。**最需要注意的是 Remotion**（只有塗鴉 skill 用到）：個人、非營利組織和 3 人以下的公司免費，更大的公司要向 Remotion 買授權。

---

## English

Three [Claude Code](https://code.claude.com/docs) skills that make vertical (1080×1920) short videos from a one-line request, with script, narration, pictures and checks. Beyond Claude Code itself, no paid service is required.

- **`glow-figures`**: small glowing characters on a black stage act out an idea or an everyday moment. Mesh-textured bodies, a reflecting floor, words that light up as they are spoken, motion blur, character voices and an original score. Python 3.10+ and ffmpeg only, no 3D program and no browser.
- **`retro-tv-shopping`**: a loud 1990s late-night TV-shopping parody for any subject. Gold 3D headlines, sunbursts, vinyl-toy props, disco music, VHS wear. Python only (needs Python **3.13** and ffmpeg); 3D is rendered by Blender's `bpy` package.
- **`doodle-comedy-shorts`**: deadpan narration over crude doodles, treating a tiny problem like a government agency. Python 3.10+, Node 20.19+ and ffmpeg; rendered with Remotion.

```
/plugin marketplace add chaworld/animation-skills
/plugin install animation-skills@chaworld-animation
```

Then open Claude Code in an empty folder and ask, for example: *"Make a 30-second short with glowing figures about why a backup only counts once you have restored it"* or *"Make a 30-second retro TV-shopping short that sells remembering your umbrella."* To run the scripts by hand, use the commands in the Chinese section above; they are the same in any language.

**Limits:** built for Traditional Chinese narration and headlines; English films are untested. Tested on Ubuntu 24.04 only, not on macOS or Windows. The free local voice (Kokoro) has a mainland-Chinese accent; the doodle skill can use Gemini TTS with your own paid key instead.

**Licence:** Apache 2.0 for this repo. Things it downloads keep their own licences, see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Remotion is free for individuals, non-profits and companies of up to three people; larger companies need a company licence.
