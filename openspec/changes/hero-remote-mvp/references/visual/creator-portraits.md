# Drawing portraits of the editor

[Extended Portraits of](catalog-portraits/README.md) use eight ImageGen 3D sheets, which are collected from 2960 portraits with facial, hairstyle, skin tone and hair color. These files are used for the directory model in the Start Editor, HUD game editor and hero card. The previous saves with the pilot model use their directory, described below.


[This character and heroine pair](hero-pair/README.md) sets the degree of stylization and similarity of portraits with 3D models.

## Pilot.

The built-in ImageGen received a portrait from the interface as a guide of mannerism and rendering of the pilot hero as a guide to appearance. The male leaf is cut into 12 square WebP cards. Lines match faces `0`, `3`, `5` - Hair columns. `0`, `1`, `2`, `8`. The female leaf uses the same matrix and [new concept of heroine](base-bodies/heroine-starter-concept.webp). When cutting a female leaf, two pixels are removed from each edge of the cell.

The pilot covers the 156 with different profile options, including four skin tones and four hair colors. For a shaved head, one portrait per skin tone and face is enough. The pilot's palette options are assembled from the originals by the `node tools/build_creator_portraits.mjs` team using ffmpeg and cwebp. Face cards, hair cards, round portrait and game portrait take an image from a single catalog. Head shape is displayed on a live model.

## Extended catalogue

Reference appearances use the face `0` and hairstyle `2`. Every profile gets faces `0–9` and hairstyles `0–9`. Option `1` it displays an open head, so the portrait is determined by the face and skin tone. For the rest of the hairstyles, four hair colors are combined with four skin tones. The full matrix covers 1480 profile combinations, 2960 both. The number describes the target coverage, and the file release is checked separately. [Editor's requirements](../../specs/web-platform/spec.md)

## Task for ImageGen. Pilot sheet

> Create a production sprite atlas of 12 original illustrated portrait icons for a satirical tabletop-fantasy RPG character creator. Use the first reference for expressive hand-painted fantasy caricature, ink accents and chunky warm shadows. Use the second reference for the character’s likeness: very large round nose, wide protruding ears, adult male, warm tan skin and a teal cloth tunic. Make him a witty, down-on-his-luck junior adventurer.
>
> Use a four-column, three-row atlas without borders, gutters, frames or text. Every cell is a close head-and-shoulders portrait on a subdued warm dark background. Use the same near-frontal three-quarter angle, size, eye line and lighting. Keep the scalp visible and the face suitable for a circular crop.
>
> Repeat four hairstyles left to right in each row: short swept chestnut crop, shaved scalp, chestnut hair ending at the jaw above the shoulders, and short loose curls. The first row has the ordinary self-confident smirk and a large round nose. The second has a heavier downward brow, narrowed eyes, a broader chin and more prominent nose. The third has easy wide eyes, rounder cheeks and a shorter nose.
>
> Use chunky hand-painted forms, lively anatomy, subtle gouache texture, selective dark contours, warm ochre, amber and muted teal. Keep the portraits readable at 64 pixels. Avoid helmets, interface graphics, text and watermarks.
