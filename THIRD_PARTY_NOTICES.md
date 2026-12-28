# 第三方元件 / Third-party components

這個 repo 只放自己的程式和文件。下面的東西都**沒有**收在 repo 裡，是安裝或執行時從原出處下載的，各自有自己的授權。

This repository contains only its own code and documents. Nothing below is included in it; each item is downloaded from its own source when you set up or run a skill, under its own licence.

## 會影響你怎麼用的 / Worth reading

| | |
|---|---|
| **Remotion**（塗鴉 skill） | 個人、非營利組織、3 人以下的公司免費；其他公司要買授權。Free for individuals, non-profits and companies of up to three people; others need a company licence. https://remotion.dev/license |
| **Blender `bpy`**（復古、漫畫風 skill） | GPL-3.0。使用 `bpy` 的腳本在 `skills/retro-tv-shopping/scripts/tvshop/blender/` 和 `skills/manga-story-shorts/scripts/mangafilm/`，它們的 Apache-2.0 授權和 GPLv3 相容。用 Blender 算出來的圖和影片不受 GPL 約束。Scripts that use `bpy` are in those folders; their Apache-2.0 licence is compatible with GPLv3. Pictures and films rendered with Blender are not covered by the GPL. https://www.blender.org/about/license/ |
| **Gemini API**（塗鴉 skill，選用 / optional） | 要自己的金鑰，依 Google 的條款和價格；台詞會傳給 Google。Needs your own key, under Google's terms and prices; the narration text is sent to Google. |
| **AI 影片服務**（漫畫風 skill，選用 / optional） | Google Flow、Kling 等服務不在這個 repo 裡，也不會被這個 repo 呼叫。用你自己的帳號，依各服務的條款、價格和標示規定。Google Flow, Kling and similar services are not part of this repo and are never called by it. You use them with your own account, under their terms, prices and labelling rules. |

## 模型和字型 / Models and fonts

| 元件 | 用途 | 授權 |
|---|---|---|
| Kokoro v1.1-zh (`kokoro-int8-multi-lang-v1_1`) | 旁白 narration | Apache-2.0；下載包裡的 eSpeak NG 資料是 GPL-3.0-or-later |
| Qwen3-TTS 0.6B / 1.7B CustomVoice（Qwen 配音 skill） | 旁白 narration | Apache-2.0，Alibaba Qwen team，https://github.com/QwenLM/Qwen3-TTS |
| Paraformer (`sherpa-onnx-paraformer-zh-small-2024-03-09`) | 核對台詞 speech check | FunASR model licence（模型出自 ModelScope / FunASR） |
| Noto Sans TC, Noto Serif TC, Chiron Hei HK, Chiron GoRound TC, Baloo 2, WDXL Lubrifont TC, LXGW WenKai TC, EB Garamond | 畫面上的字 on-screen text | SIL Open Font License 1.1，來自 Google Fonts |
| FluidR3 GM（選用 optional，自己安裝） | 配樂音色 music | MIT, © Frank Wen |

## 程式 / Software

| 元件 | 授權 |
|---|---|
| sherpa-onnx, opencc-python-reimplemented, requests, qwen-tts, transformers, huggingface_hub, OpenCV | Apache-2.0 |
| skia-python, numpy, scipy, soundfile, scikit-image, OpenEXR, PyTorch | BSD-3-Clause |
| pypinyin, mido, fonttools, pyclipper, pyworld, setuptools, React | MIT |
| numba | BSD-2-Clause |
| Pillow | MIT-CMU |
| TypeScript | Apache-2.0 |
| FluidSynth（選用 optional）, libsndfile（soundfile 內含 bundled） | LGPL-2.1-or-later |
| FFmpeg（自己安裝 installed by you） | LGPL-2.1-or-later 或 GPL，看你裝的版本 depending on the build |
| @sparticuz/chromium（只有 Remotion 下載不到瀏覽器時才用 fallback only） | MIT；Chromium 本身是 BSD-3-Clause 等 |

授權資訊於 2026 年 12 月整理；以各專案自己的授權檔為準。
Compiled in December 2026; each project's own licence file is what counts.
