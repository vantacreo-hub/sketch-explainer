export type Word = {text: string; start: number; end: number};

export type SceneData = {
  text: string;
  clip?: string | null; // klip gerak AI, mis. "clips/01.mp4"
  clipSeconds?: number | null;
  fg?: string | null;
  bg?: string | null;
  image: string; // path relatif terhadap /public, mis. "scenes/01.png"
  audio: string; // path relatif terhadap /public, mis. "audio/01.mp3"
  durationInFrames: number;
  words: Word[]; // detik, relatif terhadap awal adegan
};

export type Timeline = {
  fps: number;
  meta: {channel: string; accent: string; music?: string; musicVolume?: number; background?: string; seamless?: boolean; animate?: boolean};
  scenes: SceneData[];
};
