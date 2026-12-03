export type Word = {text: string; start: number; end: number};

export type LedgerRow = {
  label: string;
  from: number;
  to: number;
  at?: number; // indeks kata yang memicu animasi angka (default 0)
  tone?: "gain" | "loss" | "neutral";
};

export type SceneData = {
  ledger?: LedgerRow[];
  text: string;
  fg?: string | null;
  mid?: string | null;
  far?: string | null;
  bg?: string | null;
  image: string; // path relatif terhadap /public, mis. "scenes/01.png"
  audio: string; // path relatif terhadap /public, mis. "audio/01.mp3"
  durationInFrames: number;
  words: Word[]; // detik, relatif terhadap awal adegan
};

export type Timeline = {
  fps: number;
  meta: {channel: string; accent: string; music?: string; musicVolume?: number; background?: string; seamless?: boolean; animate?: boolean; parallax?: boolean};
  scenes: SceneData[];
};
