import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { TikTokCaptions } from "./TikTokCaptions";
import { ManifestScene, ShortManifest } from "./types";

const SceneMedia: React.FC<{
  mediaPath: string;
  mediaType: "video" | "image";
  durationInFrames: number;
  style?: React.CSSProperties;
  muted?: boolean;
}> = ({ mediaPath, mediaType, durationInFrames, style, muted = true }) => {
  const frame = useCurrentFrame();
  if (mediaType === "image") {
    const kenBurnsScale = interpolate(frame, [0, Math.max(1, durationInFrames)], [1.0, 1.09], {
      extrapolateRight: "clamp",
    });
    return (
      <Img
        src={staticFile(mediaPath)}
        style={{
          width: "100%",
          height: "100%",
          objectFit: "cover",
          transform: `scale(${kenBurnsScale})`,
          ...style,
        }}
      />
    );
  }

  return (
    <OffthreadVideo
      src={staticFile(mediaPath)}
      muted={muted}
      style={{
        width: "100%",
        height: "100%",
        objectFit: "cover",
        ...style,
      }}
    />
  );
};

const SceneView: React.FC<{ scene: ManifestScene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Optional entrance transition
  let transitionScale = 1;
  let flashOpacity = 0;
  if (scene.transition === "zoom_punch") {
    const punch = spring({
      frame,
      fps,
      config: { damping: 14, stiffness: 180 },
      durationInFrames: 10,
    });
    transitionScale = interpolate(punch, [0, 1], [1.14, 1.0]);
  } else if (scene.transition === "flash") {
    flashOpacity = interpolate(frame, [0, 5], [0.85, 0], {
      extrapolateRight: "clamp",
    });
  }

  const badgeScale = spring({
    frame,
    fps,
    config: { damping: 12, stiffness: 200 },
    durationInFrames: 12,
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000", overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${transitionScale})` }}>
        {scene.layout === "vs_split" && scene.secondaryMediaPath ? (
          <div style={{ display: "flex", flexDirection: "column", width: "100%", height: "100%" }}>
            <div style={{ width: "100%", height: "50%", overflow: "hidden", position: "relative" }}>
              <SceneMedia
                mediaPath={scene.mediaPath}
                mediaType={scene.mediaType}
                durationInFrames={scene.durationInFrames}
                muted={scene.audioMode !== "clip_native"}
              />
            </div>
            <div
              style={{
                width: "100%",
                height: "8px",
                backgroundColor: "#FFFFFF",
                boxShadow: "0 0 24px rgba(255,255,255,0.9)",
                zIndex: 5,
              }}
            />
            <div style={{ width: "100%", height: "50%", overflow: "hidden", position: "relative" }}>
              <SceneMedia
                mediaPath={scene.secondaryMediaPath}
                mediaType={scene.secondaryMediaType ?? "video"}
                durationInFrames={scene.durationInFrames}
                muted
              />
            </div>
          </div>
        ) : (
          <SceneMedia
            mediaPath={scene.mediaPath}
            mediaType={scene.mediaType}
            durationInFrames={scene.durationInFrames}
            muted={scene.audioMode !== "clip_native"}
          />
        )}
      </AbsoluteFill>

      {scene.layout === "vs_split" && (
        <AbsoluteFill
          style={{
            justifyContent: "center",
            alignItems: "center",
            pointerEvents: "none",
            zIndex: 10,
          }}
        >
          <div
            style={{
              width: 150,
              height: 150,
              borderRadius: "50%",
              background: "linear-gradient(135deg, #FF2E63 0%, #FFB800 100%)",
              border: "8px solid #FFFFFF",
              boxShadow: "0 12px 32px rgba(0,0,0,0.65)",
              display: "flex",
              justifyContent: "center",
              alignItems: "center",
              fontFamily: "'Arial Black', 'Impact', sans-serif",
              fontSize: 64,
              fontWeight: 900,
              color: "#FFFFFF",
              transform: `scale(${badgeScale})`,
            }}
          >
            VS
          </div>
        </AbsoluteFill>
      )}

      {flashOpacity > 0 && (
        <AbsoluteFill
          style={{
            backgroundColor: "#FFFFFF",
            opacity: flashOpacity,
            pointerEvents: "none",
            zIndex: 20,
          }}
        />
      )}

      {scene.audioPath && (
        <Audio src={staticFile(scene.audioPath)} volume={1.0} />
      )}
      {scene.sfxPath && (
        <Audio src={staticFile(scene.sfxPath)} volume={0.65} />
      )}

      <TikTokCaptions
        tokens={scene.captions}
        highlightColor={scene.characterColor || "#39E508"}
      />
    </AbsoluteFill>
  );
};

export const ShortVideo: React.FC<{ manifest: ShortManifest }> = ({ manifest }) => {
  return (
    <AbsoluteFill style={{ backgroundColor: "#000000" }}>
      {manifest.musicPath && (
        <Audio
          src={staticFile(manifest.musicPath)}
          volume={manifest.musicVolume ?? 0.12}
          loop
        />
      )}
      {manifest.scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.startFrame}
          durationInFrames={scene.durationInFrames}
        >
          <SceneView scene={scene} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
