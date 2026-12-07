# yt_agency
- `jobwatch.py` : 編集案件を検索→スコア化→応募文下書き（`out/report.md`）。送信は人が行う。`config.json` で条件・プロフィール編集。
- `autoedit.py` : 無音カットの一次編集。
実機で定期実行する例: `0 9 * * * cd yt_agency && python3 jobwatch.py`
