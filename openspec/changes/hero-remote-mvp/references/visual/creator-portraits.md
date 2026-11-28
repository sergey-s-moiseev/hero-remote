# Рисованные портреты редактора

[Рисованные портреты расширенного каталога](catalog-portraits/README.md) используют восемь листов ImageGen по 3D-обликам. Из них собираются 2960 портретов с учётом лица, причёски, тона кожи и цвета волос. Эти файлы используются для модели каталога в стартовом редакторе, игровом HUD и карточке героя. Прежние сохранения с моделью пилота используют свой каталог, описанный ниже.


[Эталонная пара героя и героини](hero-pair/README.md) задаёт степень стилизации и сходство портретов с 3D-моделями.

## Пилот

Встроенный ImageGen получил портрет из интерфейса как ориентир манеры и рендер пилотного героя как ориентир внешности. Мужской лист разрезан на 12 квадратных WebP-карточек. Строки соответствуют лицам `0`, `3`, `5`, столбцы причёскам `0`, `1`, `2`, `8`. Женский лист использует ту же матрицу и [новый концепт героини](base-bodies/heroine-starter-concept.webp). При разрезании женского листа снято по два пикселя с каждого края ячейки.

Пилот покрывает 156 различных вариантов на профиль, включая четыре тона кожи и четыре цвета волос. Для бритой головы достаточно одного портрета на тон кожи и лицо. Варианты палитры пилота собираются из оригиналов командой `node tools/build_creator_portraits.mjs` с помощью ffmpeg и cwebp. Карточки лица, карточки волос, круглый портрет и игровой портрет берут изображение из одного каталога. Форма головы отображается на живой модели.

## Расширенный каталог

Эталонные облики используют лицо `0` и причёску `2`. Каждый профиль получает лица `0–9` и причёски `0–9`. Вариант `1` отображает открытую голову, поэтому портрет определяется лицом и тоном кожи. Для остальных причёсок четыре цвета волос комбинируются с четырьмя тонами кожи. Полная матрица покрывает 1480 сочетаний на профиль, 2960 на оба. Число описывает целевое покрытие, а выпуск файлов проверяется отдельно. [Требования редактора](../../specs/web-platform/spec.md)

## Задание для ImageGen. Лист пилота

> Create a production sprite atlas of 12 original illustrated portrait icons for a satirical tabletop-fantasy RPG character creator. Use the first reference for expressive hand-painted fantasy caricature, ink accents and chunky warm shadows. Use the second reference for the character’s likeness: very large round nose, wide protruding ears, adult male, warm tan skin and a teal cloth tunic. Make him a witty, down-on-his-luck junior adventurer.
>
> Use a four-column, three-row atlas without borders, gutters, frames or text. Every cell is a close head-and-shoulders portrait on a subdued warm dark background. Use the same near-frontal three-quarter angle, size, eye line and lighting. Keep the scalp visible and the face suitable for a circular crop.
>
> Repeat four hairstyles left to right in each row: short swept chestnut crop, shaved scalp, chestnut hair ending at the jaw above the shoulders, and short loose curls. The first row has the ordinary self-confident smirk and a large round nose. The second has a heavier downward brow, narrowed eyes, a broader chin and more prominent nose. The third has easy wide eyes, rounder cheeks and a shorter nose.
>
> Use chunky hand-painted forms, lively anatomy, subtle gouache texture, selective dark contours, warm ochre, amber and muted teal. Keep the portraits readable at 64 pixels. Avoid helmets, interface graphics, text and watermarks.
