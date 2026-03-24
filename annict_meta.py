from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

import tkinter as tk
from tkinter import filedialog

try:
    import requests
except ModuleNotFoundError as exc:  # pragma: no cover - dependency check
    raise SystemExit(
        "The requests library is required. Install it with: pip install requests"
    ) from exc


API_BASE_URL = "https://api.annict.com/v1"
REQUEST_TIMEOUT = 30
EPISODES_PER_PAGE = 50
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


@dataclass(frozen=True)
class SearchWork:
    annict_id: int
    title: str
    title_en: str | None
    title_kana: str | None
    season_name_text: str | None
    watchers_count: int | None


@dataclass(frozen=True)
class Episode:
    number: int | None
    number_text: str | None
    sort_number: int | None
    title: str | None


@dataclass(frozen=True)
class WorkDetail:
    annict_id: int
    title: str
    episodes: list[Episode]


@dataclass(frozen=True)
class RenamePlan:
    source: Path
    target: Path
    episode_number: str
    episode_title: str



def rest_request(token: str, path: str, params: dict[str, object] | None = None) -> dict:
    query: dict[str, object] = {"access_token": token}
    if params:
        for key, value in params.items():
            if value is None:
                continue
            query[key] = value

    try:
        response = requests.get(
            f"{API_BASE_URL}{path}",
            params=query,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else None
        if status == 403:
            raise RuntimeError(
                "Annict API が 403 を返しました。アクセストークンが無効、期限切れ、"
                "または必要なスコープが不足している可能性があります。"
            ) from exc
        raise RuntimeError(f"Annict API エラー: HTTP {status}") from exc
    except requests.RequestException as exc:
        raise RuntimeError(f"Annict API に接続できませんでした: {exc}") from exc

    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError("Annict API の応答形式が想定外でした。")
    return payload


def get_access_token() -> str:
    token = os.environ.get("ANNICT_ACCESS_TOKEN", "").strip()
    if token:
        return token

    token = input("Annict access token: ").strip()
    if not token:
        raise RuntimeError("ANNICT_ACCESS_TOKEN が設定されていません。")
    return token


def choose_folder() -> Optional[Path]:
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    folder = filedialog.askdirectory(title="動画フォルダを選択")
    root.destroy()
    return Path(folder) if folder else None


def sanitize_filename_part(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r'[\\/:*?"<>|]', "_", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def safe_episode_title(title: str | None) -> str:
    value = sanitize_filename_part(title or "無題")
    return value or "無題"


def normalize_episode_number_value(value: int | float | str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, int):
        return f"{value:02d}"
    if isinstance(value, float):
        if value.is_integer():
            return f"{int(value):02d}"
        return str(value)
    text = str(value).strip()
    if not text:
        return None
    if text.isdigit():
        return f"{int(text):02d}"
    return sanitize_filename_part(text)


def episode_number_key(value: int | float | str | None) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    text = str(value).strip()
    return int(text) if text.isdigit() else None


def format_episode_number(
    number: int | float | str | None,
    number_text: str | None,
    sort_number: int | float | str | None,
) -> str:
    normalized_number = normalize_episode_number_value(number)
    if normalized_number:
        return normalized_number
    normalized_sort_number = normalize_episode_number_value(sort_number)
    if normalized_sort_number:
        return normalized_sort_number
    if number_text:
        return sanitize_filename_part(number_text)
    return ""


def search_works(token: str, title: str) -> list[SearchWork]:
    data = rest_request(
        token,
        "/works",
        {
            "filter_title": title,
            "sort_watchers_count": "desc",
            "per_page": 50,
        },
    )
    nodes = data.get("works", [])

    works: list[SearchWork] = []
    for node in nodes:
        if not node:
            continue
        works.append(
            SearchWork(
                annict_id=int(node["id"]),
                title=str(node["title"]),
                title_en=node.get("title_en"),
                title_kana=node.get("title_kana"),
                season_name_text=node.get("season_name_text"),
                watchers_count=node.get("watchers_count"),
            )
        )
    return works


def select_work(works: list[SearchWork]) -> SearchWork:
    if not works:
        raise RuntimeError("該当するアニメタイトルが見つかりませんでした。")

    print("\n検索結果:")
    for index, work in enumerate(works, start=1):
        extra = []
        if work.season_name_text:
            extra.append(work.season_name_text)
        if work.title_en and work.title_en != work.title:
            extra.append(work.title_en)
        if work.title_kana and work.title_kana != work.title:
            extra.append(work.title_kana)
        suffix = f" ({' / '.join(extra)})" if extra else ""
        print(f"{index:>2}. {work.title}{suffix}")

    while True:
        choice = input("選択番号を入力してください: ").strip()
        if not choice.isdigit():
            print("番号で入力してください。")
            continue
        index = int(choice)
        if 1 <= index <= len(works):
            return works[index - 1]
        print("範囲外です。")


def fetch_work_detail(token: str, annict_id: int) -> WorkDetail:
    episodes: list[Episode] = []
    work_title = None
    page = 1
    while True:
        data = rest_request(
            token,
            "/episodes",
        {
            "filter_work_id": annict_id,
            "sort_sort_number": "asc",
            "per_page": EPISODES_PER_PAGE,
            "page": page,
        },
    )
        nodes = data.get("episodes", [])
        if not nodes:
            break

        for item in nodes:
            if not item:
                continue
            work = item.get("work") or {}
            if work_title is None:
                work_title = work.get("title")
            episodes.append(
                Episode(
                    number=item.get("number"),
                    number_text=item.get("number_text"),
                    sort_number=item.get("sort_number"),
                    title=item.get("title"),
                )
            )

        if len(nodes) < EPISODES_PER_PAGE:
            break
        page += 1

    if not episodes:
        raise RuntimeError("選択した作品の詳細を取得できませんでした。")

    return WorkDetail(
        annict_id=annict_id,
        title=str(work_title or ""),
        episodes=episodes,
    )


def extract_episode_number(stem: str) -> Optional[int]:
    normalized = unicodedata.normalize("NFKC", stem)

    patterns = [
        r"(?:^|[\s._-])(?:ep|episode|e)\s*0*(\d{1,3})(?:$|[\s._-])",
        r"第\s*0*(\d{1,3})\s*話",
        r"(?:^|[\s._-])s\d{1,2}e0*(\d{1,3})(?:$|[\s._-])",
        r"(?:^|[\s._-])0*(\d{1,3})(?:v\d+)?(?:$|[\s._-])",
    ]
    for pattern in patterns:
        match = re.search(pattern, normalized, flags=re.IGNORECASE)
        if not match:
            continue
        number = int(match.group(1))
        if 1 <= number <= 999:
            return number
    return None


def build_episode_map(episodes: Iterable[Episode]) -> dict[int, Episode]:
    mapping: dict[int, Episode] = {}
    for episode in episodes:
        key = episode_number_key(episode.number)
        if key is None:
            continue
        mapping[key] = episode
    return mapping


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path

    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    index = 2
    while True:
        candidate = parent / f"{stem} ({index}){suffix}"
        if not candidate.exists():
            return candidate
        index += 1


def plan_renames(folder: Path, work: WorkDetail) -> tuple[list[RenamePlan], list[str]]:
    episode_map = build_episode_map(work.episodes)
    plans: list[RenamePlan] = []
    skipped: list[str] = []

    for path in sorted(folder.iterdir()):
        if not path.is_file() or path.suffix.lower() not in VIDEO_EXTENSIONS:
            continue

        episode_number = extract_episode_number(path.stem)
        if episode_number is None:
            skipped.append(f"{path.name} -> エピソード番号が見つかりません")
            continue

        episode = episode_map.get(episode_number)
        if episode is None:
            skipped.append(
                f"{path.name} -> {episode_number:02d} 話の情報が Annict にありません"
            )
            continue

        number_text = format_episode_number(
            episode.number,
            episode.number_text,
            episode.sort_number,
        )
        title_text = safe_episode_title(episode.title)
        new_name = f"{number_text} - {title_text}{path.suffix}"
        target = unique_path(path.with_name(new_name))

        if target.name == path.name:
            skipped.append(f"{path.name} -> 変更なし")
            continue

        plans.append(
            RenamePlan(
                source=path,
                target=target,
                episode_number=number_text,
                episode_title=title_text,
            )
        )

    return plans, skipped


def preview_plans(work_title: str, folder: Path, plans: list[RenamePlan], skipped: list[str]) -> bool:
    print(f"\n選択作品: {work_title}")
    print(f"対象フォルダ: {folder}")
    print("\nリネーム予定:")
    if plans:
        for plan in plans:
            print(f"- {plan.source.name} -> {plan.target.name}")
    else:
        print("- なし")

    if skipped:
        print("\nスキップ:")
        for item in skipped:
            print(f"- {item}")

    answer = input("\nこの内容でリネームしますか? [y/N]: ").strip().lower()
    return answer in {"y", "yes"}


def execute_renames(plans: list[RenamePlan]) -> int:
    renamed = 0
    for plan in plans:
        plan.source.rename(plan.target)
        print(f"OK  {plan.source.name} -> {plan.target.name}")
        renamed += 1
    return renamed


def main() -> None:
    search_title = input("検索したいタイトルを入力してください: ").strip()
    if not search_title:
        print("タイトルが入力されませんでした。")
        return

    token = get_access_token()
    work = select_work(search_works(token, search_title))

    folder = choose_folder()
    if folder is None:
        print("フォルダ選択がキャンセルされました。")
        return
    if not folder.exists() or not folder.is_dir():
        print("有効なフォルダではありません。")
        return

    detail = fetch_work_detail(token, work.annict_id)
    plans, skipped = plan_renames(folder, detail)

    if not plans:
        print("リネーム対象がありませんでした。")
        return

    if not preview_plans(detail.title, folder, plans, skipped):
        print("キャンセルしました。")
        return

    renamed = execute_renames(plans)
    print(f"\n完了: {renamed} 件をリネームしました。")


if __name__ == "__main__":
    main()
