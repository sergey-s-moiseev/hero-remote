// Bake the colour matrix from the eight ImageGen sheets used by the creator.
import {spawnSync} from "node:child_process";
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {fileURLToPath} from "node:url";

const root = fileURLToPath(new URL("../", import.meta.url));
const sources = join(root, "openspec/changes/hero-remote-mvp/references/visual/catalog-portraits");
const output = process.argv[2] ?? join(root, "hero_remote/static/art/creator/catalog/painted");
const tileSize = 192;
const atlasSize = tileSize * 5;
const skinPalette = [
  [1, 1, 1], [1.05, 1.14, 1.23], [.84, .74, .69], [.61, .46, .43],
];
const hairPalette = [
  [.61, .67, .75], [1, 1, 1], [1.23, .91, .69], [1.40, 1.52, 1.50],
];
const header = Buffer.from(`P6\n${tileSize} ${tileSize}\n255\n`);

function run(program, args) {
  const result = spawnSync(program, args, {maxBuffer: 20 * 1024 * 1024, timeout: 20_000});
  if (result.status !== 0) throw Error(result.error || result.stderr.toString());
  return result.stdout;
}

function smooth(low, high, value) {
  const t = Math.max(0, Math.min(1, (value - low) / (high - low)));
  return t * t * (3 - 2 * t);
}

function colorMasks(pixels, bald) {
  const skin = new Float32Array(tileSize ** 2);
  const hair = new Float32Array(skin.length);
  for (let pixel = 0; pixel < skin.length; pixel++) {
    const i = pixel * 3;
    const r = pixels[i], g = pixels[i + 1], b = pixels[i + 2];
    const x = (pixel % tileSize + .5) / tileSize;
    const y = (Math.floor(pixel / tileSize) + .5) / tileSize;
    const warmth = smooth(18, 44, r - b) * smooth(9, 26, r - g) * smooth(32, 62, r);
    const faceInterior = smooth(.19, .35, x) * (1 - smooth(.67, .83, x)) *
      smooth(.14, .38, y) * (1 - smooth(.79, .91, y));
    const darkChestnut = (1 - smooth(112, 179, r)) * smooth(.18, .35, (r - b) / Math.max(1, r));
    const crown = (1 - smooth(.18, .34, y)) * (1 - smooth(155, 212, r));
    const hairShare = bald ? 0 : Math.max(darkChestnut * (1 - .93 * faceInterior), .7 * crown);
    skin[pixel] = warmth * (1 - hairShare);
    hair[pixel] = warmth * hairShare;
  }
  return {skin, hair};
}

function readTile(atlas, row, column) {
  const tile = Buffer.alloc(tileSize * tileSize * 3);
  for (let y = 0; y < tileSize; y++) {
    const start = ((row * tileSize + y) * atlasSize + column * tileSize) * 3;
    atlas.copy(tile, y * tileSize * 3, start, start + tileSize * 3);
  }
  return tile;
}

function bakeTile(directory, face, hairstyle, tile, scratchFile) {
  const bald = hairstyle === 1;
  const {skin, hair} = colorMasks(tile, bald);
  let generated = 0;
  for (const [tone, skinScale] of skinPalette.entries()) {
    for (const [color, hairScale] of hairPalette.entries()) {
      if (bald && color !== 1) continue;
      const pixels = tone === 0 && color === 1 ? tile : tile.map((value, offset) => {
        const pixel = Math.floor(offset / 3);
        const component = offset % 3;
        const scale = 1 + skin[pixel] * (skinScale[component] - 1) +
          hair[pixel] * (hairScale[component] - 1);
        return Math.min(255, Math.round(value * scale));
      });
      const name = `face-${face}-hair-${hairstyle}-skin-${tone}-color-${color}.webp`;
      writeFileSync(scratchFile, Buffer.concat([header, pixels]));
      run("cwebp", ["-quiet", "-q", "84", "-m", "3", scratchFile, "-o", join(directory, name)]);
      generated++;
    }
  }
  return generated;
}

const scratch = mkdtempSync(join(tmpdir(), "hero-catalog-portraits-"));
try {
  const scratchFile = join(scratch, "tile.ppm");
  let count = 0;
  for (const profile of ["male", "female"]) {
    const directory = join(output, profile);
    mkdirSync(directory, {recursive: true});
    for (const firstFace of [0, 5]) {
      for (const firstHair of [0, 5]) {
        const source = join(sources, `${profile}-${firstFace}-${firstHair}.png`);
        const atlas = run("ffmpeg", ["-v", "error", "-i", source, "-frames:v", "1",
          "-vf", `scale=${atlasSize}:${atlasSize}:flags=lanczos`, "-f", "rawvideo",
          "-pix_fmt", "rgb24", "pipe:1"]);
        if (atlas.length !== atlasSize ** 2 * 3) throw Error(`Invalid portrait sheet: ${source}`);
        for (let row = 0; row < 5; row++) {
          for (let column = 0; column < 5; column++) {
            count += bakeTile(directory, firstFace + row, firstHair + column, readTile(atlas, row, column), scratchFile);
          }
        }
      }
    }
  }
  if (count !== 2960) throw Error(`Expected 2960 catalogue portraits, generated ${count}`);
  writeFileSync(join(output, "catalog.json"), JSON.stringify({version: 1, portraits: count}) + "\n");
  console.log(`Generated ${count} painted portrait variants`);
} finally {
  rmSync(scratch, {recursive: true});
}
