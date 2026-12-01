# Карточка героя, карта и места авантюристов

## Context

Карточка героя и карта работают в браузере. Клиент Godot рисует дорогу на поверхности и показывает авантюристов в точках, которые получает из снимка мира.

## Goals / Non-Goals

Игрок видит основные сведения о вещах и спутниках сразу. Карта различает ориентиры и участников даже на общем плане. У общей остановки каждый авантюрист получает своё место.

## Decisions

1. В описи широкая раскладка оставляет сетку и сведения в двух колонках. На узком экране сведения закреплены под сеткой. Сетка прокручивается в собственной области.
2. Текстуры грунта и дороги получают мягкую вариацию цвета. В Godot дорога использует отдельную повторяемую текстуру с mip-уровнями и маску, построенную по существующим маршрутам. На карте текстура заполняет единый силуэт сети дорог.
3. Стоянки принадлежат авантюристам и привязаны к идентификаторам. Общая точка назначения остаётся фактом симуляции, а короткий подход к стоянке входит только в отображаемый маршрут. Экранное раздвижение маркеров учитывает масштаб карты.
4. Песок берегов и арены использует отдельную текстуру с mip-уровнями. У мелких луж погреба своя маска края и световые блики. Архив использует плоские изображения на полу и стенах, вне навигации.
5. Миникарта рисует рельеф и маршруты вокруг героя. Раскрытая карта использует те же цвета дорог и воды и сохраняет обозначения ориентиров.
6. Карточки спутников используют внешность и экипировку из снимка мира. Обе модели выводит одна сцена предпросмотра. Места без спутника показывают растровый силуэт.
7. Сцена предпросмотра размещает фоны под 3D-слоем. Герой стоит на террасе. Спутники и участники доски почёта стоят в зале гильдии. Фоны сгенерированы встроенным OpenAI ImageGen и записаны в `godot/assets/profile/` в WebP.

### Запросы к ImageGen

**Зал гильдии**

> Stylized-concept game UI environment plate, vertical 2:3. An empty warm medieval guild hall from a modest hand-crafted stylized 3D fantasy game, with soft plaster and worn timber, a barely visible dark wooden beam and arch pushed to the outer edges, an uncluttered subdued stone floor at the bottom. Designed to composite a brightly lit full-body 3D character over the centre, viewed straight on at chest height from several steps away; very broad quiet central space with no sharp edges or vertical lines behind the silhouette. Deliberately softly defocused, low contrast and low saturation, diffuse warm grey-brown light, soft ambient shading, no distinct light source, no hard shadows. Only the empty environment. No person, figures, weapons, furniture in the foreground, lettering, UI, borders, emblems, glowing objects, high contrast or bright windows.

**Каменная терраса**

> Stylized-concept game UI environment plate, vertical 2:3. Empty stone terrace under a shaded medieval town arch, with hints of quiet misty green landscape deep beyond and dark aged paving in the foreground. This is a modest hand-crafted stylized 3D fantasy game background to composite with a brightly lit full-body hero in the centre. Eye at chest height, straight-on view, generous open and subdued area behind the full character silhouette including the feet. Architectonic shapes concentrated at the left and right edges, simple and evenly lit. Very soft focus, low microcontrast, muted mossy grey, warm stone and dusty olive, diffuse softly shaded daylight. Environment only. No human, creature, silhouettes, prominent objects, text, frames, glowing effects, bright sky or hard highlights.

## Risks / Trade-offs

Крупная толпа на карте может занять больше места, чем сама точка. Позиции в сцене проверяются по доступной области у остановки, а длинные списки и сведения в окне героя используют собственные области прокрутки.
