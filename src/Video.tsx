import React from "react";
import {AbsoluteFill, Audio, Sequence, staticFile} from "remotion";
import {Scene} from "./Scene";
import type {Timeline} from "./types";

export const Main: React.FC<{timeline: Timeline}> = ({timeline}) => {
  let from = 0;

  return (
    <AbsoluteFill style={{backgroundColor: timeline.meta.background ?? "#fbfbf8"}}>
      {timeline.meta.music ? (
        <Audio src={staticFile(timeline.meta.music)} volume={0.08} loop />
      ) : null}

      {timeline.scenes.map((scene, i) => {
        const start = from;
        from += scene.durationInFrames;
        return (
          <Sequence key={i} from={start} durationInFrames={scene.durationInFrames}>
            <Scene
              scene={scene}
              accent={timeline.meta.accent}
              channel={timeline.meta.channel}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
