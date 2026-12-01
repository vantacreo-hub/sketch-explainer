import React from "react";
import {Composition} from "remotion";
import {Main} from "./Video";
import timelineJson from "./timeline.json";
import type {Timeline} from "./types";
import {WalkClip} from "./WalkClip";
import clipJson from "../clip.json";

const timeline = timelineJson as unknown as Timeline;

export const Root: React.FC = () => {
  const total = Math.max(
    1,
    timeline.scenes.reduce((sum, s) => sum + s.durationInFrames, 0)
  );

  return (
    <>
    <Composition
      id="Walk"
      component={WalkClip}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={Math.round(30 * ((clipJson.meta as {seconds?: number}).seconds ?? 8))}
      defaultProps={{
        image: clipJson.scenes[0].image,
        fg: clipJson.scenes[0].image.replace(".png", "_fg.png"),
        bg: clipJson.scenes[0].image.replace(".png", "_bg.png"),
      }}
    />
    <Composition
      id="Main"
      component={Main}
      width={1080}
      height={1920}
      fps={timeline.fps}
      durationInFrames={total}
      defaultProps={{timeline}}
    />
    </>
  );
};
