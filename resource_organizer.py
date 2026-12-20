
from pathlib import Path
import argparse
import shutil

CATEGORIES = {
    "PDFs": [".pdf"],
    "Documents": [".doc", ".docx", ".txt"],
    "Presentations": [".ppt", ".pptx"],
    "Spreadsheets": [".xls", ".xlsx", ".csv"],
    "Images": [".jpg", ".jpeg", ".png"],
}

def organize(folder, apply_changes=False):
    folder = Path(folder).expanduser().resolve()

    if not folder.is_dir():
        print("Error: Folder does not exist.")
        return

    for file in folder.iterdir():
        if not file.is_file():
            continue

        category = next(
            (name for name, extensions in CATEGORIES.items()
             if file.suffix.lower() in extensions),
            "Other"
        )

        destination = folder / category / file.name

        if apply_changes:
            destination.parent.mkdir(exist_ok=True)
            if destination.exists():
                print(f"Skipped duplicate: {file.name}")
                continue
            shutil.move(str(file), str(destination))
            print(f"Moved: {file.name} -> {category}")
        else:
            print(f"Would move: {file.name} -> {category}")

    if not apply_changes:
        print("\nPreview only. Run with --apply to move files.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Organize student resources by file type."
    )
    parser.add_argument("folder", help="Folder containing your files")
    parser.add_argument(
        "--apply", action="store_true",
        help="Actually move files instead of previewing"
    )

    args = parser.parse_args()
    organize(args.folder, args.apply)
