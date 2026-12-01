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
import type {SceneData} from "./types";

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Scene: React.FC<{
  scene: SceneData;
  accent: string;
  channel: string;
  background?: string;
  seamless?: boolean;
}> = ({scene, accent, channel, background, seamless}) => {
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

  return (
    <AbsoluteFill>
      <Audio src={staticFile(scene.audio)} />

      {/* Area ilustrasi */}
      <div
        style={{
          position: "absolute",
          top: 150,
          left: 0,
          width: 1080,
          height: 1150,
          overflow: "hidden",
          clipPath: `inset(0 ${(1 - wipe) * 100}% 0 0${seamless ? "" : " round 40px"})`,
          ...(seamless
            ? {
                background: background ?? "#26221f",
                WebkitMaskImage:
                  "linear-gradient(to right, transparent 0, #000 8%, #000 92%, transparent 100%), linear-gradient(to bottom, transparent 0, #000 8%, #000 92%, transparent 100%)",
                WebkitMaskComposite: "source-in",
                maskComposite: "intersect",
              }
            : {}),
        }}
      >
        <Img
          src={staticFile(scene.image)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "contain",
            transform: `scale(${zoom})`,
            filter: `grayscale(${1 - color})`,
            mixBlendMode: seamless ? "lighten" : "normal",
          }}
        />
      </div>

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
