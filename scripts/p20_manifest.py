"""Generate and verify a SHA-256 integrity manifest for the restored tree."""
import hashlib
import json
import os
import sys


def walk(root):
    entries = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            size = os.path.getsize(full)
            h = hashlib.sha256()
            with open(full, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            entries.append({"path": rel, "size": size, "sha256": h.hexdigest()})
    return entries


def main():
    root = sys.argv[1]
    manifest_path = sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else "generate"
    if mode == "generate":
        entries = walk(root)
        manifest = {
            "root": os.path.basename(root),
            "file_count": len(entries),
            "total_bytes": sum(e["size"] for e in entries),
            "files": entries,
        }
        with open(manifest_path, "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=1, sort_keys=True)
        print(f"manifest: {len(entries)} files, {manifest['total_bytes']} bytes -> {manifest_path}")
    else:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
        current = {e["path"]: e for e in walk(root)}
        recorded = {e["path"]: e for e in manifest["files"]}
        missing = sorted(set(recorded) - set(current))
        extra = sorted(set(current) - set(recorded))
        mismatch = [
            p for p in recorded
            if p in current and (current[p]["sha256"] != recorded[p]["sha256"]
                                 or current[p]["size"] != recorded[p]["size"])
        ]
        ok = not missing and not extra and not mismatch and len(current) == manifest["file_count"]
        print(f"verify: recorded={len(recorded)} current={len(current)} "
              f"missing={len(missing)} extra={len(extra)} mismatch={len(mismatch)}")
        if missing:
            print("  missing:", missing[:5])
        if extra:
            print("  extra:", extra[:5])
        if mismatch:
            print("  mismatch:", mismatch[:5])
        print("MANIFEST_INTEGRITY:", "PASS" if ok else "FAIL")
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
