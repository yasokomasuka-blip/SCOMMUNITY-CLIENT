"""JVM komut satırı oluşturma ve oyunu başlatma."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from typing import Mapping, Sequence

from .auth import MinecraftProfile
from .config import Paths, Settings
from .rules import matches

_PLACEHOLDER = re.compile(r"\$\{([^}]+)\}")


class LaunchError(Exception):
    pass


def find_java(configured: str) -> str:
    if configured and configured != "java" and os.path.isfile(configured):
        return configured
    found = shutil.which(configured or "java")
    if not found:
        raise LaunchError(
            "Java bulunamadı. JDK/JRE kurulu olduğundan emin ol ya da "
            "ayarlarda java_path değerini belirt."
        )
    return found


def java_major(java_path: str) -> int | None:
    try:
        result = subprocess.run(
            [java_path, "-version"], capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.SubprocessError):
        return None
    text = result.stderr or result.stdout
    match = re.search(r'version\s+"([0-9]+)(?:\.([0-9]+))?', text)
    if not match:
        return None
    major, minor = int(match.group(1)), int(match.group(2) or 0)
    return minor if major == 1 else major


def substitute(template: str, variables: Mapping[str, str]) -> str:
    return _PLACEHOLDER.sub(
        lambda match: str(variables.get(match.group(1), match.group(0))), template
    )


def _arg_parts(entry: object, variables: Mapping[str, str]) -> list[str]:
    if isinstance(entry, str):
        return [substitute(entry, variables)]
    if isinstance(entry, dict):
        if not matches(entry.get("rules")):
            return []
        value = entry.get("value")
        if isinstance(value, list):
            return [substitute(str(item), variables) for item in value]
        if isinstance(value, str):
            return [substitute(value, variables)]
    return []


def build_command(
    version_meta: dict,
    profile: MinecraftProfile,
    paths: Paths,
    settings: Settings,
    *,
    client_id: str = "",
) -> list[str]:
    version_id = version_meta["id"]
    jar = paths.version_jar(version_id)
    natives = paths.natives_dir(version_id)
    if not jar.is_file():
        raise LaunchError(f"{version_id} kurulu değil. Önce sürümü kur.")

    classpath: list[str] = []
    for library in version_meta.get("libraries", []):
        if not matches(library.get("rules")) or library.get("natives"):
            continue
        artifact = (library.get("downloads") or {}).get("artifact")
        if not artifact or not artifact.get("path"):
            continue
        library_path = paths.libraries_dir / artifact["path"]
        if library_path.is_file():
            classpath.append(str(library_path))
    classpath.append(str(jar))

    asset_id = (version_meta.get("assetIndex") or {}).get("id", version_id)
    variables = {
        "auth_player_name": profile.name,
        "version_name": version_id,
        "game_directory": str(paths.game_dir),
        "assets_root": str(paths.assets_dir),
        "assets_index_name": asset_id,
        "auth_uuid": profile.uuid,
        "auth_access_token": profile.access_token,
        "auth_xuid": profile.xuid or "0",
        "clientid": client_id,
        "user_type": "mojang" if profile.offline else "msa",
        "version_type": settings.version_type or version_meta.get("type", "release"),
        "resolution_width": str(settings.width),
        "resolution_height": str(settings.height),
        "game_assets": str(paths.assets_dir / "virtual" / asset_id),
        "auth_session": profile.access_token,
    }

    java = find_java(settings.java_path)
    required = (version_meta.get("javaVersion") or {}).get("majorVersion")
    actual = java_major(java)
    if required and actual and actual < int(required):
        raise LaunchError(
            f"{version_id} için Java {required}+ gerekli; {actual} bulundu. "
            "Ayarlardan daha yeni bir Java seç."
        )

    jvm_args: list[str] = [
        f"-Djava.library.path={natives}",
        f"-Dminecraft.client.jar={jar}",
        f"-Xmx{settings.memory_mb}M",
    ]
    for entry in version_meta.get("arguments", {}).get("jvm", []):
        jvm_args.extend(_arg_parts(entry, variables))
    if settings.jvm_profile == "performance":
        jvm_args.extend([
            "-XX:+UseG1GC",
            "-XX:+ParallelRefProcEnabled",
            "-XX:MaxGCPauseMillis=200",
            "-XX:+UnlockExperimentalVMOptions",
        ])
    jvm_args.extend(["-cp", os.pathsep.join(classpath)])

    main_class = version_meta.get("mainClass", "net.minecraft.client.main.Main")
    jvm_args.append(main_class)

    game_args: list[str] = []
    game_section = version_meta.get("arguments", {}).get("game")
    if game_section:
        for entry in game_section:
            game_args.extend(_arg_parts(entry, variables))
    elif version_meta.get("minecraftArguments"):
        game_args = substitute(version_meta["minecraftArguments"], variables).split()

    if settings.width > 0 and "--width" not in game_args:
        game_args.extend(["--width", str(settings.width)])
    if settings.height > 0 and "--height" not in game_args:
        game_args.extend(["--height", str(settings.height)])
    if settings.fullscreen and "--fullscreen" not in game_args:
        game_args.append("--fullscreen")

    return [java, *jvm_args, *game_args]


def redact(command: Sequence[str], token: str) -> list[str]:
    if not token:
        return list(command)
    return [arg.replace(token, "***") for arg in command]


def launch(command: Sequence[str], paths: Paths) -> subprocess.Popen:
    paths.game_dir.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(list(command), cwd=str(paths.game_dir))
