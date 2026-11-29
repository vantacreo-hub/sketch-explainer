import React from "react";
import {loadFont} from "@remotion/google-fonts/Montserrat";
import type {Word} from "./types";

const {fontFamily} = loadFont("normal", {weights: ["800"], subsets: ["latin"]});

// Kelompokkan kata secara seimbang: maksimal 4 kata per baris,
// dengan jumlah kata per kelompok dibuat sama rata (tidak ada kata yatim di akhir).
const chunkWords = (words: Word[], max = 4): Word[][] => {
  const groups = Math.ceil(words.length / max);
  const out: Word[][] = [];
  let idx = 0;
  for (let g = 0; g < groups; g++) {
    const size = Math.ceil((words.length - idx) / (groups - g));
    out.push(words.slice(idx, idx + size));
    idx += size;
  }
  return out;
};

export const Subtitles: React.FC<{
  words: Word[];
  time: number; // detik sejak awal adegan
  accent: string;
}> = ({words, time, accent}) => {
  const groups = React.useMemo(() => chunkWords(words), [words]);
  if (groups.length === 0) return null;

  // Grup yang sedang tampil = grup terakhir yang kata pertamanya sudah dimulai.
  let groupIdx = 0;
  for (let i = 0; i < groups.length; i++) {
    if (groups[i][0].start <= time) groupIdx = i;
  }
  const group = groups[groupIdx];

  // Kata aktif = kata terakhir di grup yang sudah dimulai.
  let activeIdx = -1;
  group.forEach((w, i) => {
    if (w.start <= time) activeIdx = i;
  });

  return (
    <div
      style={{
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        alignItems: "center",
        fontFamily,
        fontWeight: 800,
        fontSize: 78,
        lineHeight: 1.15,
        textAlign: "center",
      }}
    >
      {group.map((w, i) => (
        <span
          key={`${groupIdx}-${i}`}
          style={{
            color: "#fff",
            margin: "4px 6px",
            padding: "2px 16px",
            borderRadius: 16,
            background: i === activeIdx ? accent : "transparent",
            WebkitTextStroke: "9px #111",
            paintOrder: "stroke fill",
          }}
        >
          {w.text}
        </span>
      ))}
    </div>
  );
};
