# scripts

動画ファイルを扱うための小さな Python スクリプト集です。

## スクリプト一覧

### `annict_meta.py`

Annict の REST API を使ってアニメ作品を検索し、選択した作品のエピソード情報をもとに動画ファイル名をリネームします。

処理の流れ:

1. 作品名を入力する
2. Annict の検索結果から作品を選ぶ
3. フォルダを選択する
4. リネーム予定を確認する
5. 実行する

出力ファイル名は次の形式です。

```text
<EP番号> - <エピソードタイトル>.<拡張子>
```

### `remove_sub.py`

Tk で入力フォルダを選択し、その直下にある動画ファイルに対して `ffmpeg` を実行します。

処理結果は入力フォルダ内に作られる `out` ディレクトリへ保存されます。

## 必要なもの

- Python 3.10 以上
- `ffmpeg`
- `requests`

## インストール

```bash
pip install -r requirements.txt
```

`remove_sub.py` を使う場合は、`ffmpeg` が PATH に通っている必要があります。

## `annict_meta.py` の使い方

```bash
python3 annict_meta.py
```

1. `ANNICT_ACCESS_TOKEN` を環境変数に設定するか、実行時に入力します
2. 検索したい作品名を入力します
3. 検索結果から作品を選択します
4. Tk のダイアログで対象フォルダを選択します
5. リネーム予定を確認して、`y` で実行します

### 補足

- 対象はフォルダ直下の動画ファイルのみです
- 対応拡張子は `mkv`, `mp4`, `mov`, `avi`, `webm`, `m4v`, `ts`, `mts`, `m2ts` です
- ファイル名からエピソード番号を推測できない場合、そのファイルはスキップされます

## `remove_sub.py` の使い方

```bash
python3 remove_sub.py
```

1. 入力フォルダを選択します
2. フォルダ直下の動画ファイルを順番に処理します
3. 処理結果を `out` に保存します

### 補足

- 対応拡張子は `annict_meta.py` と同じです
- 出力ファイル名は元ファイル名と同じです
- 音声トラックや映像トラックがないファイルでは、`ffmpeg` の挙動によって失敗する場合があります

## 環境変数

- `ANNICT_ACCESS_TOKEN`

Annict のアクセストークンを設定します。未設定の場合は、`annict_meta.py` 実行時に入力を求められます。

## ファイル一覧

- [`annict_meta.py`](./annict_meta.py)
- [`remove_sub.py`](./remove_sub.py)
- [`requirements.txt`](./requirements.txt)

## 注意

- Annict の API 仕様や認証方法は変更されることがあります
- このスクリプトはフォルダ直下のみを対象にしています
- 実行前にバックアップを取っておくと安全です
- このスクリプトたちはOpenAI CodeXによって書かれています