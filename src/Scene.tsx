import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {Subtitles} from "./Subtitles";
import type {LedgerRow, SceneData} from "./types";

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;


const TONES = {gain: "#f59e0b", loss: "#f87171", neutral: "#e7e0d6"} as const;

const Ledger: React.FC<{rows: LedgerRow[]; words: SceneData["words"]; t: number; accent: string}> = ({
  rows,
  words,
  t,
  accent,
}) => (
  <div
    style={{
      position: "absolute",
      top: 175,
      left: 90,
      right: 90,
      display: "flex",
      flexDirection: "column",
      gap: 14,
      fontFamily: "'Helvetica Neue', Arial, sans-serif",
    }}
  >
    {rows.map((r, i) => {
      const wi = Math.min(r.at ?? 0, Math.max(words.length - 1, 0));
      const start = r.from === r.to ? 0 : words[wi]?.start ?? 0;
      const k = Math.min(1, Math.max(0, (t - start) / 0.9));
      const eased = 1 - Math.pow(1 - k, 3);
      const value = Math.round(r.from + (r.to - r.from) * eased);
      const color = r.tone === "gain" ? accent : TONES[r.tone ?? "neutral"];
      const appear = Math.min(1, Math.max(0, (t - Math.max(0, start - 0.15) - i * 0.0) / 0.25));
      const pop = k > 0 && k < 1 ? 1 + 0.06 * Math.sin(Math.PI * k) : 1;
      return (
        <div
          key={r.label}
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            padding: "12px 30px",
            borderRadius: 22,
            background: "rgba(0,0,0,0.38)",
            border: `3px solid ${color}`,
            opacity: appear,
            transform: `translateY(${(1 - appear) * -18}px) scale(${pop})`,
          }}
        >
          <span style={{color: "#cfc7bb", fontWeight: 700, fontSize: 38, letterSpacing: 4}}>{r.label}</span>
          <span style={{color, fontWeight: 800, fontSize: 64}}>${value.toLocaleString("en-US")}</span>
        </div>
      );
    })}
  </div>
);


// Debu/serpihan melayang: lapis jauh kecil dan pelan, lapis dekat besar, buram, dan lebih cepat.
const motes = (t: number, camX: number, depth: "far" | "near", color: string) => {
  const n = depth === "far" ? 14 : 7;
  const f = depth === "far" ? 0.3 : 1.5;
  const out: React.ReactNode[] = [];
  for (let i = 0; i < n; i++) {
    const r1 = ((i * 7919 + (depth === "far" ? 11 : 53)) % 1000) / 1000;
    const r2 = ((i * 104729 + 17) % 1000) / 1000;
    const r3 = ((i * 15485863 + 5) % 1000) / 1000;
    const size = depth === "far" ? 5 + r3 * 6 : 22 + r3 * 26;
    const x = (((r1 * 1300 + t * (6 + 10 * r2) * f - camX * f * 0.8) % 1300) + 1300) % 1300 - 110;
    const y = (((r2 * 1000 - t * (10 + 16 * r3) * f) % 1000) + 1000) % 1000;
    out.push(
      <div
        key={`${depth}${i}`}
        style={{
          position: "absolute",
          left: x,
          top: y,
          width: size,
          height: size,
          borderRadius: "50%",
          background: color,
          opacity: depth === "far" ? 0.28 : 0.2,
          filter: depth === "far" ? "none" : "blur(7px)",
        }}
      />
    );
  }
  return out;
};

export const Scene: React.FC<{
  scene: SceneData;
  accent: string;
  channel: string;
  background?: string;
  seamless?: boolean;
  animate?: boolean;
  parallax?: boolean;
  index?: number;
}> = ({scene, accent, channel, background, seamless, animate, parallax, index = 0}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  // 1) Gambar "tersapu" muncul dari kiri ke kanan (kesan digambar).
  const wipe = interpolate(frame, [0, fps * 1.4], [0, 1], {
    ...clamp,
    easing: Easing.out(Easing.cubic),
  });

  // 2) Setelah itu warna masuk pelan-pelan: abu-abu -> berwarna.
  const color = interpolate(frame, [fps * 0.7, fps * 2.4], [0, 1], clamp);

  // 3) Zoom sangat pelan sepanjang adegan.
  const zoom = interpolate(frame, [0, durationInFrames], [1, 1.07], clamp);

  // 4) Gerak karakter: napas, goyang, dan lompat kecil mengikuti kata yang diucapkan.
  const t = frame / fps;
  let pulse = 0;
  for (const w of scene.words) {
    const d = t - w.start;
    if (d >= 0 && d < 0.2) pulse = Math.max(pulse, Math.sin((Math.PI * d) / 0.2));
  }
  const breathe = 1 + 0.014 * Math.sin((2 * Math.PI * t) / 2.3);
  const sway = 1.8 * Math.sin((2 * Math.PI * t) / 3.4);
  const hop = -16 * pulse;
  const hasLayers = animate && scene.fg && scene.bg;
  const imgStyle = {width: "100%", height: "100%", objectFit: "contain"} as const;

  // Kamera parallax: tiap adegan memakai gerakan berbeda; lapisan dekat bergeser lebih jauh daripada lapisan jauh.
  const par = Boolean(parallax && scene.fg);
  const p01 = frame / Math.max(1, durationInFrames);
  const ez = Easing.inOut(Easing.quad)(p01);
  let camX = 0;
  let camY = 0;
  let dolly = 0;
  const pat = index % 4;
  if (pat === 0) dolly = 0.12 * ez; // dorong masuk
  else if (pat === 1) { camX = -80 + 160 * ez; dolly = 0.04; } // geser ke kanan
  else if (pat === 2) { camX = 80 - 160 * ez; camY = 24 - 48 * ez; dolly = 0.05 * ez; } // geser ke kiri
  else { dolly = 0.12 * (1 - ez); camY = -34 * ez; } // tarik mundur
  const layerStyle = (f: number, base: number) =>
    ({
      position: "absolute",
      inset: 0,
      transformOrigin: "50% 60%",
      transform: `translate(${-camX * f}px, ${-camY * f}px) scale(${base * (1 + dolly * (0.3 + 0.9 * f))})`,
    }) as React.CSSProperties;

  return (
    <AbsoluteFill>
      <Audio src={staticFile(scene.audio)} />

      {/* Area ilustrasi */}
      <div
        style={{
          position: "absolute",
          top: scene.ledger?.length ? 480 : 150,
          left: 0,
          width: 1080,
          height: scene.ledger?.length ? 820 : 1150,
          overflow: "hidden",
          clipPath: `inset(0 ${(1 - wipe) * 100}% 0 0${seamless ? "" : " round 40px"})`,
          ...(seamless
            ? {
                background: background ?? "#26221f",
                WebkitMaskImage:
                  "linear-gradient(to right, transparent 0, #000 14%, #000 86%, transparent 100%), linear-gradient(to bottom, transparent 0, #000 12%, #000 94%, transparent 100%)",
                WebkitMaskComposite: "source-in",
                maskComposite: "intersect",
              }
            : {}),
        }}
      >
        {par ? (
          <>
            <div style={layerStyle(0.25, 1.08)}>
              <Img
                src={staticFile(scene.far ?? scene.bg!)}
                style={{...imgStyle, filter: `grayscale(${1 - color})`, mixBlendMode: seamless ? "lighten" : "normal"}}
              />
            </div>
            <div style={{position: "absolute", inset: 0}}>{motes(t, camX, "far", "#f5d9a8")}</div>
            {scene.mid ? (
              <div style={layerStyle(0.6, 1.04)}>
                <Img src={staticFile(scene.mid)} style={{...imgStyle, filter: `grayscale(${1 - color})`}} />
              </div>
            ) : null}
            <div style={layerStyle(1.0, 1.0)}>
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  transformOrigin: "50% 85%",
                  transform: `translateY(${hop}px) rotate(${sway}deg) scale(${breathe}, ${1 + (breathe - 1) * 1.6})`,
                  filter: `grayscale(${1 - color})`,
                }}
              >
                <Img src={staticFile(scene.fg!)} style={imgStyle} />
              </div>
            </div>
            <div style={{position: "absolute", inset: 0}}>{motes(t, camX, "near", "#f59e0b")}</div>
          </>
        ) : (
          <>
        <Img
          src={staticFile(hasLayers ? scene.bg! : scene.image)}
          style={{
            ...imgStyle,
            transform: `scale(${zoom})`,
            filter: `grayscale(${1 - color})`,
            mixBlendMode: seamless ? "lighten" : "normal",
          }}
        />
        {hasLayers ? (
          <div
            style={{
              position: "absolute",
              inset: 0,
              transformOrigin: "50% 85%",
              transform: `scale(${zoom}) translateY(${hop}px) rotate(${sway}deg) scale(${breathe}, ${1 + (breathe - 1) * 1.6})`,
              filter: `grayscale(${1 - color})`,
            }}
          >
            <Img src={staticFile(scene.fg!)} style={imgStyle} />
          </div>
        ) : null}
          </>
        )}
      </div>

      {scene.ledger?.length ? (
        <Ledger rows={scene.ledger} words={scene.words} t={t} accent={accent} />
      ) : null}

      {/* Subtitle kata menyala */}
      <div
        style={{
          position: "absolute",
          top: 1380,
          left: 60,
          right: 60,
          height: 330,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Subtitles words={scene.words} time={frame / fps} accent={accent} />
      </div>

      {/* Label channel (disembunyikan bila kosong) */}
      {channel.trim() ? (
        <div
          style={{
            position: "absolute",
            bottom: 110,
            width: "100%",
            display: "flex",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              background: "#111",
              color: "#fff",
              fontFamily: "sans-serif",
              fontWeight: 700,
              fontSize: 30,
              padding: "8px 26px",
              borderRadius: 999,
            }}
          >
            {channel}
          </div>
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
