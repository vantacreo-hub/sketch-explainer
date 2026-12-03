import React from "react";
import {AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig} from "remotion";
import {Scene} from "./Scene";
import type {Timeline} from "./types";

export const Main: React.FC<{timeline: Timeline}> = ({timeline}) => {
  const {fps, durationInFrames} = useVideoConfig();
  const musicVolume = timeline.meta.musicVolume ?? 0.18;
  let from = 0;

  return (
    <AbsoluteFill style={{backgroundColor: timeline.meta.background ?? "#fbfbf8"}}>
      {timeline.meta.music ? (
        <Audio
          src={staticFile(timeline.meta.music)}
          loop
          volume={(f) =>
            // fade in 1 dtk, fade out 1,5 dtk di akhir video
            Math.max(
              0,
              musicVolume *
                Math.min(1, f / fps, (durationInFrames - f) / (fps * 1.5))
            )
          }
        />
      ) : null}

      {timeline.scenes.map((scene, i) => {
        const start = from;
        from += scene.durationInFrames;
        return (
          <Sequence key={i} from={start} durationInFrames={scene.durationInFrames}>
            <Scene
              index={i}
              parallax={timeline.meta.parallax}
              scene={scene}
              accent={timeline.meta.accent}
              channel={timeline.meta.channel}
              background={timeline.meta.background}
              seamless={timeline.meta.seamless}
              animate={timeline.meta.animate}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
