import { countryName } from "@/lib/format";

// Schematic locations on the two simplified map outlines.
const locations: Record<string, [number, number]> = {
  MX: [101, 131], GT: [128, 144], DO: [207, 132],
  AR: [78, 131], BR: [91, 109], NG: [141, 83], TR: [161, 52],
  IN: [191, 72], PH: [224, 80], ID: [217, 98],
};

const northAmerica = "M12 8L74 14 117 14 124 19 143 23 128 30 139 39 144 30 154 28 161 41 175 37 181 30 196 29 206 18 211 7 218 9 224 20 215 26 205 29 204 39 192 42 187 55 179 62 171 73 175 87 182 101 177 106 168 93 163 84 149 85 142 89 135 85 122 89 111 98 107 111 111 125 122 132 130 130 136 119 148 119 142 134 136 143 150 149 155 155 146 154 134 149 123 141 112 138 104 141 85 132 78 116 67 99 53 82 59 99 72 117 68 118 54 98 46 82 35 76 25 64 19 47 21 35 17 25Z M155 112L170 111 188 119 195 124 176 120Z M195 128L207 126 219 131 202 134Z M226 132L237 133 234 136 226 135Z";
const world = "M2 29L22 16 56 13 70 23 85 30 77 43 65 47 57 60 52 72 66 83 79 82 100 101 90 120 81 125 72 151 66 133 68 111 55 97 60 87 41 73 29 48 18 34Z M78 10L111 5 95 30 84 27Z M112 60L128 39 145 38 163 26 197 16 257 26 241 40 229 39 219 55 227 63 213 77 221 89 209 86 200 69 190 86 182 66 170 75 157 62 142 55 130 61 152 66 160 83 171 81 154 101 144 126 134 122 129 97 111 92 105 77 115 63Z M214 114L235 104 252 121 245 133 229 125 213 129Z M200 91L229 96 236 103 212 100Z M222 75L227 83 223 86Z";

export function CorridorMap({ country }: { country: string }) {
  const point = locations[country];
  if (!point) return null;
  const regional = ["MX", "GT", "DO"].includes(country);
  const [x, y] = point;
  const [sx, sy] = regional ? [117, 58] : [44, 48];
  return (
    <svg viewBox="0 0 260 168" aria-hidden="true">
      <defs><pattern id="dots" width="3.4" height="3.4" patternUnits="userSpaceOnUse">
        <circle cx="1" cy="1" r=".88" fill="#77969f"/>
      </pattern></defs>
      <path d={regional ? northAmerica : world} fill="url(#dots)" />
      <path d={regional ? `M117 58 Q72 83 ${x} ${y}` : `M44 48 Q${x/2} -14 ${x} ${y}`} stroke="var(--accent)" strokeWidth="1.6" fill="none"/>
      {[[sx, sy], [x, y]].map(([cx, cy], i) => <g key={i} fill="var(--accent)">
        <circle cx={cx} cy={cy} r="10" opacity=".14"/><circle cx={cx} cy={cy} r="4.6"/>
      </g>)}
      <g fill="var(--text)" fontSize="13" fontWeight="600" stroke="var(--bg)" strokeWidth="3" paintOrder="stroke">
        <text x={sx+9} y={sy+4}>USA</text>
        <text x={x>170 ? x-8 : x+9} y={y+5} textAnchor={x>170 ? "end" : "start"}>{countryName(country)}</text>
      </g>
    </svg>
  );
}
