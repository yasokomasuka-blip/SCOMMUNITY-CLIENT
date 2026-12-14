"""Microsoft → Xbox Live → XSTS → Minecraft kimlik doğrulama akışı."""

from __future__ import annotations

import hashlib
import json
import os
import time
import uuid
import webbrowser
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from .config import Paths
from .http import HttpError, NetworkError, get_json, post_form, post_json

if TYPE_CHECKING:
    from .accounts import AccountStore

DEVICE_CODE_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/devicecode"
TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
XBL_URL = "https://user.auth.xboxlive.com/user/authenticate"
XSTS_URL = "https://xsts.auth.xboxlive.com/xsts/authorize"
MC_AUTH_URL = "https://api.minecraftservices.com/authentication/login_with_xbox"
MC_ENTITLEMENTS_URL = "https://api.minecraftservices.com/entitlements/mcstore"
MC_PROFILE_URL = "https://api.minecraftservices.com/minecraft/profile"
SCOPE = "XboxLive.signin offline_access"

_CODE_HINT = Callable[[str, str], None]  # (user_code, verification_uri)


class AuthError(Exception):
    pass


@dataclass
class MinecraftProfile:
    name: str
    uuid: str
    access_token: str
    xuid: str = ""
    expires_at: float = 0.0
    offline: bool = False

    @property
    def valid(self) -> bool:
        return bool(self.access_token) and self.expires_at > time.time() + 120


@dataclass
class Session:
    profile: MinecraftProfile
    refresh_token: str = ""

    @classmethod
    def load(cls, path: Path) -> Session | None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls(
                profile=MinecraftProfile(**data["profile"]),
                refresh_token=data.get("refresh_token", ""),
            )
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self)), encoding="utf-8")
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass

    def clear(self, path: Path) -> None:
        path.unlink(missing_ok=True)


def offline_profile(name: str) -> MinecraftProfile:
    """Microsoft olmadan, yalnızca çevrimdışı/tek oyunculu için profil üretir.

    Resmi sunucular bu oturumu kabul etmez; token boştur.
    """
    clean = name.strip() or "Player"
    digest = bytearray(hashlib.md5(f"OfflinePlayer:{clean}".encode("utf-8")).digest()[:16])
    digest[6] = (digest[6] & 0x0F) | 0x30
    digest[8] = (digest[8] & 0x3F) | 0x80
    return MinecraftProfile(
        name=clean,
        uuid=str(uuid.UUID(bytes=bytes(digest))),
        access_token="",
        xuid="0",
        expires_at=float("inf"),
        offline=True,
    )


class AuthManager:
    def __init__(self, paths: Paths, client_id: str, store: "AccountStore | None" = None):
        self.paths = paths
        self.client_id = client_id.strip()
        self.store = store
        self._session = Session.load(paths.token_file)

    @property
    def profile(self) -> MinecraftProfile | None:
        return self._session.profile if self._session else None

    @property
    def refresh_token(self) -> str:
        return self._session.refresh_token if self._session else ""

    def use(self, uuid: str) -> MinecraftProfile | None:
        """Kayıtlı hesaplardan birine geçer."""
        if not self.store:
            return None
        session = self.store.get(uuid)
        if session is None:
            return None
        self._session = session
        session.save(self.paths.token_file)
        self.store.set_active(uuid)
        return session.profile

    def current(self) -> MinecraftProfile | None:
        if self.profile and self.profile.valid:
            return self.profile
        return None

    def login(self, on_code: _CODE_HINT | None = None) -> MinecraftProfile:
        if not self.client_id:
            raise AuthError(
                "Microsoft Client ID ayarlanmamış. README'deki adımlarla kendi "
                "uygulama kaydını oluşturup client ID'yi ayarla."
            )

        device = post_form(
            DEVICE_CODE_URL,
            {"client_id": self.client_id, "scope": SCOPE},
        )
        user_code = device["user_code"]
        verification_uri = device.get("verification_uri") or device.get("verification_url", "")
        interval = float(device.get("interval", 5))
        deadline = time.time() + float(device.get("expires_in", 900))

        if on_code:
            on_code(user_code, verification_uri)
        try:
            webbrowser.open(verification_uri)
        except Exception:
            pass

        token_data = self._poll(device["device_code"], interval, deadline)
        profile = self._authenticate(token_data["access_token"])
        self._session = Session(
            profile=profile, refresh_token=token_data.get("refresh_token", "")
        )
        self._session.save(self.paths.token_file)
        if self.store:
            self.store.add(profile, self._session.refresh_token)
        return profile

    def _poll(self, device_code: str, interval: float, deadline: float) -> dict:
        while time.time() < deadline:
            time.sleep(interval)
            try:
                return post_form(
                    TOKEN_URL,
                    {
                        "client_id": self.client_id,
                        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                        "device_code": device_code,
                    },
                )
            except HttpError as exc:
                error = _error_code(exc)
                if error == "authorization_pending":
                    continue
                if error == "slow_down":
                    interval += 5
                    continue
                if error in ("expired_token", "bad_verification_code"):
                    raise AuthError("Giriş kodu süresi doldu. Yeniden dene.") from exc
                if error == "authorization_declined":
                    raise AuthError("Giriş reddedildi.") from exc
                raise AuthError(f"Microsoft girişi başarısız: {exc}") from exc
            except NetworkError as exc:
                raise AuthError(f"Ağ hatası: {exc}") from exc
        raise AuthError("Giriş süresi doldu (15 dakika). Yeniden dene.")

    def refresh(self) -> MinecraftProfile | None:
        if not self._session or not self._session.refresh_token or not self.client_id:
            return None
        try:
            token_data = post_form(
                TOKEN_URL,
                {
                    "client_id": self.client_id,
                    "grant_type": "refresh_token",
                    "refresh_token": self._session.refresh_token,
                    "scope": SCOPE,
                },
            )
        except (HttpError, NetworkError):
            return None
        profile = self._authenticate(token_data["access_token"])
        self._session = Session(
            profile=profile,
            refresh_token=token_data.get("refresh_token") or self._session.refresh_token,
        )
        self._session.save(self.paths.token_file)
        if self.store:
            self.store.add(profile, self._session.refresh_token)
        return profile

    def ensure_profile(self, on_code: _CODE_HINT | None = None) -> MinecraftProfile:
        profile = self.current()
        if profile and profile.offline:
            return profile
        profile = profile or self.refresh()
        if profile:
            return profile
        return self.login(on_code)

    def logout(self) -> None:
        self._session.clear(self.paths.token_file)
        if self.store and self._session:
            self.store.set_active("")
        self._session = None

    def _authenticate(self, msa_token: str) -> MinecraftProfile:
        xbl_token, uhs = _xbox_live(msa_token)
        xsts_token = _xsts(xbl_token)
        mc = post_json(
            MC_AUTH_URL,
            {"identityToken": f"XBL3.0 x={uhs};{xsts_token}"},
        )
        access_token = mc["access_token"]
        _check_entitlement(access_token)
        profile_data = get_json(
            MC_PROFILE_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        raw_id = profile_data.get("id") or mc.get("username")
        dashed = str(uuid.UUID(str(raw_id)))
        xui = _jwt_claims(xsts_token).get("DisplayClaims", {}).get("xui", [{}])[0]
        return MinecraftProfile(
            name=profile_data.get("name", "Player"),
            uuid=dashed,
            access_token=access_token,
            xuid=xui.get("xuid", ""),
            expires_at=time.time() + float(mc.get("expires_in", 86400)),
        )


def _jwt_claims(token: str) -> dict:
    """JWT'nin payload bölümünü okur (imza doğrulaması yapılmaz)."""
    import base64

    parts = token.split(".")
    if len(parts) < 2:
        return {}
    payload = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        data = json.loads(base64.urlsafe_b64decode(payload.encode("ascii")))
    except (ValueError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def _error_code(exc: HttpError) -> str:
    try:
        data = json.loads(exc.message)
        if isinstance(data, dict):
            return str(data.get("error", ""))
    except (ValueError, TypeError):
        pass
    return ""


def _xbox_live(msa_token: str) -> tuple[str, str]:
    try:
        data = post_json(
            XBL_URL,
            {
                "AuthMethod": "Msa",
                "SiteName": "user.login.xboxlive.com",
                "RelyingParty": "http://auth.xboxlive.com",
                "TokenType": "JWT",
                "Properties": {"AuthToken": msa_token},
            },
        )
    except HttpError as exc:
        raise AuthError(f"Xbox Live girişi başarısız: {exc}") from exc
    except NetworkError as exc:
        raise AuthError(f"Ağ hatası: {exc}") from exc
    try:
        uhs = data["DisplayClaims"]["xui"][0]["uhs"]
        return data["Token"], uhs
    except (KeyError, IndexError, TypeError) as exc:
        raise AuthError("Xbox Live yanıtı beklenmedik biçimde.") from exc


def _xsts(xbl_token: str) -> str:
    try:
        data = post_json(
            XSTS_URL,
            {
                "Properties": {"Sandbox": "RETAIL", "UserTokens": [xbl_token]},
                "RelyingParty": "rp://api.minecraftservices.com/",
                "TokenType": "JWT",
            },
        )
    except HttpError as exc:
        code = _xerr_code(exc)
        if code == 2148916233:
            raise AuthError("Bu Microsoft hesabının Xbox profili bulunmuyor.") from exc
        if code == 2148916238:
            raise AuthError("Bu bir çocuk hesabı; yetişkin onayı gerekiyor.") from exc
        raise AuthError(f"XSTS yetkilendirmesi başarısız: {exc}") from exc
    except NetworkError as exc:
        raise AuthError(f"Ağ hatası: {exc}") from exc
    try:
        return data["Token"]
    except KeyError as exc:
        raise AuthError("XSTS yanıtı beklenmedik biçimde.") from exc


def _xerr_code(exc: HttpError) -> int:
    try:
        data = json.loads(exc.message)
        return int(data.get("XErr", 0))
    except (ValueError, TypeError, AttributeError):
        return 0


def _check_entitlement(access_token: str) -> None:
    try:
        get_json(MC_ENTITLEMENTS_URL, headers={"Authorization": f"Bearer {access_token}"})
    except HttpError as exc:
        if exc.status == 403:
            raise AuthError("Bu Microsoft hesabında Minecraft Java Edition bulunmuyor.") from exc
        raise AuthError(f"Lisans kontrolü başarısız: {exc}") from exc
    except NetworkError as exc:
        raise AuthError(f"Ağ hatası: {exc}") from exc
