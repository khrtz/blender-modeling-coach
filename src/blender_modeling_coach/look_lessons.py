"""Study controls, prompts and external observation sources. No Blender dependency."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Control:
    name: str
    default: float
    low: float
    high: float
    ja: str
    en: str


CONTROLS = {
    "face": (Control("Cheek", 0.65, 0.46, 0.83, "明るい範囲", "Lit area"),),
    "band": (
        Control("Band", 0.56, 0.30, 0.72, "帯の高さ", "Height"),
        Control("Width", 0.045, 0.012, 0.11, "帯の半幅", "Half width"),
    ),
    "metal": (Control("Glint", 0.84, 0.54, 0.96, "光のしきい値", "Threshold"),),
    "outline": (Control("Ink", -0.048, -0.015, -0.09, "胴の厚み", "Body thickness"),),
    "print": (Control("Frequency", 22, 9, 58, "網点の密度", "Dot density"),),
}


SOURCES = {
    "Xrd · GDC": "https://www.gdcvault.com/play/1022031",
    "Wuthering Waves": "https://www.youtube.com/@WutheringWaves",
    "ZZZ · Miyabi": "https://www.youtube.com/watch?v=vw63hN_9scA",
    "Relink · Art": "https://relink.granbluefantasy.jp/en/artwork",
    "Hi-Fi RUSH · Xbox": "https://news.xbox.com/en-us/2023/10/04/hi-fi-rush-exclusive-oral-history/",
    "Imageworks": "https://www.imageworks.com/our-craft/feature-animation/movies/spider-man-spider-verse",
    "Sony · Look dev": "https://www.sony.com/en/brand/beyondthescreen/acrossthespiderverse/",
    "Blender · EEVEE": "https://docs.blender.org/manual/en/5.1/render/shader_nodes/color/shader_to_rgb.html",
}


REFERENCES = {
    "face": (
        (
            "Xrd · GDC",
            "斜め顔で目と鼻の影はつながる？",
            "Do the eye and nose shadows join in three-quarter view?",
        ),
        ("Blender · EEVEE", "Shader to RGB の入力は何か？", "What enters Shader to RGB?"),
    ),
    "band": (
        (
            "Wuthering Waves",
            "映像を止め、髪の光を一本の線でなぞれる？",
            "Pause a trailer. Can one arc trace the shine?",
        ),
        ("ZZZ · Miyabi", "動きの途中でも残る房の隙間は？", "Which gaps between locks survive motion?"),
    ),
    "metal": (
        (
            "Relink · Art",
            "布と留め具で、最も白い面の大きさは？",
            "Compare the brightest patch on cloth and metal.",
        ),
        ("ZZZ · Miyabi", "引きの画で金具はどこまで見える？", "What hardware survives a wide shot?"),
    ),
    "outline": (
        (
            "Hi-Fi RUSH · Xbox",
            "背景と同じ明るさの輪郭を探す。",
            "Find a contour as bright as its background.",
        ),
        ("Xrd · GDC", "外形線と内側の線の太さを比べる。", "Compare outer and interior line weight."),
    ),
    "print": (
        ("Imageworks", "グラデーションを何で置き換えた？", "What takes the place of a smooth gradient?"),
        (
            "Sony · Look dev",
            "人物と背景で模様の密度を比べる。",
            "Compare pattern density on a figure and its background.",
        ),
    ),
}


def add_studies(lessons, practice, lesson_type, step_type):
    def add(part, lang, title, intent, choice, topology, *rows):
        steps = tuple(step_type(name, tool, why, check) for name, tool, why, _, _, check in rows)
        lessons.setdefault(part, {})[lang] = lesson_type(title, intent, choice, topology, steps)
        practice[title] = tuple((first, second) for _, _, _, first, second, _ in rows)

    add(
        "face",
        "ja",
        "目元に影を落としすぎない",
        "頬の立体感を残しながら、視線が先に読める顔にする。",
        "光で影を動かすなら左の拡散反射。正面の表情を優先するなら右の位置マスク。横顔は別途検証する。",
        "顎から頬へ輪を広げる。影の境界だけを動かす時は辺を増やさない。目と口は正面用の別パーツ。",
        (
            "影を予想する",
            "Shader to RGB → Color Ramp",
            "左は面の向きと太陽光、右は顔の中の位置で明暗が決まる。",
            "比較画面で左右の鼻先から顎まで、影の境を指でたどる。",
            "右の Cheek を 0.46 にして、暗くなる側を確かめる。",
            "眉、瞳、口角のどこが影と重なった？",
        ),
        (
            "頬の面積を決める",
            "Generated X / Cheek",
            "明るい範囲を広げると、目の周囲の明暗差を減らせる。",
            "Cheek を 0.83 にする。",
            "0.65 に戻し、目にかかる影と頬の丸みを比較する。",
            "頬が平らなら少し下げる。目が沈むなら上げる。",
        ),
        (
            "照明との関係を試す",
            "Outliner / R Z",
            "固定マスクは逆光でも位置を保つ。光源との矛盾が弱点になる。",
            "アウトライナーで太陽のアイコンの Key を選択。",
            "3D画面で R → Z → 90 → Enter。比較後は Ctrl+Z。",
            "光を回して左だけ変わった？ どの角度から右が不自然になる？",
        ),
    )
    add(
        "face",
        "en",
        "Keep the eyes readable",
        "Preserve cheek volume while making the gaze easy to read.",
        "Use diffuse tones for moving light or a position mask for a front view. Check profiles.",
        "Widen chin rings at the cheek. Masks need no edges. Eyes and mouth are frontal inserts.",
        (
            "Predict the division",
            "Shader to RGB → Color Ramp",
            "A uses normals and sunlight. B uses position inside the face.",
            "Trace the boundary from nose to chin on both faces.",
            "Set Cheek to 0.46. Watch which side darkens.",
            "Which brow, pupil or lip corner crosses the shadow?",
        ),
        (
            "Balance the cheek",
            "Generated X / Cheek",
            "More lit area reduces the contrast around the eye.",
            "Set Cheek to 0.83.",
            "Return to 0.65 and compare the eye socket and cheek.",
            "Reduce it for a flat cheek. Raise it for a lost eye.",
        ),
        (
            "Test a change of light",
            "Outliner / R Z",
            "A fixed mask can disagree with a moving light.",
            "Select the sun named Key in the Outliner.",
            "In the viewport press R, Z, 90, Enter. Undo with Ctrl+Z.",
            "Did only A change? When does B look inconsistent?",
        ),
    )

    add(
        "band",
        "ja",
        "髪の光を房に沿わせる",
        "数本の前髪に、一続きの光が流れるように見せる。",
        "毛束の向きを強調するなら左の面ごとの明暗。大きな流れを束ねるなら右の帯を重ねる。",
        "房ごとに12頂点の断面を7つつなぐ。曲がる場所に輪を置き、Subdivision で角をならす。",
        (
            "シルエットを読む",
            "Subdivision Surface",
            "抜けを作るのは房の形。光を消しても毛先が分かれるのが目標。",
            "右の Width を 0 にして帯を消す。",
            "左右で、毛先の間に見える背景の三角形を数える。",
            "一塊に見えたら、光を描く前に毛先の向きから直す。",
        ),
        (
            "帯を通す",
            "Generated Z / Band",
            "各房の高さを0〜1にそろえると、長さが違う隣の房へ帯が渡る。",
            "Width を 0.045 に戻す。Band を 0.30 と 0.72 で比較。",
            "Band を 0.56 にして Width を 0.012 と 0.11 で比べる。",
            "白い板に見えたら細くする。細切れなら高さと房の重なりを見る。",
        ),
        (
            "断面で曲げる",
            "Tab / 2 / Alt+左クリック",
            "断面をまとめて動かすと、幅を保って流れを変えられる。",
            "右の手前の房を選択。「形を編集する表示」、Tab → 2。",
            "中ほどの横辺を Alt+左クリック。G → X → 0.08 → Enter、Tab で戻り比較画面へ。",
            "帯と毛先の隙間はどう変わった？ 折れたら隣の輪も少し動かす。",
        ),
    )
    add(
        "band",
        "en",
        "Carry a highlight across locks",
        "Connect several locks with a single sweep of light.",
        "Use normal shading for individual turns, then add a band to group locks.",
        "Each lock joins seven 12-point rings. Place rings at bends and smooth with Subdivision.",
        (
            "Read the silhouette",
            "Subdivision Surface",
            "Distinct tips depend on negative space.",
            "Set Width to 0 to remove the band.",
            "Count the wedges of background between tips.",
            "If the tips merge, change their direction first.",
        ),
        (
            "Place the band",
            "Generated Z / Band",
            "Each lock maps its own height to 0–1.",
            "Restore Width to 0.045. Compare Band at 0.30 and 0.72.",
            "Set Band to 0.56. Try Width at 0.012 and 0.11.",
            "Narrow a heavy stripe. For broken arcs inspect overlaps and height.",
        ),
        (
            "Bend a section",
            "Tab / 2 / Alt+click",
            "A whole ring preserves section width.",
            "Select the front lock on B. Use Solid editing view, Tab, then 2.",
            "Alt-click a middle horizontal edge. G, X, 0.08, Enter, Tab. Restore comparison view.",
            "Check the band and tip gaps. For a kink, ease the adjacent ring.",
        ),
    )

    add(
        "metal",
        "ja",
        "布と金具を描き分ける",
        "襟と留め具を、少ない色数のまま別の素材に見せる。",
        "布は広い明暗。金具は狭い高輝度の面を足す。ここでは固定方向の法線から描く簡略表現。",
        "横から厚みが見える留め具と縁は別の形にする。表面の色分けだけなら材質スロットで足りる。",
        (
            "一番明るい所を探す",
            "Normal / Dot Product",
            "同じ光の方向で比較すると材質の差が読みやすい。",
            "左の金具と赤い襟の最も明るい部分を探す。",
            "右の中央の留め具と小さな鋲で白い面を探す。",
            "最初に目が行くのは布か金具か？",
        ),
        (
            "反射の面積を絞る",
            "Greater Than / Glint",
            "しきい値を上げるほど白くなる面の向きが限られる。",
            "Glint に 0.54 を入力。",
            "0.96 に上げてから、星を隠さず鋲に光が残る値を探す。",
            "白が広すぎたら上げる。鋲の光が消えたら下げる。",
        ),
        (
            "厚みの必要性を判断",
            "Z / テンキー3",
            "輪郭に出る段差は、色だけでは横から見えない。",
            "右の留め具を選び 「形を編集する表示」。テンキー3で横を見る。",
            "ホイールで寄り、台座と留め具の前後差を確認。比較画面へ戻る。",
            "中央の星を塗装に変えるなら、残す形はどこ？",
        ),
    )
    add(
        "metal",
        "en",
        "Separate fabric and hardware",
        "Read a clasp against a collar with a limited palette.",
        "Broad fabric tones and a bright metal patch use normals and a fixed direction.",
        "Separate parts with visible profile depth. A color change alone can use a material slot.",
        (
            "Find the brightest mark",
            "Normal / Dot Product",
            "A common light direction isolates material differences.",
            "Locate the brightest tones on A's clasp and collar.",
            "Compare the highlights on B's clasp and studs.",
            "Does the eye go to cloth or hardware?",
        ),
        (
            "Limit the reflection",
            "Greater Than / Glint",
            "A higher threshold accepts fewer normal directions.",
            "Enter 0.54 for Glint.",
            "Try 0.96. Find a balance that preserves the star and the stud highlights.",
            "Raise for a smaller patch. Lower if the studs go dull.",
        ),
        (
            "Decide what needs depth",
            "Z / Numpad 3",
            "Color alone cannot create a step in profile.",
            "Select the right clasp. Use Z > Solid and Numpad 3.",
            "Zoom to inspect the mount and clasp. Restore comparison view.",
            "Which parts would you keep if the star were painted?",
        ),
    )

    add(
        "outline",
        "ja",
        "背景に埋もれない輪郭",
        "明るい背景でも耳と胴の形を一目で読めるようにする。",
        "外周は裏返した殻で囲む。目や口など、形の内側に必要な線は別の曲線やパーツで置く。",
        "胴、耳、足は別々の閉じたメッシュ。各パーツの外側に Solidify で裏向きの殻を作る。",
        (
            "外形の弱点を探す",
            "Backface Culling",
            "裏面を表示しない設定で、手前の殻を透かして外周だけ残す。",
            "左の耳先から頭頂を目でなぞる。",
            "右の耳と胴の境で線がつながる箇所を探す。",
            "線がなくても読める面と、背景に溶ける面はどこ？",
        ),
        (
            "胴だけ太さを変える",
            "Solidify / Ink",
            "この設定では負の厚みで殻が外側に広がる。耳と足は固定して比較する。",
            "Ink を -0.015 と -0.09 で比べる。",
            "-0.048 に戻して耳の付け根と足の隙間を確認。",
            "線が太い塊なら絶対値を下げる。外形を見失うなら上げる。",
        ),
        (
            "小さくして判断",
            "カメラ表示 / ホイール",
            "太さは完成時の表示サイズで決める。",
            "3D画面でホイールを下に回して縮小。",
            "目、口、外周を順に見てから比較画面へ戻る。",
            "顔より外周に目が行くなら、胴の線を一段細くする。",
        ),
    )
    add(
        "outline",
        "en",
        "Keep the silhouette visible",
        "Keep ears and body legible on a pale background.",
        "Use an inverted shell for the contour. Draw interior features separately with curves or meshes.",
        "Body, ears and feet are closed meshes. Each has its own outward, flipped Solidify shell.",
        (
            "Find lost edges",
            "Backface Culling",
            "Culling hides the near shell and reveals the exposed rim.",
            "Trace A from the ear tip to the crown.",
            "Locate the junction of the ear and body on B.",
            "Which surfaces merge with the background?",
        ),
        (
            "Vary body ink",
            "Solidify / Ink",
            "Negative thickness expands this shell. The feet and ears stay fixed.",
            "Compare Ink at -0.015 and -0.09.",
            "Restore -0.048 and inspect ear roots and foot gaps.",
            "Reduce the magnitude for blobs. Increase it for weak contours.",
        ),
        (
            "Judge at a distance",
            "Camera view / Wheel",
            "Line weight depends on final display size.",
            "Scroll down in the viewport to zoom out.",
            "Scan eyes, mouth and contour. Restore comparison view.",
            "If the contour dominates, thin the body line.",
        ),
    )

    add(
        "print",
        "ja",
        "網点で中間色を作る",
        "球の丸みを、印刷のような点の大小で伝える。",
        "滑らかな階調は左。右は向きによる明暗に周期模様を加えて3色に分ける。正面用の投影。",
        "球の輪郭はメッシュで決め、点はシェーダーで作る。点の数を増やしても頂点数は変わらない。",
        (
            "中間色を見つける",
            "Color Ramp",
            "色の境界付近だけ点の大きさが変わり、離れると混色に見える。",
            "左の球の明部から暗部まで目を動かす。",
            "右で同じ経路をたどり、点と地の色が逆転する位置を探す。",
            "模様を追わずに球の丸さを読める？",
        ),
        (
            "密度を選ぶ",
            "Generated X・Z / Frequency",
            "細かい点は縮小時にちらついたり縞に見えたりする。",
            "Frequency を 9 と 58 で比較。",
            "ホイールを下に回して縮小し、22 に戻して比べる。",
            "縞が見えたら密度を下げる。点だけが目立つなら少し上げる。",
        ),
        (
            "投影の限界を知る",
            "R → Z",
            "物体の正面から投影した模様は、側面に回ると伸びる。",
            "右の球だけを選択。R → Z → 75 → Enter。",
            "点が線になる場所を探し、Ctrl+Z で回転を戻す。",
            "全周から見せる小物なら、UV展開や複数方向の投影を検討する。",
        ),
    )
    add(
        "print",
        "en",
        "Build midtones with dots",
        "Convey roundness with changes in dot area.",
        "A uses a gradient. B projects a pattern from the front and reduces shading to three colors.",
        "Mesh loops define the sphere. Shader dots add no vertices.",
        (
            "Find a midtone",
            "Color Ramp",
            "Dots near each boundary blend at a distance.",
            "Follow A from light to shadow.",
            "On B locate the point where ink and paper trade places.",
            "Can you see the sphere before the pattern?",
        ),
        (
            "Choose density",
            "Generated X and Z / Frequency",
            "Small dots can alias into stripes when reduced.",
            "Compare Frequency at 9 and 58.",
            "Scroll down to zoom out and compare with 22.",
            "Lower for stripes. Increase a little if dots dominate.",
        ),
        (
            "Test projection",
            "R → Z",
            "Frontal projection stretches on the side.",
            "Select only the sphere on B. Press R, Z, 75, Enter.",
            "Find dots that become lines. Undo rotation with Ctrl+Z.",
            "Consider UVs or multiple projections for a turntable.",
        ),
    )
