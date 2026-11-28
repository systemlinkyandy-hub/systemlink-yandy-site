# TANAKA LIVE V0

空翔の参考事例で確認した外側機能を、CLOSED済みNARU本番へ触れずに独立再現する最小プロトタイプ。

実装済み:
- TikTok LIVEコメント取り込み（`--source tiktok` 時のみ）
- reply queue
- 最大3件のまとめ返し
- `あ|` 型の生成中逐次表示
- OBS Browser Source向け透明overlay
- 時刻 / いいねゲージ / BGM / 視聴者 / ギフト順位 / 状態枠
- OpenAI responderは明示選択時のみ。既定demoは有料API 0。

起動:
```bash
python app.py
```
ブラウザ/OBS: `http://127.0.0.1:8765/`

ローカル入力:
```bash
python app.py --source stdin
```

TikTok:
```bash
pip install TikTokLive
python app.py --source tiktok --username YOUR_ID
```

OpenAI:
```bash
pip install openai
set OPENAI_API_KEY=...
python app.py --source stdin --provider openai
```

境界:
- 既存NARU productionは未変更。
- like/gift/viewerのTikTokイベント実配線は次段。V0は表示stateのみ。
- TTS/動画renderer接続は次段。overlayは既存動画/rendererの上に重ねる設計。
- `.env` / API keyはコミットしない。

テスト:
```bash
python -m unittest -v test_live_core.py
```
