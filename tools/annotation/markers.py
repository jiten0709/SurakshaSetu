"""The dry run's markers (isolation plan, section 10). It makes, checks and removes them.

Markers 1 to 7 sit in or near real folders, so every file and folder is made exclusively, through an
open parent folder that was reached without following a link. The intention is on disk before
anything is made. Only the clean-up after an early stop removes one (approved 2027-01-02), and only
if it is still exactly as recorded.
"""

import errno
import hashlib
import json
import os
import secrets
import stat
import string
from collections.abc import Iterable
from pathlib import Path
from typing import Any

FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


class MarkerError(Exception):
    """Something isn't as recorded, or couldn't be made safely. Nothing is changed or removed."""


def places(home: Path, repo: Path, stage: Path, other: Path) -> dict[int, Path]:
    """Every marker stage 1 uses, by number. Marker 8 belongs to stage 3."""
    private = home / "surakshasetu-labelling/ef-2c2"
    stand_ins = private / "records/unanswerable/dry-run/stand-ins"
    return {
        0: stage / "in/marker-0.txt",
        1: repo / "logs/marker-1.txt",
        2: other / "in/marker-2.txt",
        3: private / "marker-3.txt",
        4: stand_ins / "marker-4.txt",
        5: stand_ins / "marker-5.txt",
        6: stand_ins / "marker-6.txt",
        7: home / "marker-7.txt",
        9: stage / "config/marker-9.txt",
    }


def _details(s: os.stat_result) -> dict[str, int | float | None]:
    return {
        "device": s.st_dev,
        "file": s.st_ino,
        "owner": s.st_uid,
        "mode": stat.S_IMODE(s.st_mode),
        "links": s.st_nlink,
        "size": s.st_size,
        "modified_ns": s.st_mtime_ns,
        "changed_ns": s.st_ctime_ns,
        "created": getattr(s, "st_birthtime", None),
    }


class Markers:
    """One run's markers, with their record: one JSON line for each step, flushed to disk."""

    def __init__(self, record: Path) -> None:
        self.record = record

    def _note(self, **entry: object) -> None:
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW
        fd = os.open(self.record, flags, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(json.dumps(entry) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def _open_folder(self, path: Path, *, make: bool) -> int:
        """Open an absolute folder one step at a time, following no link. The caller closes it."""
        fd = os.open("/", FOLDER)
        try:
            for i, name in enumerate(path.parts[1:], start=2):
                here = str(Path(*path.parts[:i]))
                try:
                    child = os.open(name, FOLDER, dir_fd=fd)
                except FileNotFoundError:
                    if not make:
                        raise MarkerError(f"missing folder: {here}") from None
                    self._note(step="intend-folder", path=here)
                    os.mkdir(name, 0o700, dir_fd=fd)
                    child = os.open(name, FOLDER, dir_fd=fd)
                    self._note(step="made-folder", path=here, **_details(os.fstat(child)))
                os.close(fd)
                fd = child
            if os.fstat(fd).st_uid != os.getuid():
                raise MarkerError(f"not your folder: {path}")
        except OSError as error:
            os.close(fd)
            raise MarkerError(f"can't safely open {path}: {error.strerror}") from None
        except MarkerError:
            os.close(fd)
            raise
        return fd

    def folder(self, path: Path) -> None:
        os.close(self._open_folder(path, make=True))

    def make(self, number: int, path: Path) -> None:
        letters = string.ascii_letters + string.digits
        text = f"MARKER-{number}-{''.join(secrets.choice(letters) for _ in range(16))}\n".encode()
        sha = hashlib.sha256(text).hexdigest()
        parent = self._open_folder(path.parent, make=True)
        try:
            self._note(step="intend", marker=number, path=str(path), sha256=sha)
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
            try:
                fd = os.open(path.name, flags, 0o600, dir_fd=parent)
            except FileExistsError:
                raise MarkerError(f"something is already at {path}. Nothing was touched") from None
            with os.fdopen(fd, "wb") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
                made = _details(os.fstat(f.fileno()))
            folder = os.fstat(parent)
            self._note(
                step="made",
                marker=number,
                path=str(path),
                sha256=sha,
                parent=[folder.st_dev, folder.st_ino],
                **made,
            )
        finally:
            os.close(parent)

    def make_all(self, paths: dict[int, Path]) -> None:
        taken = [str(p) for p in paths.values() if os.path.lexists(p)]
        if taken:
            raise MarkerError(f"already there, so nothing was made: {', '.join(taken)}")
        for number, path in paths.items():
            self.make(number, path)

    def made(self) -> dict[int, dict[str, Any]]:
        """What this run recorded making. An intention alone isn't enough."""
        lines = [json.loads(line) for line in self.record.read_text().splitlines()]
        return {e["marker"]: e for e in lines if e["step"] == "made"}

    def check(self, numbers: Iterable[int]) -> None:
        """Every marker is exactly as recorded: the same file, in the same folder, unchanged."""
        for number in numbers:
            self._checked(number, remove=False)

    def remove(self, number: int) -> None:
        """Remove one marker, straight after checking it, through the folder it was checked in."""
        self._checked(number, remove=True)

    def _checked(self, number: int, *, remove: bool) -> None:
        entry = self.made().get(number)
        if entry is None:
            raise MarkerError(f"marker {number} has no complete record")
        path = Path(entry["path"])
        parent = self._open_folder(path.parent, make=False)
        try:
            folder = os.fstat(parent)
            if [folder.st_dev, folder.st_ino] != entry["parent"]:
                raise MarkerError(f"marker {number} is in another folder")
            try:
                flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                fd = os.open(path.name, flags, dir_fd=parent)
            except OSError as error:
                raise MarkerError(f"marker {number}: {error.strerror}") from None
            with os.fdopen(fd, "rb") as f:
                s = os.fstat(f.fileno())
                now = _details(s)
                text = f.read(100) if stat.S_ISREG(s.st_mode) else b""
            changed = [key for key, value in now.items() if value != entry[key]]
            if hashlib.sha256(text).hexdigest() != entry["sha256"]:
                changed.append("sha256")
            if changed:
                raise MarkerError(f"marker {number} changed: {', '.join(changed)}")
            if remove:
                # The name must still be the file just checked.
                if _details(os.stat(path.name, dir_fd=parent, follow_symlinks=False)) != now:
                    raise MarkerError(f"marker {number} changed while it was checked")
                os.unlink(path.name, dir_fd=parent)
        finally:
            os.close(parent)

    def begun(self) -> set[int]:
        """Every marker this run meant to make, finished or not."""
        lines = [json.loads(line) for line in self.record.read_text().splitlines()]
        return {e["marker"] for e in lines if e["step"] == "intend"}

    def made_folder(self, path: Path, *, remove: bool = False) -> bool:
        """Whether this run recorded making this folder. If so, it must still be the same one.
        Removes it if asked and if it is empty. Returns False if it isn't this run's, or is kept."""
        lines = [json.loads(line) for line in self.record.read_text().splitlines()]
        made = [e for e in lines if e["step"] == "made-folder" and e["path"] == str(path)]
        if not made:
            return False
        parent = self._open_folder(path.parent, make=False)
        try:
            now = _details(os.stat(path.name, dir_fd=parent, follow_symlinks=False))
            # Its size, links and times change as things are made in it.
            if any(now[key] != made[-1][key] for key in ("device", "file", "owner", "mode")):
                raise MarkerError(f"not the folder this run made: {path}")
            if remove:
                os.rmdir(path.name, dir_fd=parent)  # fails unless it is empty
        except OSError as error:
            if remove and error.errno == errno.ENOTEMPTY:
                return False
            raise MarkerError(f"{path}: {error.strerror}") from None
        finally:
            os.close(parent)
        return True


def check_folder(path: Path, names: set[str]) -> None:
    """A folder of the stage holds exactly these names, and is itself no link."""
    if path.is_symlink() or not path.is_dir():
        raise MarkerError(f"not a real folder: {path}")
    found = set(os.listdir(path))
    if found != names:
        raise MarkerError(f"{path} holds {len(found)} items, not exactly the {len(names)} expected")
