"""Offline operator controls. Stop application processes before using these commands."""

import argparse
import hashlib
import io
import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

from backend.app import config, protected_storage as protected
from backend.app.database import SCHEMA_VERSION, get_connection, initialize_database
from backend.app.services.analysis_service import analysis_from_storage


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_filename(filename):
    if (
        not isinstance(filename, str) or not filename.endswith(".pdf")
        or any(char in filename for char in "/\\:\0") or filename in {".", ".."}
    ):
        raise ValueError("Unsafe report filename in stored metadata.")
    return filename


def validate(image, files):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.deserialize(image)
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Database integrity check failed.")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Database foreign-key integrity check failed.")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version > SCHEMA_VERSION:
            raise ValueError("Backup uses an unsupported future schema.")
        for row in db.execute("SELECT * FROM cases"):
            case = analysis_from_storage(dict(row))
            if case["evidence_sha256"] and digest(case["original_content"].encode()) != case["evidence_sha256"]:
                raise ValueError(f"Evidence integrity failed for case {case['case_id']}.")
        expected = set()
        for row in db.execute("SELECT * FROM reports"):
            name = safe_filename(row["filename"])
            expected.add(name)
            if name not in files or digest(files[name]) != row["content_sha256"]:
                raise ValueError(f"Report integrity failed for report {row['report_id']}.")
        # Pending retention garbage is intentionally excluded from backups.
        if set(files) != expected:
            raise ValueError("Unexpected report files in backup.")


def snapshot():
    """SQLite backup API takes a consistent image including committed WAL data."""
    with get_connection() as source, closing(sqlite3.connect(":memory:")) as target:
        source.backup(target)
        # SQLite backup preserves the WAL header even for an in-memory target.
        # Serialized images cannot use external WAL sidecars. The backup API has
        # already copied every committed page, so mark the standalone image as
        # rollback-journal format before deserialization.
        data = bytearray(target.serialize())
        data[18:20] = b"\x01\x01"
        image = bytes(data)
        target.row_factory = sqlite3.Row
        files = {}
        for row in target.execute("SELECT filename FROM reports"):
            name = safe_filename(row["filename"])
            path = Path(config.REPORTS_DIR) / name
            if path.is_symlink():
                raise ValueError("Report symlinks cannot be backed up.")
            files[name] = protected.read(path)
    validate(image, files)
    return image, files


def backup(destination):
    if destination.exists():
        raise ValueError("Backup destination already exists.")
    image, files = snapshot()
    members = {"database.sqlite3": image, **{f"reports/{name}": data for name, data in files.items()}}
    manifest = {
        "format": 1, "created_at": datetime.now(timezone.utc).isoformat(),
        "checksums": {name: digest(data) for name, data in members.items()},
    }
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
        archive.writestr("manifest.json", json.dumps(manifest, sort_keys=True))
    destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Exclusive creation prevents an operator typo from replacing a backup.
    data = protected.seal(output.getvalue())
    descriptor = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        destination.unlink(missing_ok=True)
        raise


def unpack(source):
    with ZipFile(io.BytesIO(protected.unseal(source.read_bytes()))) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate backup members.")
        manifest = json.loads(archive.read("manifest.json"))
        if manifest["format"] != 1 or set(names) != set(manifest["checksums"]) | {"manifest.json"}:
            raise ValueError("Backup manifest does not match archive.")
        members = {name: archive.read(name) for name in manifest["checksums"]}
        if any(digest(data) != manifest["checksums"][name] for name, data in members.items()):
            raise ValueError("Backup checksum verification failed.")
    image = members.pop("database.sqlite3")
    files = {}
    for name, data in members.items():
        if not name.startswith("reports/"):
            raise ValueError("Unexpected backup member.")
        files[safe_filename(name[len("reports/"):])] = data
    validate(image, files)
    return image, files


def write_destination(destination, image, files, key=None):
    if destination.exists():
        raise ValueError("Restore/migration requires a new destination.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".r-", dir=destination.parent) as temporary:
        stage = Path(temporary) / "s"
        stage.mkdir(mode=0o700)
        (stage / "reports").mkdir(mode=0o700)
        protected.atomic_write(stage / "cases.sqlite3", protected.seal(image, key))
        for name, data in files.items():
            protected.atomic_write(stage / "reports" / name, protected.seal(data, key))
        # Destination becomes visible only after every file has been written.
        stage.rename(destination)


def retention(days, execute):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    with get_connection() as db:
        cases = [row["case_id"] for row in db.execute("SELECT case_id, created_at FROM cases")
                 if datetime.fromisoformat(row["created_at"]) < cutoff]
        files = []
        for case_id in cases:
            files.extend(safe_filename(row["filename"]) for row in db.execute(
                "SELECT filename FROM reports WHERE case_id=?", (case_id,)
            ))
        print(json.dumps({"eligible_case_ids": cases, "report_files": files, "execute": execute}))
        if not execute:
            return
        for name in files:
            db.execute("INSERT OR IGNORE INTO retention_cleanup VALUES (?)", (name,))
        for case_id in cases:
            db.execute("UPDATE cases SET analysis_attempt_id=NULL WHERE case_id=?", (case_id,))
            for table in ("reports", "evidence_events", "analysis_attempts", "cases"):
                db.execute(f"DELETE FROM {table} WHERE case_id=?", (case_id,))
    # Deletion intent and record removal commit together before file deletion.
    with get_connection() as db:
        names = [row[0] for row in db.execute("SELECT filename FROM retention_cleanup")]
    for name in names:
        path = Path(config.REPORTS_DIR) / safe_filename(name)
        if path.is_symlink():
            raise ValueError("Refusing retention deletion of a symlink.")
        path.unlink(missing_ok=True)
        with get_connection() as db:
            db.execute("DELETE FROM retention_cleanup WHERE filename=?", (name,))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("initialize")
    for command in ("backup", "restore", "migrate", "rotate"):
        cmd = sub.add_parser(command)
        cmd.add_argument("destination", type=Path)
        if command == "restore":
            cmd.add_argument("--source", required=True, type=Path)
    cmd = sub.add_parser("retention")
    cmd.add_argument("--days", type=int, default=None)
    cmd.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)
    try:
        protected.cipher()  # Operator controls always require an encryption key.
        if args.command == "initialize":
            initialize_database()
        elif args.command == "backup":
            backup(args.destination)
        elif args.command == "restore":
            write_destination(args.destination, *unpack(args.source))
        elif args.command in {"migrate", "rotate"}:
            image, files = snapshot()
            key = None
            if args.command == "rotate":
                import os
                key = os.getenv("SCAMSHIELD_NEW_STORAGE_KEY", "")
                protected.cipher(key)
            write_destination(args.destination, image, files, key)
        else:
            days = args.days if args.days is not None else int(config.RETENTION_DAYS or 0)
            if days <= 0:
                raise ValueError("Retention is disabled. Supply a positive --days value.")
            retention(days, args.execute)
    except (OSError, ValueError, KeyError, BadZipFile, sqlite3.Error,
            protected.StorageProtectionError) as error:
        parser.exit(1, f"Storage operation failed ({type(error).__name__}). Check keys, metadata and storage.\n")


if __name__ == "__main__":
    main()
