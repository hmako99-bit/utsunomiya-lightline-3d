# 宇都宮ライトライン 3D運転ゲーム

大谷資料館から宇都宮駅東口を通り、芳賀・高根沢工業団地まで、約24km・36停留場を乗り換えなしで走るブラウザ3Dゲームです。
東側（14.6km・19停留場）は開業済みの路線、西側＋大谷（9.4km・17停留場）は、計画をもとにした想像の延伸区間です。
車両・停留場・樹木・車・人・橋などの主要な3Dモデルは、すべて Blender の Python スクリプトで作っています。

![雨上がり](docs/4_after_rain.jpg)

| 停留場 | 鬼怒川橋梁と日光連山 | 夕暮れ |
| --- | --- | --- |
| ![停留場](docs/1_station.jpg) | ![鬼怒川橋梁](docs/5_kinugawa_nikko.jpg) | ![夕暮れ](docs/6_sunset.jpg) |

## 路線

起動したとき、または右上の「路線」で選びます。どの系統も「折返し」で反対の終点から始められます。

| 系統 | 区間 |
| --- | --- |
| 西側＋大谷 | 宇都宮駅東口 → 大谷資料館 9.4km |
| 東西全線直通 | 芳賀・高根沢工業団地 → 大谷資料館 24.0km |
| 東側 | 宇都宮駅東口 → 芳賀・高根沢工業団地 14.6km |

- URL に `?route=west`、`?route=all`、`?route=east` を付けると、その系統からすぐ始まります。`&rev=1` で逆向きです。
- 西側の停留場の位置と線形は、地図上の道路と標高データに合わせて決めたもので、実際の計画とは異なります。JR宇都宮駅の2階通路や大谷の岩山などの形も、作者の解釈によるものです。

## 遊び方

- 右のワンハンドルを下げると加速、上げるとブレーキ。
- R25 などの急カーブは制限速度（15km/h）を守る。超えると ATS が働き減点。
- 道路を走る区間では、電車は専用の「黄色い矢印」で進み、矢印が出ていないときは停止線の手前で止まる。車の青信号や青矢印は電車には関係ない。専用軌道の区間は、ふつうの赤・黄・青の信号に従う。
- 赤や矢印なしで進入すると ATS の非常ブレーキがかかり 300 点減点。停止線で待ってから黄矢印で発車すると 50 点加点。
- 坂では重力がはたらく。N（惰行）のままだと上りで減速し、下りで加速する。60‰の坂は P3〜P4 で上る。いまの勾配は速度計の横に「勾配 +60‰」のように出る。停車中とドアが開いている間は動き出さない。
- 停留場では停止位置に合わせて止め、ドアを開ける。残り60mから停止位置ガイドが出て、緑の範囲（±3m）で止まると「停車OK！ドアを開けてください」と知らせる。
- 視点は「追従・運転台・斜め・俯瞰」、時間帯は「雨上がり・昼・夕暮れ・ナイト」。「街を散策」で歩いて回れる。
- 重いときは「画質」を「標準」か「軽」に切り替える。

## 停車の得点

ドアを開けると、停止誤差に応じた評価と内訳が得点カードに出ます。

| 評価 | 停止誤差 | 停車精度の得点 |
| --- | --- | --- |
| PERFECT!! | 0.5m 以内 | 500 |
| GREAT! | 1.5m 以内 | 400 |
| GOOD | 3.0m 以内 | 250 |
| OVER | 3.0m を超える行き過ぎ（7m まで） | 50 |

- これに「なめらかな運転」（最大 100。非常ブレーキ、急なレバー操作、手前ののろのろ運転で減る）、「信号・速度遵守」（前の停留場から違反がなければ 100）、「連続停車コンボ」（2駅目から 100）が加わります。
- 停車した停留場は、左上の点の列と路線図に印が付きます。金が PERFECT、緑が GREAT と GOOD、橙が OVER、赤い輪が通過です。

## 交差点の出来事と事故処理

1回の運転のあいだに、併用軌道の交差点のどこかで、車の進入が1〜2台、歩行者の信号無視が1〜2人起きます。場所は毎回変わります。

- **車の進入**：60〜90m 手前で、赤信号の車がするすると線路へ出て止まる。警笛（`H`）で退避し、接触せずに通れば「ヒヤリハット回避」+100点。
- **歩行者の信号無視**：40〜60m 手前で渡り始める。早めの警笛なら歩道へ引き返して +50点。遅いと線路で立ちすくむので、非常ブレーキで止まる。
- 手前で止まれば無事故。警笛を鳴らさなくても、しばらくすると相手が退避する。
- **接触**：約6秒の事故処理（緊急停車 → 司令所へ連絡 → 安全確認完了）のあと運転を再開する。-500点、遅延 +30秒。
- 電車が赤で進入すると -300点。青で走ってくる車がいれば接触する。
- 終点ではリザルトに、無事故ボーナス（始発から通して接触0なら +500点）、ヒヤリハット回避、接触事故などの回数が出る。
- URL に `?test_incident=1` を付けると、最初の交差点で車、次の交差点で歩行者が必ず出る。`&route=east` などと組み合わせられる。

## 信号と停留場のしくみ

併用軌道の大きな交差点は、54秒で次の順に変わります。

| 段階 | 車の信号 | 電車の信号 |
| --- | --- | --- |
| A | 赤＋青矢印（直進・左折） | 黄矢印（進行） |
| B | 黄 | 矢印が消える |
| C | 赤＋青矢印（右折） | 赤（右折車が線路を横切る） |
| D | 赤（交差する道路が青） | 赤 |

東側の 02 東宿郷〜06 宇都宮大学陽東キャンパス、13〜15 ゆいの杜と、西側の 03 上河原〜14 駒生・環状線の停留場は、交差点をはさんで上下のホームが互い違いに並ぶ「千鳥式」です。どちらの向きでも、交差点を渡った先にホームがあります。

## 手元で動かす

GLB を読み込むため、ファイルを直接開かず、ローカルサーバー経由で開いてください。

```
python -m http.server 8000
```

ブラウザで `http://localhost:8000/` を開きます。GitHub Pages にはこのまま置けます（ビルド不要）。

## テスト

```
npm test               # 出来事の規則（Node だけで動く）
npm run build          # 配信ファイルの点検。ビルドはないので、構文と参照先だけを見る
npm install && npm run test:browser   # PC の Chrome で場面ごとに確認し、画像を残す
```

画面の確認は GPU を使うので、同時に複数走らせない。`ONLY=1,2` で場面を選べる。

## 構成

| 場所 | 内容 |
| --- | --- |
| `index.html` | 画面と操作系 |
| `js/game.js` | ゲーム本体・描画 |
| `js/assets.js` | GLB の読み込みと読み込み画面 |
| `js/stop-ui.js` | 停止位置ガイド、停車OKの案内、得点カード、停車した停留場の印 |
| `js/incident.js` | 交差点の出来事の規則：抽選、車と歩行者の動き、事故処理の時間、集計 |
| `js/incident-scene.js` | 出来事を街の中で動かす：配置、接触の判定、印、ハザード、案内 |
| `tests/` | 自動テストと画面の確認 |
| `js/route-data.js` | 線形・標高・沿線の建物と道路のデータ |
| `js/plateau-data.js` | Project PLATEAU から作った建物の外形・高さ・道路 |
| `js/west-data.js` | 西側の線形・標高・建物・道路・川（`scripts/build_west.py` で作る） |
| `js/west.js` | 西側の高架・地形・大谷の景色を組み立てる |
| `js/audio.js` | 音（Tone.js）：モーター音・警笛・ドア・きしみ・雨上がりの環境音 |
| `js/sound-data.js` | 録音した車内放送など |
| `js/voice-data.js`・`assets/audio/west_voice.mp3` | 西側の駅名放送とドアの開閉音（`scripts/build_voice.py` で作る） |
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
blender --background --factory-startup --python assets/blender/build_props.py -- signal   # 旧型の信号機（現在は未使用）
blender --background --factory-startup --python assets/blender/build_signals.py
blender --background --factory-startup --python assets/blender/build_bridge.py
blender --background --factory-startup --python assets/blender/build_jr_station.py    # JR宇都宮駅
blender --background --factory-startup --python assets/blender/build_west_town.py     # 二荒山神社・高速道路など
blender --background --factory-startup --python assets/blender/build_west_center.py   # 駅西口の歩行者デッキ・広場・ビルの部品
blender --background --factory-startup --python assets/blender/build_jr_portal.py     # 東西連絡の高架下
blender --background --factory-startup --python assets/blender/build_hu300_game.py   # HU300 の車体
blender --background --factory-startup --python assets/blender/build_oya_scenery.py   # 大谷の岩山・平和観音・資料館
blender --background --factory-startup --python assets/blender/build_tree.py
blender --background --factory-startup --python assets/blender/build_cars.py
blender --background --factory-startup --python assets/blender/build_people.py
blender --background --factory-startup --python assets/blender/build_streetscape.py
blender --background --factory-startup --python assets/blender/build_landmarks.py
blender --background --factory-startup --python assets/blender/build_yoto.py
```

- `build_people.py` は歩行者と車内の乗客（`passenger.glb`）を作ります。形の計算に時間がかかるため、途中結果を一時フォルダに保存し、次回から使い回します。
- `build_signals.py` は信号機（`signals.glb`）を作ります。車用の3灯と青矢印、電車用の黄矢印、専用軌道用の信号、柱と腕を含みます。
- `build_streetscape.py` は中央分離帯の植栽、植樹ます、柱の台座（`streetscape.glb`）を作ります。植栽には遠景用の簡略版も含みます。
- `build_landmarks.py` はベルモールや平出むつみ幼稚園などの目印になる建物（`landmarks.glb`）を作ります。
- `build_yoto.py` は宇都宮大学陽東キャンパス前後から平出までの沿道（`yoto.glb`）を作ります。電柱、フェンス、看板、店舗、高架の柵や橋脚などです。

## 街並みのデータを取り込み直す

```
blender --background --factory-startup --python scripts/import_plateau.py
```

宇都宮市の 3D 都市モデル（Project PLATEAU）から沿線の建物を取り込み、`js/plateau-data.js` と `assets/models/plateau.glb` を作ります。取得したデータは `backup/plateau_cache` に置かれ、2回目からは `-- offline` で通信なしに作れます。自動で取得できないときの手順は、スクリプトの先頭に書いてあります。芳賀町にはデータがないため、宇都宮市内（起点から約12kmまで）だけが対象です。

西側の線形・標高・建物・道路は `scripts/build_west.py` が `js/west-data.js` に書き出します。

## 出典

- 建物：国土交通省 [Project PLATEAU](https://www.mlit.go.jp/plateau/)「3D都市モデル（宇都宮市）」を加工して作成
- 地図データ © OpenStreetMap contributors, Overture Maps
- 標高：[国土地理院](https://maps.gsi.go.jp/development/ichiran.html) 標高タイル（DEM5A など）を加工して作成
- 描画の後処理：[postprocessing](https://github.com/pmndrs/postprocessing)（Zlib）、音：[Tone.js](https://tonejs.github.io/)（MIT）
- 個人が作った非公式のゲームで、宇都宮ライトレール株式会社とは関係ありません。
