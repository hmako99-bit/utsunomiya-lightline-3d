# 宇都宮ライトライン 3D運転ゲーム

宇都宮駅東口から芳賀・高根沢工業団地まで、全線14.6km・19停留場を走るブラウザ3Dゲームです。
車両・停留場・樹木・車・人・橋などの主要な3Dモデルは、すべて Blender の Python スクリプトで作っています。

![雨上がり](docs/4_after_rain.jpg)

| 停留場 | 鬼怒川橋梁と日光連山 | 夕暮れ |
| --- | --- | --- |
| ![停留場](docs/1_station.jpg) | ![鬼怒川橋梁](docs/5_kinugawa_nikko.jpg) | ![夕暮れ](docs/6_sunset.jpg) |

## 遊び方

- 右のワンハンドルを下げると加速、上げるとブレーキ。
- R25 などの急カーブは制限速度（15km/h）を守る。超えると ATS が働き減点。
- 停留場では停止位置に合わせて止め、ドアを開ける。
- 視点は「追従・運転台・斜め・俯瞰」、時間帯は「雨上がり・昼・夕暮れ・ナイト」。「街を散策」で歩いて回れる。
- 重いときは「画質」を「標準」か「軽」に切り替える。

## 手元で動かす

GLB を読み込むため、ファイルを直接開かず、ローカルサーバー経由で開いてください。

```
python -m http.server 8000
```

ブラウザで `http://localhost:8000/` を開きます。GitHub Pages にはこのまま置けます（ビルド不要）。

## 構成

| 場所 | 内容 |
| --- | --- |
| `index.html` | 画面と操作系 |
| `js/game.js` | ゲーム本体・描画 |
| `js/assets.js` | GLB の読み込みと読み込み画面 |
| `js/route-data.js` | 線形・標高・沿線の建物と道路のデータ |
| `js/plateau-data.js` | Project PLATEAU から作った建物の外形・高さ・道路 |
| `js/audio.js` | 音（Tone.js）：モーター音・警笛・ドア・きしみ・雨上がりの環境音 |
| `js/sound-data.js` | 録音した車内放送など |
| `assets/models/*.glb` | Draco 圧縮済みモデル |
| `assets/vendor/` | postprocessing 6.29.3、Tone.js 15.1.22（ライセンス同梱） |
| `scripts/import_plateau.py` | PLATEAU の建物データを取り込むスクリプト |
| `assets/blender/*.py` | モデルを作るスクリプト |
| `assets/blender/blend/*.blend` | Blender の元ファイル |

## モデルを作り直す

Blender 5.3 をコマンドラインで使います。`norender` を付けると確認画像を省きます。

```
blender --background --factory-startup --python assets/blender/build_train.py -- end
blender --background --factory-startup --python assets/blender/build_train.py -- mid
blender --background --factory-startup --python assets/blender/build_train.py -- bellows
blender --background --factory-startup --python assets/blender/build_station.py
blender --background --factory-startup --python assets/blender/build_props.py -- pole
blender --background --factory-startup --python assets/blender/build_props.py -- signal
blender --background --factory-startup --python assets/blender/build_bridge.py
blender --background --factory-startup --python assets/blender/build_tree.py
blender --background --factory-startup --python assets/blender/build_cars.py
blender --background --factory-startup --python assets/blender/build_people.py
blender --background --factory-startup --python assets/blender/build_streetscape.py
```

- `build_people.py` は歩行者と車内の乗客（`passenger.glb`）を作ります。形の計算に時間がかかるため、途中結果を一時フォルダに保存し、次回から使い回します。
- `build_streetscape.py` は中央分離帯の植栽、植樹ます、柱の台座（`streetscape.glb`）を作ります。植栽には遠景用の簡略版も含みます。

## 街並みのデータを取り込み直す

```
blender --background --factory-startup --python scripts/import_plateau.py
```

宇都宮市の 3D 都市モデル（Project PLATEAU）から沿線の建物を取り込み、`js/plateau-data.js` と `assets/models/plateau.glb` を作ります。取得したデータは `backup/plateau_cache` に置かれ、2回目からは `-- offline` で通信なしに作れます。自動で取得できないときの手順は、スクリプトの先頭に書いてあります。芳賀町にはデータがないため、宇都宮市内（起点から約12kmまで）だけが対象です。

## 出典

- 建物：国土交通省 [Project PLATEAU](https://www.mlit.go.jp/plateau/)「3D都市モデル（宇都宮市）」を加工して作成
- 地図データ © OpenStreetMap contributors, Overture Maps
- 描画の後処理：[postprocessing](https://github.com/pmndrs/postprocessing)（Zlib）、音：[Tone.js](https://tonejs.github.io/)（MIT）
- 個人が作った非公式のゲームで、宇都宮ライトレール株式会社とは関係ありません。
