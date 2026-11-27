import React from 'react';
import {AbsoluteFill, Audio, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// Remotion renders inside a browser, so it cannot read files with Node's fs.
// render_edge.py passes the metadata in as props and copies voice.mp3 into public/.
export type ShortVideoEdgeProps = {
  title: string;
  hook: string;
  durationSec: number;
  hasVoice: boolean;
};

export const ShortVideoEdge: React.FC<ShortVideoEdgeProps> = ({title, hook, hasVoice}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  // Typewriter effect for hook (10 chars per second)
  const charsPerSecond = 10;
  const revealedChars = Math.min(
    hook.length,
    Math.floor((frame / fps) * charsPerSecond)
  );
  const visibleHook = hook.slice(0, revealedChars);

  // Fade-in timings
  const hookOpacity = interpolate(frame, [0, fps * 2], [0, 1], {extrapolateRight: 'clamp'});
  const titleOpacity = interpolate(frame, [fps * 2, fps * 4], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  // Underline animation for title (grow from 0 to full width)
  const underlineWidth = interpolate(
    frame,
    [fps * 2, fps * 3],
    [0, 100],
    {extrapolateRight: 'clamp'}
  );

  return (
    <AbsoluteFill style={{background: 'linear-gradient(135deg, #0B0F19, #1A2B3C)', color: '#F8FAFC', fontFamily: 'Montserrat, Arial, sans-serif'}}>
      {/* Hook with typewriter and fade */}
      <div
        style={{
          position: 'absolute',
          top: '30%',
          left: 60,
          right: 60,
          textAlign: 'center',
          fontSize: 110,
          fontWeight: 900,
          lineHeight: 1.1,
          opacity: hookOpacity,
        }}
      >
        {visibleHook}
      </div>

      {/* Title with fade and underline */}
      <div
        style={{
          position: 'absolute',
          bottom: '12%',
          left: 60,
          right: 60,
          textAlign: 'center',
          fontSize: 52,
          lineHeight: 1.25,
          opacity: titleOpacity,
          fontWeight: 700,
        }}
      >
        {title}
        <div
          style={{
            height: 4,
            backgroundColor: '#F8FAFC',
            width: `${underlineWidth}%`,
            margin: '8px auto 0',
          }}
        />
      </div>

      {hasVoice && <Audio src={staticFile('voice.mp3')} />}
    </AbsoluteFill>
  );
};