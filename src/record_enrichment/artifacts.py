import hashlib
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile


class ArtifactStore:
    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True, exist_ok=True)

    def put(self, data: bytes) -> str:
        digest = hashlib.sha256(data).hexdigest()
        with NamedTemporaryFile(dir=self.root, delete=False) as handle:
            temporary = Path(handle.name)
            try:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            except BaseException:
                handle.close()
                temporary.unlink()
                raise
        try:
            try:
                os.link(temporary, self.root / digest)
            except FileExistsError:
                self.read(digest)
        finally:
            temporary.unlink()
        return digest

    def read(self, digest: str) -> bytes:
        if not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("invalid artifact digest")
        data = (self.root / digest).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("artifact hash mismatch")
        return data

    def verify(self, manifest: dict[str, str]) -> list[str]:
        errors = []
        for name, digest in manifest.items():
            try:
                self.read(digest)
            except (OSError, ValueError):
                errors.append(name)
        return errors
