# Open effects and shader references

The client uses the Godot Compatibility renderer for WebGL. The new effects use procedural geometry and small spatial shaders. The original game interface and assets provide the art direction.

| Source | License or scope | Relevance |
| --- | --- | --- |
| [teeeece's Godot 4 force field](https://github.com/teeeece/godot_4_force_field_shader) | CC0 1.0 | Reference for a translucent cellular shield with a travelling highlight. The game's sphere shader implements the cell pattern procedurally. |
| [Kenney Particle Pack](https://kenney.nl/assets/particle-pack) | CC0 1.0 | Optional source of reusable sprite textures. The new shader effects require no imported textures. |
| [GDQuest Godot 4 VFX Assets](https://github.com/gdquest-demos/godot-4-VFX-assets) | MIT code and shaders. Art is CC BY-NC-SA 4.0. | References for layering anticipation, movement and impact. Third-party art is outside this implementation. |
| [REEBOO Stylized VFX Free Sample](https://github.com/reeboolabs/reeboo-stylized-vfx-free) | MIT free demo. The README specifies Forward+ or Mobile. | Reference for a timed hit spark and sword crescent. The game implements these cues with the Compatibility renderer. |
