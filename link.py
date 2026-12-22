import sys
from pathlib import Path


def link(src:Path, dest:Path) -> None:
    for source in src.iterdir():
        if not source.is_dir() or source.name.startswith("."):
            continue
    
        target = dest / source.name
        if target.is_symlink() or target.exists():
            print(f"Skip {target.name} (already exist)")
            continue

        target.symlink_to(source)
        print(f"Linked {target.name}")

def unlink(src:Path, dest:Path):
    for target in dest.glob("*"):
        if target.is_symlink() and target.readlink().parent == src:
            target.unlink()
            print(f"Removed {target.name}")


if __name__ == "__main__":
    src = Path(Path(__file__).resolve().parent)
    dest = Path(sys.argv[1])

    link(src, dest)
