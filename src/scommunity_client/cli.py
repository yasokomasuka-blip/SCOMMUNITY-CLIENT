"""Komut satırı arayüzü."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .auth import AuthError, AuthManager
from .config import Paths, default_home, load_settings
from .diagnostics import collect as collect_diagnostics
from .installer import InstallError, Installer
from .integrity import check as check_integrity
from .launcher import LaunchError, build_command, launch, redact
from .metadata import load_manifest


def _progress(stage: str, done: int, total: int) -> None:
    sys.stdout.write(f"\r  {stage}: {done}/{total}")
    sys.stdout.flush()
    if total and done >= total:
        sys.stdout.write("\n")


def _print_code(user_code: str, verification_uri: str) -> None:
    print("\nTarayıcıda şu adresi aç ve kodu gir:")
    print(f"  {verification_uri}")
    print(f"  Kod: {user_code}\n")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="scommunity-client")
    parser.add_argument("--version", action="version", version=f"SCommunity Client {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("gui", help="grafik arayüzü aç (varsayılan)")
    sub.add_parser("login", help="Microsoft hesabıyla giriş yap")
    sub.add_parser("logout", help="kayıtlı oturumu sil")
    sub.add_parser("versions", help="kullanılabilir sürümleri listele")
    sub.add_parser("diagnose", help="ortam ve bütünlük raporu")

    install_parser = sub.add_parser("install", help="bir sürümü kur")
    install_parser.add_argument("version")

    launch_parser = sub.add_parser("launch", help="sürümü başlat")
    launch_parser.add_argument("version")
    launch_parser.add_argument(
        "--no-install", action="store_true", help="kurulum adımını atla"
    )

    args = parser.parse_args(argv)
    command = args.command or "gui"

    try:
        paths = Paths(default_home())
        paths.ensure()
        settings = load_settings(paths)

        if command == "gui":
            from .ui.app import run

            return run()

        if command == "versions":
            manifest = load_manifest(paths)
            print(f"Son sürüm: {manifest.latest_release}")
            for version_id in manifest.ids(include_snapshots=True):
                print(f"  {version_id}")
            return 0

        if command == "diagnose":
            for key, value in collect_diagnostics(paths, settings):
                print(f"  {key}: {value}")
            problems = check_integrity(paths)
            print("Sorunlar:", ", ".join(problems) if problems else "Yok")
            return 1 if problems else 0

        if command == "login":
            auth = AuthManager(paths, settings.resolved_client_id())
            profile = auth.login(_print_code)
            print(f"Giriş başarılı: {profile.name} ({profile.uuid})")
            return 0

        if command == "logout":
            AuthManager(paths, settings.resolved_client_id()).logout()
            print("Oturum silindi.")
            return 0

        if command == "install":
            version_meta = Installer(paths).install(args.version, on_progress=_progress)
            print(f"{version_meta['id']} kuruldu.")
            return 0

        if command == "launch":
            installer = Installer(paths)
            if not args.no_install and not installer.is_installed(args.version):
                print(f"{args.version} kuruluyor...")
                installer.install(args.version, on_progress=_progress)
            auth = AuthManager(paths, settings.resolved_client_id())
            profile = auth.ensure_profile(_print_code)
            manifest = load_manifest(paths)
            info = manifest.find(args.version)
            if info is None:
                raise LaunchError(f"Sürüm bulunamadı: {args.version}")
            from .metadata import load_version

            version_meta = load_version(paths, info)
            command_line = build_command(
                version_meta, profile, paths, settings, client_id=settings.resolved_client_id()
            )
            print("Başlatılıyor:", " ".join(redact(command_line, profile.access_token)))
            process = launch(command_line, paths)
            return process.wait()
    except (AuthError, InstallError, LaunchError) as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nİptal edildi.")
        return 130

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
