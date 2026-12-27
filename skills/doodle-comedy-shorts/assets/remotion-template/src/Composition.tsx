// Generic doodle renderer: reads src/timeline.json (from timeline.py) and src/shots.json (from build_shots.py).
// Stage is 360x640 logical, scaled x3 with pixelated images so punch-ins keep the jagged pixel edge.
import React from "react";
import { AbsoluteFill, Audio, Composition, Img, Sequence, interpolate, staticFile, useCurrentFrame, Easing } from "remotion";
import timeline from "./timeline.json";
import shotsRaw from "./shots.json";

type Lay = { n: string | string[]; from?: number; to?: number; pop?: boolean; every?: number; x?: number; y?: number; ox?: number; oy?: number;
  move?: { f0: number; f1: number; x0: number; y0: number; x1: number; y1: number } };
type Key = { f: number; s: number; x: number; y: number; snap?: boolean };
type Shot = { shot: string; from: number; to: number; layers: Lay[]; cam: Key[] };
const SHOTS = shotsRaw as unknown as Shot[];
const L = timeline.lines;
const TOTAL = timeline.totalF;
const img = (n: string) => staticFile(`img/${n}.png`);

const LayerView: React.FC<{ l: Lay }> = ({ l }) => {
  const f = useCurrentFrame();
  if (l.from !== undefined && f < l.from) return null;
  if (l.to !== undefined && f >= l.to) return null;
  const name = Array.isArray(l.n) ? l.n[Math.floor(f / (l.every ?? 4)) % l.n.length] : l.n;
  let sc = 1;
  if (l.pop && l.from !== undefined) { const k = f - l.from; sc = k === 0 ? 0.4 : k === 1 ? 1.18 : k === 2 ? 0.95 : 1; }
  let x = l.x ?? 0, y = l.y ?? 0;
  if (l.move) {
    const t = interpolate(f, [l.move.f0, l.move.f1], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.inOut(Easing.quad) });
    x += l.move.x0 + (l.move.x1 - l.move.x0) * t; y += l.move.y0 + (l.move.y1 - l.move.y0) * t;
  }
  return <Img src={img(name)} style={{ position: "absolute", left: 0, top: 0, width: 360, height: 640, imageRendering: "pixelated",
    transform: `translate(${x}px,${y}px) scale(${sc})`, transformOrigin: `${l.ox ?? 180}px ${l.oy ?? 320}px` }} />;
};
const cam = (ks: Key[], f: number) => {
  if (f <= ks[0].f) return ks[0];
  for (let i = 0; i < ks.length - 1; i++) {
    const a = ks[i], b = ks[i + 1];
    if (f >= a.f && f < b.f) {
      const span = b.f - a.f;
      const t = b.snap ? Math.min(1, (f - a.f) / Math.min(3, span)) : interpolate(f, [a.f, b.f], [0, 1], { easing: Easing.inOut(Easing.quad) });
      return { f, s: a.s + (b.s - a.s) * t, x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t };
    }
  }
  return ks[ks.length - 1];
};
const subRange = (i: number) => [L[i].startF, i === L.length - 1 ? TOTAL : L[i + 1].startF] as const;

export const Doodle: React.FC = () => {
  const f = useCurrentFrame();
  const sh = SHOTS.find((s) => f >= s.from && f < s.to) ?? SHOTS[SHOTS.length - 1];
  const c = cam(sh.cam, f);
  const li = L.findIndex((_, i) => { const [a, z] = subRange(i); return f >= a && f < z; });
  return (
    <AbsoluteFill style={{ backgroundColor: "white" }}>
      <div style={{ position: "absolute", width: 360, height: 640, transform: "scale(3)", transformOrigin: "0 0", overflow: "hidden" }}>
        <div style={{ position: "absolute", width: 360, height: 640, transformOrigin: "0 0", transform: `translate(180px,320px) scale(${c.s}) translate(${-c.x}px,${-c.y}px)` }}>
          {sh.layers.map((l, k) => <LayerView key={`${sh.from}-${k}`} l={l} />)}
        </div>
        {li >= 0 ? <Img src={img(`sub${li}`)} style={{ position: "absolute", left: 0, top: 533, width: 360, height: 53 }} /> : null}
      </div>
      {L.map((l) => (
        <Sequence key={`a${l.i}`} from={l.startF} layout="none"><Audio src={staticFile(l.audio)} /></Sequence>
      ))}
    </AbsoluteFill>
  );
};
export const MyComposition = () => <Composition id="Doodle" component={Doodle} durationInFrames={TOTAL} fps={timeline.fps} width={1080} height={1920} />;
