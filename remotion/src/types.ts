export interface CaptionToken {
  text: string;
  startMs: number;
  endMs: number;
}

export interface ManifestScene {
  id: string;
  mediaPath: string; // relative to remotion/public
  mediaType: "video" | "image";
  secondaryMediaPath?: string;
  secondaryMediaType?: "video" | "image";
  layout: "fullscreen" | "vs_split";
  character: string;
  characterColor: string;
  audioPath?: string; // relative to remotion/public
  audioMode: "tts" | "clip_native";
  sfxPath?: string; // relative to remotion/public
  transition: "cut" | "zoom_punch" | "flash";
  durationInFrames: number;
  startFrame: number;
  startMs: number;
  endMs: number;
  captions: CaptionToken[];
}

export interface ShortManifest {
  title: string;
  fps: number;
  width: number;
  height: number;
  totalDurationInFrames: number;
  musicPath?: string; // relative to remotion/public
  musicVolume: number;
  scenes: ManifestScene[];
}
