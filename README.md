# Score Scope

成績データを読み込み、可視化・分析・コメント生成・答案用 PDF 操作・プロジェクト保存/復元（`.scproject`）を行う業務向けデスクトップアプリケーションです。UI は CustomTkinter を用いたシンプルな操作感で、教員の定期テスト運用などを想定しています。

- 対象 OS: Windows
- 推奨 Python: `>= 3.12.6`（`pyproject.toml` 参照）
- 主な依存: `customtkinter`, `matplotlib`, `pandas`

## 目次

- 概要
- 主な機能
- 画面と操作の流れ（使い方）
- データ/プロジェクト形式
- 開発背景
- インストール・起動（開発/運用）
- 配布（PyInstaller）と `.scproject` の関連付け
- よくある質問/トラブルシューティング
- アーキテクチャ（構成と主要モジュール）
- 今後の開発の展望（ロードマップ）

---

## 概要

Score Scope は、CSV などの生データをもとに:
- 生徒ごとの成績集計
- 問題/分野/難易度などの切り口での可視化
- コメント作成/保存
- 答案用 PDF の管理・閲覧
- これらをまとめたプロジェクト（`.scproject`）として保存/復元

を行うことを目的としたツールです。授業や定期テストにおける集計・分析・資料作成を省力化します。

## 主な機能

- CSV 取込と表形式表示
  - 列構成は `models` 層で柔軟に解釈。集計や可視化に適したデータ構造へ変換。
- 可視化（Plot Panel）
  - 表示モード（例: `problems`, `class_stacked`）
  - 色分け（例: `difficulty`, `problem_type`, `field`）
  - 値の軸（例: `total`, `percent(100=Max)`）
  - ヒートマップ表示（`ui/heatmap_viewer.py`）
- コメント作成（Comment Maker）
  - 生徒ごとの要点や所見を記述・保存（[`controllers.comment_controller.CommentController`](controllers/comment_controller.py)）
- 答案 PDF の保存・閲覧
  - [`controllers.answer_sheet_controller.AnswerSheetController`](controllers/answer_sheet_controller.py) により、プロジェクトディレクトリ以下で答案 PDF を整理
- 要約 PDF の生成（Summary PDF）
  - 選択した生徒に関する要約資料 PDF の保存（[`controllers.summary_pdf_controller.SummaryPdfController`](controllers/summary_pdf_controller.py)）
- プロジェクト保存/復元（`.scproject`）
  - データセット/コメント/答案設定をスナップショット化して保存・復元（[`models.project_store.ProjectStore`](models/project_store.py)）

UI のエントリポイントは [`app.py`](app.py)、メインウィンドウは [`ui.main_window.MainWindow`](ui/main_window.py) です。

## 画面と操作の流れ（使い方）

1) アプリ起動
   - 開発時: `python app.py`（詳細は後述）
   - 配布版: `Score Scope.exe` を実行

2) データ取り込み（CSV）
   - メニューの `Import CSV` から成績 CSV を選択
   - 読み込み後、左側のテーブルに生徒一覧が表示されます
   - 読み込み完了時はステータスバーに `Loaded: ...` と表示

3) 可視化・分析
   - `Plot Panel` のオプション（モード/色分け/集計値）を切り替え
   - 生徒をテーブルで選択すると、該当生徒の詳細グラフに更新されます

4) コメント作成
   - `Comment Maker` ボタンからコメント入力画面を開き、所見を保存
   - コメントはプロジェクトスナップショットに含められます

5) 答案 PDF の保存/閲覧
   - `Answer Sheet Saver` で PDF を取り込みプロジェクトに格納
   - `Answer Sheet Viewer` で格納済み PDF を参照

6) 要約 PDF 出力
   - `Save Summary PDF` から生徒を選び、要約資料 PDF を保存

7) プロジェクト保存/復元（`.scproject`）
   - `Save Project` で `.scproject` を保存
   - `Open Project` で `.scproject` を読み込み、データ/コメント/答案設定が復元されます

補助操作:
- `Project Directry`（スペルは現状 UI 表記のまま）で、答案 PDF の格納先ディレクトリを設定

## データ/プロジェクト形式

- 入力データ: CSV（列仕様は運用に応じて柔軟、`pandas` で取り込み）
- プロジェクト: `.scproject`
  - 内容物（概念）: データセットのスナップショット、コメント、答案関連の設定など
  - 保存/復元は [`models.project_store.ProjectStore`](models/project_store.py) が担当
  - 保存: [`ProjectStore.build_snapshot`](models/project_store.py) → [`ProjectStore.save_scproject`](models/project_store.py)
  - 読込: [`ProjectStore.load_scproject`](models/project_store.py) → [`ProjectStore.apply_snapshot`](models/project_store.py)

## 開発背景

- 教員の定期考査や授業運営において、以下の課題を解消したいモチベーション
  - 得点/項目ごとの掘り下げ分析の負担
  - 所見（コメント）の作成・使い回しの難しさ
  - 生徒別資料（答案・要約 PDF）の整理
- オフライン・スタンドアロン運用を前提とし、Python + Tk 系のクロスプラットフォーム UI（CustomTkinter）で軽量に実装
- 分析・集計は `pandas`、可視化は `matplotlib` を軸に構成

## インストール・起動

推奨: `uv` を使用（`uv.lock` 同梱）

```
# 1) 依存の同期
uv sync

# 2) 実行
uv run python app.py
```

`uv` が使えない場合（簡易手順）:

```
# 1) 仮想環境
py -3.12 -m venv .venv
.venv\Scripts\activate

# 2) 依存インストール（最低限）
pip install -U pip
pip install customtkinter matplotlib pandas

# 3) 実行
python app.py
```

注: `pyproject.toml` の `project.dependencies` に依存が定義されていますが、ビルドシステムの記述がないため `pip install -e .` では自動解決されません。上記の通り個別に `pip install` してください。

## 配布（PyInstaller）と `.scproject` の関連付け

### 1) PyInstaller で EXE 化

```
# venv を作り、依存と PyInstaller をインストール
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -U pip
pip install customtkinter matplotlib pandas pyinstaller

# ビルド（ワンファイル・コンソール非表示）
pyinstaller --onefile --noconsole ^
  --name "Score Scope" ^
  --icon score-scope.ico ^
  --add-data "score-scope.ico;." ^
  --collect-data matplotlib ^
  --collect-data customtkinter ^
  app.py
```

- 出力: `dist\Score Scope.exe`
- `matplotlib`/`customtkinter` のデータ収集を明示しています（環境によっては不要ですが、安全側の設定）

必要に応じてアイコンやデータ同梱:
```
pyinstaller --onefile --noconsole ^
  --name "Score Scope" ^
  --icon score-scope.ico ^
  --add-data "score-scope.ico;." ^
  --collect-data matplotlib ^
  --collect-data customtkinter ^
  app.py
```

### 2) `.scproject` をダブルクリックで開きたい

結論: 可能です。以下の2点が必要です。

(1) アプリの起動引数対応（コード側）
- 現状 `app.py` は起動引数を見ていないため、そのままでは `.scproject` パスが渡されても開きません。
- 追加実装の最小例は付録コードを参照（`sys.argv[1]` を検出し [`controllers.project_controller.ProjectController`](controllers/project_controller.py) で開く）。

(2) Windows の関連付け（OS 側）
- 管理者権限の `cmd.exe` で次を実行（EXE のパスは実環境に合わせて変更）

```
assoc .scproject=ScoreScope.Project
ftype ScoreScope.Project="C:\Path\To\Score Scope.exe" "%1"
```

- 以後、`.scproject` をダブルクリックすると EXE が `"%1"`（選択ファイルのフルパス）を受け取り起動します。

エクスプローラから「プログラムから開く」→「常にこのアプリを使う」でも設定可能ですが、上記は自動化しやすい方法です。

## よくある質問/トラブルシューティング

- Q: `.scproject` をダブルクリックしても中身が開かない  
  A: アプリ側の起動引数対応が未実装だと開けません。付録のコードを適用し、OS の関連付け（`assoc`/`ftype`）を設定してください。

- Q: PyInstaller ビルド後にグラフやテーマが出ない  
  A: `matplotlib`/`customtkinter` のデータ収集が不足の可能性。`--collect-data matplotlib --collect-data customtkinter` を付与して再ビルド。

- Q: 起動直後のウィンドウが小さい/最大化したい  
  A: [`app.py`](app.py) で `root.state("zoomed")` を呼んでいます。変更は同ファイルで可能です。

- Q: CSV の前提列は？  
  A: 運用に応じて `models` 層で吸収しています。サンプル（`demodata.csv`, `sample.csv`）を参考に、必要に応じて前処理側を拡張してください。

## アーキテクチャ（構成と主要モジュール）

- エントリポイント
  - [`app.py`](app.py): アプリ起動、ウィンドウ生成、コントローラ/パネルの結線
- UI
  - [`ui.main_window.MainWindow`](ui/main_window.py): メインレイアウト、メニューボタン、ステータス
  - [`ui.student_table.StudentTable`](ui/student_table.py): 生徒一覧/選択
  - [`ui.plot_panel.PlotPanel`](ui/plot_panel.py): 可視化パネル（モード/色/値の切替）
  - [`ui.heatmap_viewer`](ui/heatmap_viewer.py): ヒートマップ
  - [`ui.comment_maker.CommentMaker`](ui/comment_maker.py): コメント入力UI
  - [`ui.answer_sheet_saver.AnswerSheetSaver`](ui/answer_sheet_saver.py), [`ui.answer_sheet_viewer.AnswerSheetViewer`](ui/answer_sheet_viewer.py)
  - [`ui.summary_pdf_saver.SummaryPdfSaver`](ui/summary_pdf_saver.py)
- コントローラ
  - [`controllers.file_controller.FileController`](controllers/file_controller.py): CSV 読み込み
  - [`controllers.plot_controller.PlotController`](controllers/plot_controller.py): プロット制御
  - [`controllers.comment_controller.CommentController`](controllers/comment_controller.py)
  - [`controllers.answer_sheet_controller.AnswerSheetController`](controllers/answer_sheet_controller.py)
  - [`controllers.summary_pdf_controller.SummaryPdfController`](controllers/summary_pdf_controller.py)
  - [`controllers.project_controller.ProjectController`](controllers/project_controller.py): `.scproject` 保存/読込
- モデル/サービス
  - [`models.grade_dataset.GradeDataset`](models/grade_dataset.py): データセット
  - [`models.comment_store.CommentStore`](models/comment_store.py)
  - [`models.answer_sheet_store.AnswerSheetStore`](models/answer_sheet_store.py)
  - [`models.student_aggregator`](models/student_aggregator.py)
  - [`models.project_store.ProjectStore`](models/project_store.py): プロジェクトスナップショット I/O

## 今後の開発の展望（ロードマップ）

- 起動引数による自動読込の公式対応（`.scproject` ダブルクリック起動を前提機能に）
- インポートウィザード（列マッピングやバリデーションの UI 化）
- 解析テンプレートの拡充
- コメントテンプレート/差し込み機能の整備
- PDF 出力のレイアウトカスタマイズ（校章/署名/注釈など）
- 大規模データ対応（読み込み/描画の高速化、非同期化）
- 設定ファイル（テーマ、デフォルト保存場所など）の導入
- 単体テスト/CI の整備

---