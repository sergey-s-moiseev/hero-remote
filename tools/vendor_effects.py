"""Собирает игровые эффекты из CC0-библиотек звуков.

Источники кладутся в каталог библиотек (по умолчанию .bench/effects-libs):

- kenney/  — паки Kenney (kenney.nl), лицензия CC0 1.0;
- oga/     — паки с OpenGameArt, лицензия CC0 1.0.

Каждый цельовой WAV получается конвертацией одного исходника в моно,
24 кГц, 16 бит. Повторный запуск перезаписывает файлы теми же источниками.

```sh
.venv/bin/python tools/vendor_effects.py .bench/effects-libs
```
"""
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]

# target относительно корня репозитория -> источник относительно каталога библиотек.
EFFECTS = {
    "hero_remote/static/effects/steps.wav": "kenney/rpg-audio/Audio/footstep05.ogg",
    "hero_remote/static/effects/scroll.wav": "kenney/rpg-audio/Audio/bookFlip2.ogg",
    "hero_remote/static/effects/quest.wav": "kenney/interface-sounds/Audio/confirmation_002.ogg",
    "hero_remote/static/effects/reward.wav": "kenney/digital-audio/Audio/powerUp2.ogg",
    "hero_remote/static/effects/coins.wav": "kenney/rpg-audio/Audio/handleCoins.ogg",
    "hero_remote/static/effects/loot.wav": "kenney/rpg-audio/Audio/dropLeather.ogg",
    "hero_remote/static/effects/rare_loot.wav": "oga/oga-sfx100/bell_02.ogg",
    "hero_remote/static/effects/equip.wav": "kenney/rpg-audio/Audio/beltHandle1.ogg",
    "hero_remote/static/effects/break.wav": "kenney/impact-sounds/Audio/impactPlank_medium_002.ogg",
    "hero_remote/static/effects/chest.wav": "kenney/rpg-audio/Audio/creak2.ogg",
    "hero_remote/static/effects/potion.wav": "oga/oga-sfx100/plop_01.ogg",
    "hero_remote/static/effects/encounter.wav": "oga/oga-sfx100/gong_01.ogg",
    "hero_remote/static/effects/victory.wav": "kenney/music-jingles/Audio/Pizzicato jingles/jingles_PIZZI01.ogg",
    "hero_remote/static/effects/defeat.wav": "kenney/digital-audio/Audio/lowDown.ogg",
    "hero_remote/static/effects/portal.wav": "kenney/digital-audio/Audio/phaseJump3.ogg",
    "hero_remote/static/effects/bless.wav": "oga/oga-magical-1_0.ogg",
    "hero_remote/static/effects/curse.wav": "oga/oga-magical-6_0.ogg",
    "hero_remote/static/effects/wind.wav": "oga/oga-sfx100v2/sfx100v2_air_02.ogg",
    "hero_remote/static/effects/forge.wav": "oga/forge.wav",
    "hero_remote/static/effects/prayer.wav": "oga/oga-sfx100/bell_01.ogg",
    "hero_remote/static/effects/thunder.wav": "oga/oga-sfx100v2/sfx100v2_thunder_01.ogg",
    "hero_remote/static/effects/whoosh_light.wav": "oga/oga-swishes/swishes/swish-2.wav",
    "hero_remote/static/effects/whoosh_heavy.wav": "oga/oga-sword/sword - StarNinjas/sword.7.ogg",
    "hero_remote/static/effects/impact_wood.wav": "oga/oga-sfx100v2/sfx100v2_wood_hit_02.ogg",
    "hero_remote/static/effects/shield_block.wav": "oga/oga-sword-clash/sword_clash.4.ogg",
    "hero_remote/static/effects/projectile_hit.wav": "oga/oga-sfx100v2/sfx100v2_hit_02.ogg",
    "hero_remote/static/effects/cast_charge.wav": "kenney/digital-audio/Audio/phaserUp2.ogg",
    "hero_remote/static/effects/heal.wav": "oga/oga-magical-5.ogg",
    "hero_remote/static/effects/status.wav": "kenney/ui-audio/Audio/switch3.ogg",
    "hero_remote/static/effects/cellar_drip.wav": "oga/cellar-drip.flac",
    "hero_remote/static/effects/cellar_splash.wav": "oga/oga-sfx100/splash_01.ogg",
    "hero_remote/static/effects/rage.wav": "kenney/voiceover-pack-fighter/Audio/fight.ogg",
    "hero_remote/static/effects/auction_gavel.wav": "oga/oga-sfx100v2/sfx100v2_wood_hit_01.ogg",
    "godot/assets/hit.wav": "oga/oga-sfx100v2/sfx100v2_hit_03.ogg",
    "godot/assets/heal.wav": "oga/oga-magical-5.ogg",
    "godot/assets/lightning.wav": "kenney/sci-fi-sounds/Audio/laserRetro_002.ogg",
}

# Фоновые лупы окружения: цель -> (источник, длина кроссфейда на стыке в секундах).
# Кроссфейд замешивает хвост файла в начало, чтобы луп не щёлкал на повторе.
AMBIENCE = {
    "hero_remote/static/effects/amb_sea.wav": ("oga/ambience/wave_01.flac", 0.8),
    "hero_remote/static/effects/amb_dungeon.wav": ("oga/ambience/atmosbasement.flac", 0),
    "hero_remote/static/effects/amb_fire.wav": ("oga/ambience/fire.wav", 0),
    "hero_remote/static/effects/amb_forest.wav": ("oga/ambience/birds_wind_ambient.ogg", 0),
    "hero_remote/static/effects/amb_wind.wav": ("oga/ambience/wind.ogg", 1.0),
}


def main():
    libs = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".bench" / "effects-libs"
    for target, (source, fade) in AMBIENCE.items():
        src = libs / source
        dst = ROOT / target
        if not src.is_file():
            raise SystemExit(f"Нет исходника {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if fade:
            # Стык лупа: начало файла замешивается на хвост длиной fade.
            chain = ("[0:a]asplit=3[tail][head][mid];"
                     f"[tail]atrim=end={fade}[tailx];"
                     f"[head]atrim=start=0:end={fade}[headx];"
                     f"[mid]atrim=start={fade}[midx];"
                     f"[tailx][headx]acrossfade=d={fade}[join];"
                     "[join][midx]concat=n=2:v=0:a=1[aout]")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src),
                            "-filter_complex", chain, "-map", "[aout]",
                            "-ac", "1", "-ar", "24000", "-sample_fmt", "s16", str(dst)],
                           check=True)
        else:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src),
                            "-ac", "1", "-ar", "24000", "-sample_fmt", "s16", str(dst)],
                           check=True)
        print(f"{target} <- {source}" + (f" (loop fade {fade}s)" if fade else ""))
    for target, source in EFFECTS.items():
        src = libs / source
        dst = ROOT / target
        if not src.is_file():
            raise SystemExit(f"Нет исходника {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src),
                        "-ac", "1", "-ar", "24000", "-sample_fmt", "s16", str(dst)],
                       check=True)
        print(f"{target} <- {source}")


if __name__ == "__main__":
    main()
