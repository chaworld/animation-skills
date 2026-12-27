"""Where models and the font live. Shared with the other skills of this repo, so nothing is downloaded twice."""
import os

CACHE = os.path.expanduser(os.environ.get("ANIMATION_SKILLS_CACHE") or os.path.join("~", ".cache", "animation-skills"))
KOKORO = os.environ.get("KOKORO_DIR") or os.path.join(CACHE, "kokoro-int8-multi-lang-v1_1")
ASR = os.environ.get("ASR_DIR") or os.path.join(CACHE, "sherpa-onnx-paraformer-zh-small-2024-03-09")
FONTS = [
    os.path.join(CACHE, "NotoSansTC-Medium.ttf"),                       # downloaded by setup_env.sh (SIL OFL)
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/PingFang.ttc", "/System/Library/Fonts/STHeiti Medium.ttc",
    "C:/Windows/Fonts/msjh.ttc",
]


def font():
    """DOODLE_FONT, else the font setup downloaded, else a Traditional Chinese font of the system."""
    own = os.environ.get("DOODLE_FONT")
    if own:
        return own
    for f in FONTS:
        if os.path.exists(f):
            return f
    raise SystemExit("No Chinese font found: run scripts/setup_env.sh, or set DOODLE_FONT to a .ttf/.ttc with Traditional Chinese")
