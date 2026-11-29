import React from "react";
import {Composition} from "remotion";
import {Main} from "./Video";
import timelineJson from "./timeline.json";
import type {Timeline} from "./types";

const timeline = timelineJson as unknown as Timeline;

export const Root: React.FC = () => {
  const total = Math.max(
    1,
    timeline.scenes.reduce((sum, s) => sum + s.durationInFrames, 0)
  );

  return (
    <Composition
      id="Main"
      component={Main}
      width={1080}
      height={1920}
      fps={timeline.fps}
      durationInFrames={total}
      defaultProps={{timeline}}
    />
  );
};
