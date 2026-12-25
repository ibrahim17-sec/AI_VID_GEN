import { makeTransform, scale, translateY } from "@remotion/animation-utils";
import { TikTokPage } from "@remotion/captions";
import { fitText } from "@remotion/layout-utils";
import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CaptionToken } from "./types";

const FONT_FAMILY = "'Montserrat', 'Arial Black', 'Impact', sans-serif";
const DESIRED_FONT_SIZE = 92;
const WORDS_PER_PAGE = 4;

/** Group flat word-level tokens into compact TikTok-style pages. */
export function buildCaptionPages(tokens: CaptionToken[]): TikTokPage[] {
  const pages: TikTokPage[] = [];
  for (let i = 0; i < tokens.length; i += WORDS_PER_PAGE) {
    const chunk = tokens.slice(i, i + WORDS_PER_PAGE);
    if (chunk.length === 0) continue;
    const startMs = chunk[0].startMs;
    const pageTokens = chunk.map((t, idx) => ({
      text: idx === 0 ? t.text : ` ${t.text}`,
      fromMs: t.startMs,
      toMs: t.endMs,
    }));
    pages.push({
      text: pageTokens.map((t) => t.text).join(""),
      startMs,
      durationMs: Math.max(200, chunk[chunk.length - 1].endMs - startMs),
      tokens: pageTokens,
    });
  }
  return pages;
}

export const TikTokCaptions: React.FC<{
  tokens: CaptionToken[];
  highlightColor?: string;
}> = ({ tokens, highlightColor = "#39E508" }) => {
  const frame = useCurrentFrame();
  const { width, fps } = useVideoConfig();
  const currentMs = (frame / fps) * 1000;

  const pages = React.useMemo(() => buildCaptionPages(tokens), [tokens]);
  const activePage = pages.find(
    (p) => currentMs >= p.startMs && currentMs < p.startMs + p.durationMs + 150
  );

  if (!activePage) {
    return null;
  }

  const pageFrame = Math.max(0, Math.round(((currentMs - activePage.startMs) / 1000) * fps));
  const enterProgress = spring({
    frame: pageFrame,
    fps,
    config: { damping: 200 },
    durationInFrames: 5,
  });

  const fitted = fitText({
    fontFamily: FONT_FAMILY,
    text: activePage.text.toUpperCase(),
    withinWidth: width * 0.88,
  });
  const fontSize = Math.min(DESIRED_FONT_SIZE, fitted.fontSize);

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: 340,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          fontFamily: FONT_FAMILY,
          fontWeight: 900,
          fontSize,
          lineHeight: 1.15,
          textAlign: "center",
          textTransform: "uppercase",
          color: "#FFFFFF",
          WebkitTextStroke: "16px #000000",
          paintOrder: "stroke fill",
          textShadow: "0 8px 24px rgba(0,0,0,0.65)",
          transform: makeTransform([
            scale(interpolate(enterProgress, [0, 1], [0.82, 1])),
            translateY(interpolate(enterProgress, [0, 1], [36, 0])),
          ]),
          maxWidth: width * 0.9,
        }}
      >
        {activePage.tokens.map((tok, idx) => {
          const isActive = currentMs >= tok.fromMs && currentMs < tok.toMs + 40;
          return (
            <span
              key={`${tok.fromMs}-${idx}`}
              style={{
                display: "inline",
                whiteSpace: "pre",
                color: isActive ? highlightColor : "#FFFFFF",
              }}
            >
              {tok.text}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
