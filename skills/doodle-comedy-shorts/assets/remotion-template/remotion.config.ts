import { Config } from "@remotion/cli/config";
import fs from "fs";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setPixelFormat("yuv420p");
Config.setColorSpace("bt709");
Config.setChromiumOpenGlRenderer("swangle");
// new_project.sh writes .remotion-chrome when Remotion's own browser download is blocked.
let chrome = process.env.REMOTION_CHROME;
if (!chrome && fs.existsSync(".remotion-chrome")) chrome = fs.readFileSync(".remotion-chrome", "utf8").split("=")[1]?.trim();
if (chrome) Config.setBrowserExecutable(chrome);
