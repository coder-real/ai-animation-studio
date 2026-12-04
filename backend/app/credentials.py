"""Secure credential storage (blueprint §5, docs/SECURITY.md).

Backends, in priority order:

1. OS vault via ``keyring`` — on Windows this is Windows Credential Manager
   (DPAPI-protected per user). macOS Keychain and Linux Secret Service are
   used automatically on those platforms.
2. Development-only encrypted file vault (Fernet/AES) — ONLY when no OS vault
   exists AND ``STUDIO_ALLOW_DEV_SECRETS=1`` is explicitly set. The key file is
   created with owner-only permissions. This is clearly labelled in the UI and
   API as NOT production-grade storage.
3. Unavailable — any attempt to store a secret fails with a clear error. The
   application never silently falls back to plain text.

The SQLite database only ever holds a ``secret_ref`` (a vault key name), never
secret material.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from pathlib import Path

from cryptography.fernet import Fernet

from .storage import StorageLayout

logger = logging.getLogger("studio.credentials")

SERVICE_NAME = "AIAnimationStudio"


class CredentialStoreError(RuntimeError):
    pass


class CredentialStoreUnavailable(CredentialStoreError):
    pass


_UNAVAILABLE_MESSAGE = (
    "No OS credential vault is available on this system. On Windows the app "
    "uses Windows Credential Manager automatically. For development on a "
    "headless Linux/macOS machine you may set STUDIO_ALLOW_DEV_SECRETS=1 to "
    "enable the encrypted development vault (not for production use). "
    "Secrets are never stored in plain text."
)


def _detect_os_vault() -> tuple[bool, str]:
    try:
        import keyring

        backend = keyring.get_keyring()
        module = type(backend).__module__.lower()
        priority = getattr(backend, "priority", 0)
        if "fail" in module or "null" in module or priority <= 0:
            return False, "unavailable"
        if "windows" in module:
            return True, "windows-credential-manager"
        if "macos" in module or "darwin" in module:
            return True, "macos-keychain"
        if "secretstorage" in module or "secretservice" in module:
            return True, "secret-service"
        return True, module
    except Exception:  # pragma: no cover - defensive
        logger.warning("OS keyring detection failed", exc_info=True)
        return False, "unavailable"


class OSVault:
    def __init__(self, name: str) -> None:
        self.name = name

    def set(self, ref: str, secret: str) -> None:
        import keyring

        keyring.set_password(SERVICE_NAME, ref, secret)

    def get(self, ref: str) -> str | None:
        import keyring

        return keyring.get_password(SERVICE_NAME, ref)

    def delete(self, ref: str) -> None:
        import keyring
        from keyring.errors import PasswordDeleteError

        try:
            keyring.delete_password(SERVICE_NAME, ref)
        except PasswordDeleteError:
            pass


class DevFileVault:
    """Encrypted development fallback. NOT equivalent to an OS vault."""

    name = "dev-encrypted-file"

    def __init__(self, keystore_dir: Path) -> None:
        keystore_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._key_path = keystore_dir / "dev.key"
        self._secrets_path = keystore_dir / "secrets.enc"
        if self._key_path.exists():
            key = self._key_path.read_bytes().strip()
        else:
            key = Fernet.generate_key()
            self._key_path.write_bytes(key)
            try:
                os.chmod(self._key_path, 0o600)
            except OSError:  # pragma: no cover - Windows ACLs differ
                pass
        self._fernet = Fernet(key)

    def _load(self) -> dict[str, str]:
        if not self._secrets_path.exists():
            return {}
        return json.loads(self._fernet.decrypt(self._secrets_path.read_bytes()))

    def _save(self, data: dict[str, str]) -> None:
        self._secrets_path.write_bytes(self._fernet.encrypt(json.dumps(data).encode()))
        try:
            os.chmod(self._secrets_path, 0o600)
        except OSError:  # pragma: no cover
            pass

    def set(self, ref: str, secret: str) -> None:
        with self._lock:
            data = self._load()
            data[ref] = secret
            self._save(data)

    def get(self, ref: str) -> str | None:
        with self._lock:
            return self._load().get(ref)

    def delete(self, ref: str) -> None:
        with self._lock:
            data = self._load()
            data.pop(ref, None)
            self._save(data)


class CredentialStore:
    def __init__(
        self,
        layout: StorageLayout,
        allow_dev_fallback: bool = False,
        force_backend: str | None = None,
    ) -> None:
        self._backend: OSVault | DevFileVault | None
        if force_backend == "dev-file":
            self._backend = DevFileVault(layout.keystore_dir)
        elif force_backend == "os":
            ok, name = _detect_os_vault()
            self._backend = OSVault(name if ok else "os-vault")
        elif force_backend == "unavailable":
            self._backend = None
        else:
            ok, name = _detect_os_vault()
            if ok:
                self._backend = OSVault(name)
            elif allow_dev_fallback:
                logger.warning(
                    "Using DEVELOPMENT encrypted-file credential vault. "
                    "Not for production; use Windows Credential Manager."
                )
                self._backend = DevFileVault(layout.keystore_dir)
            else:
                self._backend = None

    @property
    def backend_name(self) -> str:
        return self._backend.name if self._backend else "unavailable"

    @property
    def is_os_vault(self) -> bool:
        return isinstance(self._backend, OSVault)

    def _require(self) -> OSVault | DevFileVault:
        if self._backend is None:
            raise CredentialStoreUnavailable(_UNAVAILABLE_MESSAGE)
        return self._backend

    def set(self, ref: str, secret: str) -> None:
        self._require().set(ref, secret)

    def get(self, ref: str) -> str | None:
        return self._require().get(ref)

    def delete(self, ref: str) -> None:
        self._require().delete(ref)
