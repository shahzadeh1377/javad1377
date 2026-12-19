from __future__ import annotations

import base64
import hashlib
import json
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path


# Each URL is pinned to an immutable Git commit. Git blob IDs are verified before
# the payload is embedded, preventing silent upstream asset replacement.
SFX_REPO = "GeorgeQLe/assets-sfx-combat"
SFX_COMMIT = "9662dc1bed3b06ae753045915f9accfac044c7ce"
MUSIC_REPO = "LyonSilver/DATN-NHOM-LUNA"
MUSIC_COMMIT = "c4a9b34e788d7f3ade46a751060fe36f7291b773"

ASSETS = {
    # OGA CC0 soundtrack. WAV tracks are converted to compact OGG/Vorbis by ffmpeg.
    "musicAmbient": {
        "repo": MUSIC_REPO, "commit": MUSIC_COMMIT,
        "path": "LUNA/Assets/Resources/Audio/SceneMusic/WorldMapAmbient.ogg",
        "git_sha": "41bd6a90b0e6f148e8666f0840a5cf3965e2c81b",
        "size": 4929556, "source_format": "ogg", "format": "audio/ogg",
        "author": "Tsorthan Grove", "title": "Biolumina",
        "source": "https://opengameart.org/content/biolumina",
        "license": "CC0 1.0",
    },
    "musicBattle": {
        "repo": MUSIC_REPO, "commit": MUSIC_COMMIT,
        "path": "LUNA/Assets/Resources/Audio/SceneMusic/BattleTheme.wav",
        "git_sha": "041f987096db06eb3b6a585ddd02550fa12a8dd1",
        "size": 7542832, "source_format": "wav", "format": "audio/ogg",
        "author": "onehundredthousand", "title": "Attack!",
        "source": "https://opengameart.org/content/attack-1",
        "license": "CC0 1.0",
    },
    "musicBoss": {
        "repo": MUSIC_REPO, "commit": MUSIC_COMMIT,
        "path": "LUNA/Assets/Resources/Audio/SceneMusic/BossBattle.wav",
        "git_sha": "434ac0e24c66175cad7dae6a9d49d0657b3a2637",
        "size": 5554254, "source_format": "wav", "format": "audio/ogg",
        "author": "Eldritch Grim", "title": "Massive Battle",
        "source": "https://opengameart.org/content/massive-battle",
        "license": "CC0 1.0",
    },
    # Kenney CC0 footfalls; five takes prevent obvious repetition.
    "footGrass0": {
        "path": "assets/kenney/impact-sounds/Audio/footstep_grass_000.ogg",
        "git_sha": "5b5ec879a5ca457d18ad01a81af805409e35207f", "size": 8290,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Grass footstep 000", "license": "CC0 1.0",
    },
    "footGrass1": {
        "path": "assets/kenney/impact-sounds/Audio/footstep_grass_001.ogg",
        "git_sha": "56c3a844ccaa5df7dd137141b3eee15ae66fee91", "size": 8313,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Grass footstep 001", "license": "CC0 1.0",
    },
    "footGrass2": {
        "path": "assets/kenney/impact-sounds/Audio/footstep_grass_002.ogg",
        "git_sha": "aa0b4148594497b2f83e6cf89cebf0efc2c55444", "size": 8278,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Grass footstep 002", "license": "CC0 1.0",
    },
    "footGrass3": {
        "path": "assets/kenney/impact-sounds/Audio/footstep_grass_003.ogg",
        "git_sha": "fe9e119a60d8889328d997205ff1c2478503925d", "size": 8129,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Grass footstep 003", "license": "CC0 1.0",
    },
    "footGrass4": {
        "path": "assets/kenney/impact-sounds/Audio/footstep_grass_004.ogg",
        "git_sha": "0dcff840b0dcb07e27586672a0bcdebe0e8f0a38", "size": 7800,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Grass footstep 004", "license": "CC0 1.0",
    },
    "metalHeavy": {
        "path": "assets/kenney/impact-sounds/Audio/impactMetal_heavy_000.ogg",
        "git_sha": "d4432f48b6ff5b4a501045ef0b8068963ef5530d", "size": 6110,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Heavy metal impact", "license": "CC0 1.0",
    },
    "mining": {
        "path": "assets/kenney/impact-sounds/Audio/impactMining_000.ogg",
        "git_sha": "3346d1a9c624d31cdb6d4a67f2b0b405110880eb", "size": 12035,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Mining impact", "license": "CC0 1.0",
    },
    "plank": {
        "path": "assets/kenney/impact-sounds/Audio/impactPlank_medium_000.ogg",
        "git_sha": "70d13ee308b5df8d330bf427bd23e9e1da778683", "size": 12016,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Medium plank impact", "license": "CC0 1.0",
    },
    "punchHeavy": {
        "path": "assets/kenney/impact-sounds/Audio/impactPunch_heavy_001.ogg",
        "git_sha": "6655951d3bb43d8b06bd23b8ae60580fd7584406", "size": 10861,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Heavy punch impact", "license": "CC0 1.0",
    },
    "punchMedium": {
        "path": "assets/kenney/impact-sounds/Audio/impactPunch_medium_000.ogg",
        "git_sha": "d8e0b890ae019533ec190dd2d1decce249ea556e", "size": 8800,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Medium punch impact", "license": "CC0 1.0",
    },
    "softHeavy": {
        "path": "assets/kenney/impact-sounds/Audio/impactSoft_heavy_000.ogg",
        "git_sha": "1c321ef698c367144d0d55b52d7a680a4b8e5958", "size": 6570,
        "source": "https://kenney.nl/assets/impact-sounds", "author": "Kenney",
        "title": "Heavy soft impact", "license": "CC0 1.0",
    },
    "chop": {
        "path": "assets/kenney/rpg-audio/Audio/chop.ogg",
        "git_sha": "a9d991f2c9d652e25f0b07244267a036204a909f", "size": 9370,
        "source": "https://kenney.nl/assets/rpg-audio", "author": "Kenney",
        "title": "Chop", "license": "CC0 1.0",
    },
    "coins": {
        "path": "assets/kenney/rpg-audio/Audio/handleCoins.ogg",
        "git_sha": "c84e27d4a9d34588a881d639e563c45473ed5039", "size": 25394,
        "source": "https://kenney.nl/assets/rpg-audio", "author": "Kenney",
        "title": "Handle coins", "license": "CC0 1.0",
    },
    "coinsAlt": {
        "path": "assets/kenney/rpg-audio/Audio/handleCoins2.ogg",
        "git_sha": "73d92c5cee6293b9391a8465e75d6bf47be666ff", "size": 13094,
        "source": "https://kenney.nl/assets/rpg-audio", "author": "Kenney",
        "title": "Handle coins alternate", "license": "CC0 1.0",
    },
    "metalClick": {
        "path": "assets/kenney/rpg-audio/Audio/metalClick.ogg",
        "git_sha": "1a9ee4bd7384ab493b89df0ff10ee142959490be", "size": 13615,
        "source": "https://kenney.nl/assets/rpg-audio", "author": "Kenney",
        "title": "Metal click", "license": "CC0 1.0",
    },
    "explosionCrunch": {
        "path": "assets/kenney/sci-fi-sounds/Audio/explosionCrunch_000.ogg",
        "git_sha": "019e53664abf859fc5529f95d0db23fa3ac1e42d", "size": 28274,
        "source": "https://kenney.nl/assets/sci-fi-sounds", "author": "Kenney",
        "title": "Explosion crunch", "license": "CC0 1.0",
    },
    "lowExplosion": {
        "path": "assets/kenney/sci-fi-sounds/Audio/lowFrequency_explosion_000.ogg",
        "git_sha": "510ac8421211682e4e3edb3df1769e8f71ee9b1d", "size": 14317,
        "source": "https://kenney.nl/assets/sci-fi-sounds", "author": "Kenney",
        "title": "Low frequency explosion", "license": "CC0 1.0",
    },
}

SFX_DEFAULT_REPO = SFX_REPO


def _git_blob_sha(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _download_verified(repo: str, commit: str, path: str, expected_sha: str, expected_size: int) -> bytes:
    url = f"https://raw.githubusercontent.com/{repo}/{commit}/{path}"
    request = urllib.request.Request(url, headers={"User-Agent": "GREEN-DEFENSE-audio-build/1.0"})
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = response.read()
            actual_sha = _git_blob_sha(payload)
            if len(payload) != expected_size:
                raise RuntimeError(f"{path}: byte-size mismatch ({len(payload)} != {expected_size})")
            if actual_sha != expected_sha:
                raise RuntimeError(f"{path}: Git blob SHA mismatch ({actual_sha} != {expected_sha})")
            return payload
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            if attempt < 2:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Could not download pinned audio asset {url}: {last_error}")


def _convert_wav_to_ogg(payload: bytes, name: str) -> bytes:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to package the WAV soundtrack as compact OGG")
    with tempfile.TemporaryDirectory(prefix="green-defense-audio-") as temp_dir:
        source = Path(temp_dir) / f"{name}.wav"
        output = Path(temp_dir) / f"{name}.ogg"
        source.write_bytes(payload)
        subprocess.run(
            [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-i", str(source), "-map_metadata", "-1", "-vn",
                "-ac", "2", "-ar", "44100", "-c:a", "libvorbis", "-q:a", "5",
                str(output),
            ],
            check=True,
            timeout=180,
        )
        encoded = output.read_bytes()
        if not encoded.startswith(b"OggS") or len(encoded) < 10_000:
            raise RuntimeError(f"ffmpeg produced an invalid or suspiciously small OGG for {name}")
        return encoded


def embed_audio_assets(html: str, out_dir: Path) -> tuple[str, dict]:
    encoded_data = {}
    report_assets = []
    total_input = 0
    total_embedded = 0

    with tempfile.TemporaryDirectory(prefix="green-defense-audio-source-") as temp_dir:
        temp = Path(temp_dir)
        for key, spec in ASSETS.items():
            repo = spec.get("repo", SFX_DEFAULT_REPO)
            commit = spec.get("commit", SFX_COMMIT)
            raw = _download_verified(repo, commit, spec["path"], spec["git_sha"], spec["size"])
            total_input += len(raw)

            if spec.get("source_format", "ogg") == "wav":
                data = _convert_wav_to_ogg(raw, key)
            else:
                data = raw
                if not data.startswith(b"OggS"):
                    raise RuntimeError(f"{key}: expected OGG/Vorbis stream")
            mime = spec.get("format", "audio/ogg")
            encoded_data[key] = f"data:{mime};base64," + base64.b64encode(data).decode("ascii")
            total_embedded += len(data)
            report_assets.append({
                "key": key,
                "title": spec["title"],
                "author": spec["author"],
                "source": spec["source"],
                "license": spec["license"],
                "source_repo": repo,
                "source_commit": commit,
                "source_path": spec["path"],
                "source_git_blob_sha": spec["git_sha"],
                "source_bytes": len(raw),
                "packaged_format": "ogg",
                "packaged_bytes": len(data),
                "packaged_sha256": hashlib.sha256(data).hexdigest(),
            })

    marker = "const state = {"
    count = html.count(marker)
    if count != 1:
        raise RuntimeError(f"Audio data injection point expected once, found {count}")
    js = "\nconst GREEN_DEFENSE_AUDIO_DATA = Object.freeze(" + json.dumps(encoded_data, separators=(",", ":")) + ");\n"
    html = html.replace(marker, js + marker, 1)

    report = {
        "pipeline": "pinned GitHub raw assets; Git blob verified; OGG/Vorbis embedded as data URIs",
        "license": "All included assets are CC0 1.0",
        "asset_count": len(report_assets),
        "source_bytes": total_input,
        "embedded_audio_bytes": total_embedded,
        "data_uri_bytes": sum(len(v) for v in encoded_data.values()),
        "external_runtime_requests": 0,
        "assets": report_assets,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "audio-assets-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return html, report
