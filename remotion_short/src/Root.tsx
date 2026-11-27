import React from 'react';
import {Composition} from 'remotion';
import {ShortVideoEdge, ShortVideoEdgeProps} from './ShortVideoEdge';

const FPS = 30;

export const RemotionRoot: React.FC = () => (
  <Composition
    id="ShortVideoEdge"
    component={ShortVideoEdge}
    width={1080}
    height={1920}
    fps={FPS}
    durationInFrames={FPS * 30}
    defaultProps={{title: 'Title', hook: 'Hook', durationSec: 30, hasVoice: false} as ShortVideoEdgeProps}
    // Length follows the narration passed in by render_edge.py
    calculateMetadata={({props}) => ({durationInFrames: Math.max(1, Math.ceil(props.durationSec * FPS))})}
  />
);
