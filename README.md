# Blender Modeling Coach

[English](README.en.md) · [全課題の図解](docs/workshop.md) · [CI](https://github.com/khrtz/blender-modeling-coach/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/blender-modeling-coach/releases)

## 制作中のモデルを添削する

[アドオン ZIP](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/blender-modeling-coach-0.4.0-blender.zip) · [添削用ボトル .blend](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/review-practice.blend) · [操作ガイド](docs/review.md)

![練習モデルの正面、右、斜めの投影。オレンジが修正箇所](docs/review.png)

1. Blender の **編集 → プリファレンス → アドオン → ディスクからインストール** でアドオンZIPを有効にします。メッシュを選択し `N` → **Modeling Coach → 制作中のモデルを添削**。
2. **形状検査** はオフラインで使えます。**AI 添削** では「口角を曲げるとしわが寄る」など目的を入力します。編集モードで気になる頂点を先に選択しておくと、その範囲も候補になります。
3. **ここを選択** で該当する頂点を確認し、提案されたキー操作を試します。再検査で前回との件数差を確認できます。自動で形は変えません。

標準はローカルの [Ollama](https://ollama.com/) と `qwen3-vl:4b-instruct`。三方向の図と参考画像を比較できます。練習ボトルで **形・比率 → 参考画像と比較 → Coach · Bottle → 透過正面図の幅を測る** を試してください。**別シーンで比較** では、右の試作だけを0〜100%で動かせます。[操作と制約](docs/review.md)

## 造形とセルルックを練習する

**この形はどこを動かすと変わる？**　Blender のサイドバーで、造形の目的から手法を選び、面の流れ、具体的な操作、結果の見方を練習できます。造形3課題とセルルック5課題。日本語と英語に対応しています。

![髪の房の編集用メッシュ、細分化した形、セルルックの光を加えた形](docs/hair-flow.png)

赤い辺の輪を動かすと、髪の流れが変わります。光の高さはシェーダーで変えます。[空のシーンから一房を作る手順](docs/workshop.md#02房を一本自分で作ってから光を置く) には、押し出す距離や毛先の絞り方も載せました。

## 最初の5分

[アドオン ZIP](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/blender-modeling-coach-0.4.0-blender.zip) · [セルルック練習帳 .blend](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/cel-look-workshop.blend) · [基礎造形 .blend](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.4.0/modeling-workshop.blend)

1. Blender の **編集 → プリファレンス → アドオン** で右上のメニューから **ディスクからインストール** を選び、ZIP を展開せず指定して有効にします。配布ファイルの作成と検証には Blender 5.1.2 を使っています。
2. セルルック練習帳を開き、3D画面で `N` → **Modeling Coach**。**比較画面に戻す** でカメラとレンダー表示をそろえます。上部のシーン一覧から課題を切り替えられます。
3. 最初の顔で **Cheek** の **0.46** と **0.83** を押し、右の頬の影が目や口にかかる位置を比べます。**初期値** でその項目を戻せます。左の顔は見本です。
4. **手法と面の流れ** を開き、**1・2・3** で判断の理由、操作、見る場所を確認します。**観察資料を開く** には公式映像や制作講演と、それぞれで見るポイントがあります。

![顔の影の比較。左は照明に反応し、右は境界を手で調整できる](docs/face.png)

## 作りたい見た目から選ぶ

| 作りたいもの | 課題 | 変えて確かめること |
| --- | --- | --- |
| 表情を読める顔 | 01 Face | 照明で動く影と、頬に固定した影。目元をどこまで明るくするか |
| 束感のある前髪 | [02 Band](docs/band.png) | 断面の位置と、房を横切る光の高さ・幅 |
| 厚い布と金の留め具 | [03 Metal](docs/metal.png) | 襟の広い陰影と、鋲に残る小さな反射 |
| 遠くからも読めるマスコット | [04 Outline](docs/outline.png) | 裏返した殻の厚みと、耳や足のつながり |
| 印刷物のような画面 | [05 Print](docs/print.png) | なめらかな階調と網点。縮小や回転での破綻 |

| 光の帯 | 素材の差 |
| --- | --- |
| ![髪の比較](docs/band.png) | ![布と留め具](docs/metal.png) |
| **外形線** | **網点** |
| ![輪郭線](docs/outline.png) | ![網点](docs/print.png) |

**自分のファイルで使うとき**　オブジェクトモードで目的を選び、**比較シーンを開く** を押します。現在のファイル内に別シーンを作り、次回は同じ練習シーンを開きます。元のシーンへは上部のシーン一覧から戻れます。比較時はその3D画面がレンダー表示になり、オーバーレイが消えます。編集用の表示へは **形を編集する表示** を使います。新しい練習台が欲しい場合は **別シーンに新規作成** を押します。

**アドオンなしで見るとき**　練習帳で `F12` を押します。テキストエディターで `00 · Start` または各課題の `ja` を選ぶと操作を読めます。右の対象のマテリアルで緑色の値ノードを変更します。輪郭線のみ、胴の Ink モディファイアを調整します。

顔の左は EEVEE 専用の Shader to RGB を使います。顔のパーツや網点は正面から観察する教材です。全周用の完成キャラクターや各作品のシェーダーを収録していません。作品のリンクは自分で開いたときにのみ接続します。

## 基礎造形から始める

![髪のカーブと肩当て、口まわりの練習メッシュ](docs/overview.png)

基礎3課題で **練習台を作る** を押すと、今のシーンの3Dカーソル位置に新しいコレクションが追加されます。

- **髪の形**　曲線の点を `G` で動かし、`Alt+S` で毛先を絞ります。複製をメッシュ化して断面を調べます。
- **硬い殻**　肩を覆う面を作り、Solidify で厚み、Bevel で縁の丸みを加えます。
- **動く口**　Shape Keys の Open を動かし、口角の周りで輪がつぶれていないか確かめます。

**ワイヤー表示切替** で辺を重ねます。面数はモディファイア適用前の値です。5万面まで境界辺なども表示します。口の穴や開いた殻の境界は意図した構造です。**手順を読む** で開いたテキストエディターからは `Shift+F5` で戻ります。

## Python と検証

教材データと面の検査は Blender なしで利用できます。メッシュの生成は Blender 内で実行します。

```sh
python -m pip install -e ".[test]"
blender-modeling-coach band --language ja
python -m pytest
python -m ruff check .
blender -b --factory-startup --python-exit-code 1 -P examples/cel_workshop.py -- build
blender -b --factory-startup build/cel-look-workshop.blend --python-exit-code 1 -P examples/verify_studies.py
blender -b --factory-startup --python-exit-code 1 -P examples/hair_breakdown.py -- build/hair-flow.png
```

[MIT License](LICENSE)
