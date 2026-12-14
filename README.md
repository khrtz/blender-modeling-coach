# Blender Modeling Coach

[English](README.en.md) · [CI](https://github.com/khrtz/blender-modeling-coach/actions/workflows/ci.yml) · [Releases](https://github.com/khrtz/blender-modeling-coach/releases)

![前髪と横髪、肩当て、口まわりの練習メッシュ](docs/overview.png)

Blender に、造形の判断を練習するパネルを追加します。題材は前髪・横髪、硬い肩当て、開閉する口の3つです。「どう見せたいか」「別の作り方は何か」「ここで使う機能はなぜか」「面をどこに通すか」を、触れる作例と一緒に確かめられます。

## 始め方

Blender の **Preferences → Add-ons → Install from Disk** で [アドオン ZIP](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.1.1/blender-modeling-coach-0.1.1-blender.zip) をインストールして有効にします。作例から試すなら [練習用 .blend](https://github.com/khrtz/blender-modeling-coach/releases/download/v0.1.1/modeling-workshop.blend) を開いてください。Blender 5.1 で動作確認しています。

1. 作業中の Blender で `N` を押し、**Modeling Coach** タブを開きます。言語と部位を選び、**練習台を作る**を押します。新しいコレクションに練習用の造形が追加されます。
2. **Step** を切り替えて、使う機能・選ぶ理由・クリックやキー操作・その段階で見る箇所を確認します。**手順を読む**で、手法の選択肢と面の流れまで Blender 内で読めます。3D 画面に戻るには、テキストエディター上で `Shift+F5` を押します。
3. 髪は曲線の点と太さ、肩当ては **Solidify → Bevel** の順と設定、口は **Shape Keys > Open** を変えて結果を見ます。**面を表示**でワイヤーを重ねられます。メッシュを選択すると、モディファイア適用前の面数・四角面・境界・3面以上で共有する辺を確認できます。

練習台の境界辺は、開いた殻や口の穴として意図的に残ります。面数は判断材料の一つなので、開閉やシルエットと合わせて確認してください。

## デモとテスト

```sh
python -m pip install -e ".[test]"
python examples/demo.py
python -m pytest
```

[MIT License](LICENSE)
