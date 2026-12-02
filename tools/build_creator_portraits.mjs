// Bake palette selections from the original ImageGen portraits. Requires Node, ffmpeg and cwebp.
import {spawnSync} from "node:child_process";
import {mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {fileURLToPath} from "node:url";
import {join} from "node:path";

const art = fileURLToPath(new URL("../hero_remote/static/art/creator/", import.meta.url));
const size = 256;
const skinPalette = [
  [1, 1, 1], [1.06, 1.18, 1.31], [.83, .73, .69], [.62, .48, .44],
];
const hairPalette = [
  [.68, .72, .80], [1, 1, 1], [1.22, .94, .83], [1.49, 1.63, 1.70],
];
const heroineSkinPalette = [
  [1, 1, 1], [1.06, 1.16, 1.26], [.79, .73, .66], [.58, .52, .48],
];
const heroineHairPalette = [
  [.66, .69, .78], [1, 1, 1], [1.23, .94, .80], [1.67, 1.85, 1.89],
];

// Skin and hair contours use coordinates as percentages of the square. The
// edge feather and color gates preserve painted strands, occlusion and eyes.
const male = {
  0: [
    "23,39 29,40 35,24 45,22 54,22 61,25 69,20 75,25 77,40 83,35 88,36 92,44 89,52 80,57 82,65 79,71 73,75 74,81 65,88 60,98 55,89 31,80 25,73 29,62 18,60 10,55 9,47 14,40",
    "9,45 13,28 23,25 29,15 42,7 55,5 62,1 72,5 74,14 79,20 81,36 77,48 73,38 36,39 33,53 27,53 24,39",
  ],
  1: [
    "24,40 24,28 28,20 36,12 47,8 56,9 65,12 72,18 76,26 77,38 84,34 89,36 92,45 88,53 80,57 82,66 79,72 73,76 74,81 64,88 60,98 55,89 30,80 25,73 30,61 19,61 11,56 9,48 14,40",
  ],
  2: [
    "24,41 31,40 36,24 43,20 52,22 59,23 69,21 74,26 77,39 83,35 89,36 92,44 89,52 79,56 82,65 80,72 73,76 75,81 65,88 60,98 54,89 31,81 26,74 30,61 19,61 12,55 10,47 15,42",
    "8,58 8,43 15,25 25,20 36,6 51,3 61,9 71,5 80,9 85,19 86,36 88,52 92,64 88,73 76,77 67,70 35,69 25,80 14,76 9,68",
  ],
  8: [
    "23,40 31,39 36,26 44,23 49,26 54,23 60,27 65,23 70,23 75,29 77,41 83,35 88,36 91,45 89,54 80,56 82,67 79,73 73,77 74,81 65,88 59,98 54,89 30,81 25,74 29,61 18,61 11,55 9,47 14,41",
    "8,42 10,28 18,23 22,14 33,11 40,5 49,7 59,3 66,2 77,8 80,16 87,21 86,31 83,41 75,43 35,45 33,55 27,54 23,41",
  ],
};
// The heroine's atlas repeats each hairstyle at the same scale across expressions.
const female = {
  0: [
    "31,39 34,36 41,32 47,27 53,23 59,21 63,21 65,23 67,29 69,38 70,40 72,37 73,41 72,46 70,50 67,51 66,56 63,61 62,66 63,71 66,74 70,78 74,81 76,96 25,96 27,87 28,82 33,79 38,74 41,69 41,62 38,59 35,54 34,50 32,50 29,46 28,41 29,37",
    "22,40 22,33 27,26 26,20 29,16 34,11 40,6 47,3 52,1 59,3 64,6 66,10 70,12 74,18 76,25 75,32 74,38 72,42 70,48 67,49 66,40 29,43 28,48 25,45",
  ],
  1: [
    "30,36 30,26 32,19 35,14 39,10 44,7 49,6 54,6 60,8 65,11 68,15 70,20 71,27 71,35 73,34 74,36 74,43 72,48 69,50 67,50 66,56 64,60 63,62 63,71 66,75 70,78 74,81 76,96 25,96 27,87 28,81 33,79 38,74 41,70 41,62 37,59 35,55 34,50 31,50 29,47 28,42 28,36 29,35",
  ],
  2: [
    "34,45 36,40 38,37 39,30 40,24 43,20 47,19 53,19 59,19 61,21 64,26 67,34 68,40 70,39 71,42 70,48 69,50 67,50 66,56 64,59 63,62 63,70 66,74 70,78 74,81 76,96 27,96 34,91 39,84 40,79 40,72 38,66 39,61 38,56 35,51",
    "10,86 11,77 13,71 14,63 17,58 13,54 14,45 17,38 20,33 25,29 28,23 29,16 34,10 39,5 44,2 49,1 55,1 62,4 67,9 70,14 73,16 75,21 77,28 80,34 82,43 81,54 79,64 79,74 81,82 74,82 70,78 66,74 64,69 39,69 40,79 39,84 35,91 28,96 24,99 16,99 14,95 12,90",
  ],
  8: [
    "36,43 37,37 41,34 45,31 46,28 49,22 52,19 56,19 62,20 66,23 68,28 68,34 70,37 72,38 72,44 71,48 69,50 67,50 66,55 64,60 63,62 63,70 66,74 71,78 74,81 76,96 25,96 26,87 28,81 33,79 37,76 41,70 41,63 39,60 37,55 36,50",
    "13,49 15,44 13,40 14,34 18,30 17,25 22,23 22,18 25,17 25,13 30,10 35,9 39,6 43,3 48,3 51,1 56,2 59,1 63,4 67,4 70,8 75,9 76,14 78,14 81,18 80,23 84,25 83,30 87,33 85,40 83,45 84,49 80,53 79,58 75,61 71,63 66,59 62,52 41,51 41,59 37,64 33,63 31,65 28,62 24,62 21,59 18,56 18,52 15,53",
  ],
};

function parse(contour) {
  return contour?.split(" ").map(point => point.split(",").map(Number));
}

function smooth(low, high, value) {
  const fraction = Math.max(0, Math.min(1, (value - low) / (high - low)));
  return fraction * fraction * (3 - 2 * fraction);
}

function coverage(points, x, y) {
  if (!points) return 0;
  let inside = false;
  let nearest = Infinity;
  for (let i = 0; i < points.length; i++) {
    const [ax, ay] = points[i];
    const [bx, by] = points[(i + 1) % points.length];
    const dx = bx - ax;
    const dy = by - ay;
    if ((ay > y) !== (by > y) && x < ax + dx * (y - ay) / dy) inside = !inside;
    const fraction = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)));
    nearest = Math.min(nearest, (x - ax - fraction * dx) ** 2 + (y - ay - fraction * dy) ** 2);
  }
  return smooth(-1.7, 1.0, (inside ? 1 : -1) * Math.sqrt(nearest));
}

function run(command, args) {
  const result = spawnSync(command, args, {timeout: 15_000});
  if (result.status !== 0) throw Error(result.error || result.stderr.toString());
  return result.stdout;
}

const header = Buffer.from(`P6\n${size} ${size}\n255\n`);
function bake(directory, face, hair, contours, source, heroine) {
  const stem = join(directory, `portrait-face-${face}-hair-${hair}`);
  const pixels = run("ffmpeg", ["-v", "error", "-i", `${stem}.webp`,
    "-vf", `scale=${size}:${size}:flags=lanczos`, "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]);
  const [skinContour, hairContour] = contours.map(parse);
  const skinMask = new Float32Array(size * size);
  const hairMask = new Float32Array(size * size);
  for (let pixel = 0; pixel < skinMask.length; pixel++) {
    const i = pixel * 3;
    const [r, g, b] = pixels.subarray(i, i + 3);
    const x = 100 * (pixel % size + .5) / size;
    const y = 100 * (Math.floor(pixel / size) + .5) / size;
    const skinArea = coverage(skinContour, x, y);
    const warmth = r - g;
    const hairArea = coverage(hairContour, x, y);
    const relativeWarmth = warmth / Math.max(1, r);
    if (heroine) {
      skinMask[pixel] = skinArea * smooth(.13, .22, relativeWarmth) * smooth(28, 96, r);
      hairMask[pixel] = hairArea * (1 - smooth(.02, .65, skinArea)) *
        smooth(16, 30, warmth) * smooth(49, 100, r);
    } else {
      // Keep the bald scalp's highlights in the skin palette above the eyebrows.
      const scalp = hair === 1 ? 1 - smooth(30, 35, y) : 0;
      const skinChroma = Math.max(scalp, smooth(.24, .34, relativeWarmth));
      skinMask[pixel] = skinArea * skinChroma * smooth(38, 116, r);
      hairMask[pixel] = hairArea * (1 - smooth(0, .55, skinArea)) *
        smooth(12, 34, warmth) * smooth(53, 113, r);
    }
  }

  const skinScales = heroine ? heroineSkinPalette : skinPalette;
  const hairScales = heroine ? heroineHairPalette : hairPalette;
  for (const [skin, skinScale] of skinScales.entries()) {
    for (const [color, hairScale] of hairScales.entries()) {
      if (hair === 1 && color !== 1) continue;
      if (skin === 0 && color === 1) continue;
      const result = pixels.map((channel, offset) => {
        const pixel = Math.floor(offset / 3);
        const component = offset % 3;
        const factor = 1 + skinMask[pixel] * (skinScale[component] - 1) +
          hairMask[pixel] * (hairScale[component] - 1);
        return Math.min(255, Math.round(channel * factor));
      });
      writeFileSync(source, Buffer.concat([header, result]));
      run("cwebp", ["-quiet", "-q", "86", source, "-o", `${stem}-skin-${skin}-color-${color}.webp`]);
    }
  }
}

const profile = process.argv[2];
if (profile && profile !== "male" && profile !== "female") {
  throw Error("Usage: node tools/build_creator_portraits.mjs [male|female]");
}
const scratch = mkdtempSync(join(tmpdir(), "creator-portraits-"));
try {
  const source = join(scratch, "portrait.ppm");
  for (const gender of profile ? [profile] : ["male", "female"]) {
    const heroine = gender === "female";
    const directory = heroine ? join(art, "female") : art;
    const contoursByHair = heroine ? female : male;
    for (const face of [0, 3, 5]) {
      for (const hair of [0, 1, 2, 8]) {
        bake(directory, face, hair, contoursByHair[hair], source, heroine);
      }
    }
  }
} finally {
  rmSync(scratch, {recursive: true});
}
