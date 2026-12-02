## Why

The Wayward is a bilingual browser RPG. English-speaking players need to be able to play in English, and Russian-speaking players need to keep their existing experience. The project uses English for specifications and documentation.

## What Changes

- Add an English and Russian language selector to character creation and game settings.
- Provide a logo for each language and localize the browser interface, accessibility labels, dates, numbers, and game content.
- Keep the language preference independent of the saved world. A player can switch languages without restarting their campaign.
- Use English for the repository documentation and OpenSpec requirements.

## Capabilities

### Modified Capabilities

- `web-platform`: locale selection, localized presentation, and fallback behavior.

## Impact

Browser assets, the Godot overlay, project documentation, and the public presentation of narrative content. Saved-world formats, content IDs, and player names are shared between both languages.
