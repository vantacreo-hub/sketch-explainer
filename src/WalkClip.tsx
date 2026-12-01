import React from "react";
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export type WalkProps = {image: string; fg: string; bg: string};

// Klip jalan: latar bergeser pelan, karakter melangkah (naik-turun + goyang).
export const WalkClip: React.FC<WalkProps> = ({fg, bg}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = frame / fps;

  const pan = interpolate(frame, [0, durationInFrames], [70, -70]);
  const zoom = interpolate(frame, [0, durationInFrames], [1.0, 1.06]);
  const stride = 2 * Math.PI * 1.9 * t; // ~1.9 langkah per detik
  const bob = -Math.abs(Math.sin(stride)) * 16;
  const sway = Math.sin(stride) * 1.3;
  const squash = 1 + Math.abs(Math.sin(stride)) * 0.012;

  const W = 1080;
  const H = 1350;
  const common = {position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover"} as const;

  return (
    <AbsoluteFill style={{background: "#111"}}>
      <Img src={staticFile(bg)} style={{...common, filter: "blur(40px) brightness(0.55)", transform: "scale(1.4)"}} />
      <div
        style={{
          position: "absolute",
          top: (1920 - H) / 2,
          left: 0,
          width: W,
          height: H,
          overflow: "hidden",
        }}
      >
        <Img
          src={staticFile(bg)}
          style={{...common, transform: `translateX(${pan}px) scale(${1.25 * zoom})`}}
        />
        <Img
          src={staticFile(fg)}
          style={{
            ...common,
            transformOrigin: "50% 80%",
            transform: `scale(${1.25 * zoom}) translateY(${bob}px) rotate(${sway}deg) scaleY(${squash})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
