import React from 'react';
import {ArchiveShelf, BlenderClip, EndCard, KineticHeadline, Screenshot, StatsCounter, TrustPillars, VideoClip} from './scenes/core';
import {CaseInput, DraftReview, HearingDesk, NitiProgress, SearchDemo} from './scenes/hellowokil';

// Scene type name (used in scene_plan.json) -> component.
// Core scenes are product-agnostic; product UI scenes are namespaced by file.
export const SCENES: Record<string, React.FC<any>> = {
  KineticHeadline,
  Statement: (p: any) => React.createElement(KineticHeadline, {align: 'center', ...p}),
  StatsCounter,
  TrustPillars,
  EndCard,
  BlenderClip,
  Screenshot,
  VideoClip,
  ArchiveShelf,
  // Hello Wokil UI recreations
  SearchDemo,
  CaseInput,
  NitiProgress,
  DraftReview,
  HearingDesk,
};
