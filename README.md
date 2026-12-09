# いまどこの行政区？（牛久市）

スマホのGPSで、いまいる場所が牛久市のどの行政区かを表示し、まわった行政区を記録するページです。

- 現在地の行政区を大きく表示（境目の近く・位置があいまいなときは注意を表示）
- 「記録する」を押している間、通った行政区に自動で「済」をつけ、走った線を残す
- 地図タップで、その場所の行政区を確認・「済」のつけ外し・地点メモ（演説／あいさつ／メモ）
- きょうのまとめの共有、バックアップの保存と読みこみ
- 記録は端末の中（localStorage）だけに保存。圏外でも本体は開ける（service worker）

- アプリ: https://chanmiyo.github.io/ushiku-gyoseiku/
- 境界は、牛久市「行政区界図（市内全域）2020/4/1作成」のPDFをなぞって作った**目安**です。境目付近は40mほどずれることがあります。正式には牛久市 市民活動課へ。
- どの行政区かの判定は端末の中で行い、位置を記録・収集するサーバーはありません。地図の画像はOpenStreetMapから読み込むため、見ている範囲はOpenStreetMapのサーバーに伝わります。「Googleマップで開く」を押すと、その地点がGoogleマップに渡ります。
- 地図: © OpenStreetMap contributors

## 作り直し方

`python3 src/make_site.py src/template.html gyoseiku.geojson index.html`

`gyoseiku.geojson` は、`properties: {no, name}` を持つ MultiPolygon の集まりです。市の公式データが手に入ったら、このファイルを差し替えて作り直します。
