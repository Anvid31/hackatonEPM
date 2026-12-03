import React from "react";
import { Composition } from "remotion";
import { FPS, Pitch, TOTAL } from "./Pitch";

export const RemotionRoot: React.FC = () => (
  <Composition id="Pitch" component={Pitch} durationInFrames={TOTAL} fps={FPS} width={1920} height={1080} />
);
