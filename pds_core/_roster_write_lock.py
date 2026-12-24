"""Internal exclusive-write coordination for canonical class rosters."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class RosterWriteLockError(RuntimeError):
    """Raised when the internal roster write lock cannot be managed safely."""


class RosterWriteLockConflictError(RosterWriteLockError):
    """Raised when another canonical roster writer already holds the lock."""


def _reject_history_destination(path: Path) -> None:
    """Reserve the entire class ledger, including missing descendants and aliases."""
    def reserved(candidate: Path) -> bool:
        return any(
            part.name.partition(":")[0].rstrip(" .").casefold() == "enrollment_history"
            and part.parent.parent.name.rstrip(" .").casefold() == "classes"
            for part in (candidate, *candidate.parents)
        )

    absolute = path.absolute()
    if reserved(absolute):
        raise RosterWriteLockError("Enrollment history is a reserved destination.")
    # Resolve even a missing leaf via its closest existing ancestor. Never
    # interpret a permission error or redirect loop as proof of absence.
    for part in (absolute, *absolute.parents):
        try:
            resolved = part.resolve(strict=True)
        except FileNotFoundError:
            continue
        except (OSError, RuntimeError) as error:
            raise RosterWriteLockError("Cannot verify writer destination.") from error
        if reserved(resolved.joinpath(absolute.relative_to(part))):
            raise RosterWriteLockError("Enrollment history is a reserved destination.")
        if part != absolute:
            return
        # Even an existing leaf can redirect out of a ledger. Its parent
        # determines where the lock and temporary file would be created.


def guard_class_destination(path: Path) -> None:
    """Check the actual containing directory under its roster lock, including aliases."""
    try:
        name = path.name.rstrip(" .").casefold()
        if ":" in name:
            raise RosterWriteLockError("Alternate streams are unsupported.")
        if name not in {"roster.csv", "class.json"}:
            try:
                name = path.resolve(strict=True).name.casefold()
            except FileNotFoundError:
                return
        if name not in {"roster.csv", "class.json"}:
            return
        (path.parent / "enrollment_history").lstat()
    except FileNotFoundError:
        return
    except (OSError, RuntimeError) as error:
        raise RosterWriteLockError("Cannot exclude enrollment history.") from error
    raise RosterWriteLockError("Enrollment history requires a reviewed operation.")


def roster_write_lock_path(roster_path: str | Path) -> Path:
    """Return the hidden lock path paired with one canonical roster path."""
    return Path(roster_path).parent / ".roster.write.lock"


@contextmanager
def acquire_roster_write_lock(
    roster_path: str | Path,
    *,
    create_parent: bool = False,
) -> Iterator[None]:
    """Exclusively coordinate a canonical class-roster write.

    The lock is intentionally a small internal filesystem primitive. Callers
    are responsible for validating expected roster state while the lock is
    held. Generic roster writes preserve their existing missing-parent error;
    guarded first-import commits may explicitly create the canonical class
    directory before acquiring the lock.
    """
    target_path = Path(roster_path)
    _reject_history_destination(target_path)
    target_dir = target_path.parent
    lock_path = roster_write_lock_path(target_path)

    if create_parent:
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise RosterWriteLockError(
                f"Could not create roster directory {target_dir}: {error}"
            ) from error

    lock_created = False
    try:
        try:
            with lock_path.open("x", encoding="utf-8", newline=""):
                lock_created = True
        except FileExistsError as error:
            raise RosterWriteLockConflictError(
                f"Roster write lock already exists: {lock_path}"
            ) from error
        except OSError as error:
            raise RosterWriteLockError(
                f"Could not acquire roster write lock {lock_path}: {error}"
            ) from error

        yield
    finally:
        if lock_created:
            try:
                lock_path.unlink(missing_ok=True)
            except OSError:
                # Match Core's other lock-file writers: a cleanup failure must
                # not mask the result of the canonical write that already ran.
                pass
