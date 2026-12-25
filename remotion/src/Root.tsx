import React from "react";
import { Composition } from "remotion";
import { ShortVideo } from "./ShortVideo";
import { ShortManifest } from "./types";

const DEFAULT_MANIFEST: ShortManifest = {
  title: "Placeholder Short",
  fps: 30,
  width: 1080,
  height: 1920,
  totalDurationInFrames: 90,
  musicVolume: 0.12,
  scenes: [],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ShortVideo"
      component={ShortVideo}
      durationInFrames={DEFAULT_MANIFEST.totalDurationInFrames}
      fps={DEFAULT_MANIFEST.fps}
      width={DEFAULT_MANIFEST.width}
      height={DEFAULT_MANIFEST.height}
      defaultProps={{ manifest: DEFAULT_MANIFEST }}
      calculateMetadata={({ props }) => {
        const m = props.manifest as ShortManifest;
        return {
          fps: m.fps || 30,
          width: m.width || 1080,
          height: m.height || 1920,
          durationInFrames: Math.max(1, m.totalDurationInFrames || 90),
        };
      }}
    />
  );
};
