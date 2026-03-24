import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox


VIDEO_EXTENSIONS = {
    ".mkv",
    ".mp4",
    ".mov",
    ".avi",
    ".webm",
    ".m4v",
    ".ts",
    ".mts",
    ".m2ts",
}


def pick_input_folder() -> Path | None:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    folder = filedialog.askdirectory(title="入力フォルダを選択")
    root.destroy()
    return Path(folder) if folder else None


def process_videos(input_dir: Path) -> int:
    output_dir = input_dir / "out"
    output_dir.mkdir(exist_ok=True)

    count = 0
    for path in input_dir.iterdir():
        if not path.is_file():
            continue
        if path.suffix.lower() not in VIDEO_EXTENSIONS:
            continue

        output_path = output_dir / path.name
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(path),
            "-map",
            "0:a",
            "-map",
            "0:v",
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            str(output_path),
        ]

        print("Running:", " ".join(cmd))
        result = subprocess.run(cmd)
        if result.returncode != 0:
            print(f"Failed: {path.name}")
            continue

        count += 1
        print(f"Done: {path.name} -> {output_path}")

    return count


def main() -> None:
    input_dir = pick_input_folder()
    if input_dir is None:
        return

    if not input_dir.exists() or not input_dir.is_dir():
        messagebox.showerror("エラー", "有効なフォルダが選択されませんでした。")
        return

    processed = process_videos(input_dir)
    messagebox.showinfo("完了", f"{processed} 件の動画を処理しました。")


if __name__ == "__main__":
    main()
