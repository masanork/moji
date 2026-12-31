<p class="chapter-kicker">CHAPTER 10 · 第10章</p>

# フォント仕様・多漢字タイポグラフィ・次世代規格

第I部および第II部では、文字コードと文字集合の仕組み、そして異体字を符号レベルで識別するためのSVS・IVS・Unihanを整理した。しかし、どれだけ精密なUnicode符号列がシステム内に格納されていても、画面や紙面へ視覚化される最終段階では必ず<strong>フォントファイル</strong>というバイナリ資産と<strong>タイポグラフィ設計</strong>を介する。公共情報システムにおいて「文字化けはないのに別の字に見える」「約7万字の行政事務標準文字が1本のフォントに収まらない」「PDFから抽出した文字列が原本と一致しない」「自動合成した外字が本文の中で浮いて読めない」といった現場のトラブルは、その大半がフォントファイルの内部構造や多漢字組版設計に起因する。

本章では、ラスタフォントとベクタフォントの基礎からPostScript Type 1・TrueType・OpenType・OTC・WOFF2へ至る系譜、SFNTコンテナ内部のテーブルとメタデータ、なぜフォントが複数ファイルに分かれるのかという構造的理由、可変フォントとヒンティング（極小サイズでの異体字崩壊を含む）の実測知見、文選明朝（`sorane-dev/moji`）の開発から得られた<strong>多漢字タイポグラフィと日本語組版の設計工学（7軸品質評価・UAX #50縦組み・約物詰め・部品合成・アウトライン衛生）</strong>、そして2026年7月に発行された次世代国際規格<strong>ISO/IEC 14496-22:2026（Beyond 64K／<code>VARC</code>）</strong>までを体系的に解説する。

## ラスタフォントからベクタフォントへの変遷と主要フォーマット

コンピュータで文字を描く方法は、歴史的に<strong>ラスタ（ビットマップ）方式</strong>から<strong>ベクタ（アウトライン）方式</strong>へと発展してきた。

### ラスタフォント（ビットマップフォント）

ラスタフォントは、1文字の字形を16×16や24×24といった格子状のドット配列（ビットマップ）として直接記録する形式である。MS-DOSやPC-9800シリーズの漢字ROM、初期UNIX/X11のBDF・PCF形式、ドットインパクトや低解像度レーザプリンタの内蔵フォントとして広く普及した。特定サイズでは描画計算が極めて軽量で、ドット単位で設計された視認性の高い字形をそのまま出力できる利点があった。

一方で、拡大縮小すると輪郭に階段状のギザギザ（ジャギー）が発生するため、サイズごとに別々のビットマップ配列を保持する必要があり、多書体・高解像度化に伴って容量が急激に増大する。現在でも完全になくなったわけではなく、OpenType内部に特定サイズ用のモノクロ埋め込みビットマップ（<code>EBDT</code>/<code>EBLC</code>テーブル）や、カラー絵文字のラスター画像（<code>CBDT</code>/<code>CBLC</code>・<code>sbix</code>テーブル）としてその技術は受け継がれている。

### ベクタフォント（アウトラインフォント）と曲線の数学

ベクタフォントは、文字の輪郭線を直線と曲線の制御点座標として数学的に記録し、描画時に出力サイズ・解像度へ応じてラスタライズする形式である。拡大しても常に滑らかな輪郭を得られるため、現代のOS・組版・PDFの標準となっている。代表的な曲線表現は以下の2種類に分かれる。

* <strong>3次ベジェ曲線（Cubic Bézier）</strong>：始点・終点と2つの制御点（オフカーブ点）で曲線を定義する。S字や繊細な筆致を少ない制御点数で表現でき、Adobe系のPostScript Type 1やOpenTypeの<code>CFF</code>/<code>CFF2</code>で採用されている。
* <strong>2次ベジェ曲線（Quadratic Bézier）</strong>：始点・終点と1つの制御点で曲線を定義する（2次Bスプライン曲線の一種）。同じ形状を表すのに3次より点数を要しやすいが、ラスタライズ計算が単純で高速なため、TrueTypeおよびOpenTypeの<code>glyf</code>テーブルで採用されている。

### フォーマットの歴史的系譜（Type 1 → TrueType → OpenType → OTC / WOFF2）

1980年代半ばから1990年代にかけて、印刷・DTPを牽引したAdobe陣営と、デスクトップOSを握るApple・Microsoft陣営の主導権争いの中で、以下の主要フォーマットが整備・統合されてきた。

* <strong>PostScript Type 1 と CIDフォント</strong>：1984年にAdobeがPostScriptとともに導入した3次ベジェ輪郭のフォント形式である。当初は1フォント最大256グリフという制限があったため、数千〜数万字を扱う日本語DTPでは複数のType 1フォントを束ねるOCF（Original Composite Font）を経て、1990年代半ばに<strong>CID（Character Identifier）キー付きフォント（Type 0／CMap＋CIDFont）</strong>へと発展した。文字コードとグリフ番号（CID）をCMapファイルで分離するこの設計は、<code>Adobe-Japan1</code>等の印刷標準コレクションを生み出し、PDF内部のフォント構造にも強い影響を与えた。なおType 1フォント自体はOpenTypeへの移行完了に伴い、Adobeが2023年1月にサポートを終了している。
* <strong>TrueType（<code>.ttf</code>／<code>.ttc</code>）</strong>：PostScriptへのライセンス料負担を回避したいAppleとMicrosoftが共同開発し、1991年のSystem 7およびWindows 3.1（日本語版は1993年）で普及した。2次ベジェ輪郭に加え、後述する<strong>SFNTテーブル構造</strong>と強力なバイトコード型ヒント仮想マシンを備え、画面表示品質で大きな優位を築いた。
* <strong>OpenType（<code>.otf</code>／<code>.ttf</code>／<code>.otc</code>）</strong>：1996年以降、MicrosoftとAdobeがSFNTコンテナを共通基盤として両陣営を統合した現代の標準規格である。TrueType由来の<code>glyf</code>輪郭（慣例的に<code>.ttf</code>）と、PostScript/Type 1由来の<code>CFF</code>/<code>CFF2</code>輪郭（慣例的に<code>.otf</code>）の両方を収容できる。さらに<code>cmap</code> Format 12/14による追加面・IVS対応、<code>GSUB</code>/<code>GPOS</code>による高度な多言語・縦組み・異体字切替機能を標準化し、ISO/IEC 14496-22（<strong>Open Font Format：OFF</strong>）として国際標準化された。
* <strong>WOFF / WOFF2</strong>：Webフォント配信専用の圧縮コンテナである。WOFF 1.0（2012年W3C勧告）はSFNTの各テーブルをzlibで圧縮しただけだったが、WOFF2（2018年W3C勧告）は<strong>Brotli圧縮</strong>とグリフ座標・メトリクスの専用前処理変換を組み合わせることで高い圧縮率を実現し、現代のWeb配信の事実上の標準となっている。

```mermaid
flowchart LR
  BM["ラスタ<br/>BDF / 漢字ROM"] --> TT["TrueType<br/>.ttf / .ttc<br/>2次ベジェ"]
  T1["Type 1<br/>3次ベジェ<br/>256字制限"] --> CID["OCF / CID<br/>CMap +<br/>Adobe-Japan1"]
  TT --> OT["OpenType<br/>ISO 14496-22<br/>SFNT統合"]
  CID --> OT
  OT --> W2["WOFF2<br/>Brotli圧縮<br/>Web配信"]
  OT --> NEXT["第5版 (2026)<br/>Beyond 64K<br/>VARC / glyf v1"]
  style BM fill:#f4f7fb,stroke:#1c355e
  style T1 fill:#f4f7fb,stroke:#1c355e
  style CID fill:#f4f7fb,stroke:#1c355e
  style TT fill:#f4f7fb,stroke:#1c355e
  style OT fill:#e8eef7,stroke:#1c355e,stroke-width:2px
  style W2 fill:#f9f6ee,stroke:#8a6d3b
  style NEXT fill:#e8eef7,stroke:#1c355e,stroke-width:2px
```

| 形式 | 拡張子 | 曲線・表現 | コンテナ | 用途・現在地 |
|---|---|---|---|---|
| **BDF / PCF** | `.bdf`<br/>`.pcf` | ビットマップ | テキスト / バイナリ配列 | 旧X11・組込み機器向け（現代の汎用文書ではほぼ退役） |
| **PostScript Type 1** | `.pfb`<br/>`.pfm` | 3次ベジェ | PostScript辞書 | 旧DTP資産向け（2023年1月にAdobeサポート終了） |
| **TrueType** | `.ttf`<br/>`.ttc` | 2次ベジェ | SFNT | OS画面表示・Office・Webで広く現役 |
| <strong>OpenType（CFF系）</strong> | `.otf`<br/>`.otc` | 3次ベジェ（<code>CFF</code>/<code>CFF2</code>） | SFNT | 印刷・DTP・Noto CJK等の多漢字書体で主力 |
| <strong>OpenType（TrueType系）</strong> | `.ttf` / `.ttc`<br/>`.otc` | 2次ベジェ（<code>glyf</code>） | SFNT | 画面表示・可変フォント・IPAmj/文選明朝等で主力 |
| **WOFF2** | `.woff2` | SFNT内包（両輪郭可） | Brotli＋変換圧縮 | 現代のWebフォント配信の事実上の標準 |

## SFNTコンテナの内部構造と付与されるメタデータ

TrueTypeおよびOpenTypeフォントのファイル内部は、<strong>SFNT（Spline Font）</strong>と呼ばれる拡張可能なテーブルコンテナ構造を採っている。ファイル先頭には<strong>オフセットテーブル（SFNTヘッダ）</strong>があり、最初の4バイト（<code>sfntVersion</code>）で形式を識別する。具体的には、<code>0x00010000</code>ならTrueType（<code>glyf</code>）系、<code>OTTO</code>なら<code>CFF</code>/<code>CFF2</code>系、そして<code>ttcf</code>なら複数のフォントフェイスを1ファイルに束ねるTrueType/OpenType Collection（<code>.ttc</code>/<code>.otc</code>）であることを示す。

ヘッダの後には、4文字のASCIIタグ（大文字小文字を区別、4文字未満は末尾スペース詰め）で識別されるテーブルディレクトリが並び、各テーブルのチェックサム・先頭オフセット・バイト長が記録される。システム開発や障害解析で押さえておくべき主要テーブルは以下のとおりである。

| テーブルタグ | 分類 | 主な格納内容とシステム開発上の意味 |
|---|---|---|
| <code>head</code> | 全体制御 | 1 emあたりの座標単位（<strong>UPM</strong>：TrueTypeは2の累乗である2048、CFFは1000が慣例）、全体外接矩形、更新日時、ファイル全体のチェックサム調整値 |
| <code>maxp</code> | 全体制御 | 総グリフ数<strong><code>numGlyphs</code>（16ビット符号なし整数＝最大65,535〜65,536の壁の直接原因）</strong>、最大制御点数、最大命令長 |
| <code>cmap</code> | 符号対応 | UnicodeコードポイントからグリフID（GID）への対応表。BMP用Format 4、追加面用Format 12、SVS/IVS用Format 14 |
| <code>GSUB</code> / <code>GPOS</code> | 高度組版 | 字形置換（<code>locl</code>/<code>jp90</code>/<code>vert</code>/<code>ccmp</code>/<code>liga</code>）と位置調整（カーニング・マーク配置・約物詰め<code>chws</code>/<code>halt</code>） |
| <code>hhea</code> / <code>hmtx</code> | 横組み寸法 | 行の上下基準線と、各グリフの水平送り幅（Advance Width）・左サイドベアリング |
| <code>vhea</code> / <code>vmtx</code> / <code>VORG</code> | 縦組み寸法 | 縦書き時の送り高さ・上サイドベアリング・縦原点座標（CJK縦組版に不可欠） |
| <code>glyf</code> + <code>loca</code> | 輪郭（2次） | TrueTypeの2次ベジェ輪郭点・複合グリフ定義・ヒント命令本体と、GIDごとのオフセット索引 |
| <code>CFF </code> / <code>CFF2</code> | 輪郭（3次） | Compact Font Formatによる3次ベジェ輪郭とサブルーチン圧縮。<code>CFF2</code>は可変変位を内包 |
| <code>fvar</code> / <code>avar</code> / <code>gvar</code> / <code>STAT</code> | 可変 | デザイン軸定義・名前付きインスタンス（<code>fvar</code>）、軸の非線形写像（<code>avar</code>）、点変位デルタ（<code>gvar</code>）、スタイル属性（<code>STAT</code>） |
| <code>fpgm</code> / <code>prep</code> / <code>cvt </code> / <code>gasp</code> | ヒント | TrueTypeヒント仮想マシンの関数群・初期化プログラム・制御値テーブル・サイズ別のアンチエイリアス適用判定 |
| <code>COLR</code> / <code>CPAL</code> / <code>SVG </code> / <code>sbix</code> / <code>CBDT</code> | カラー | 多色絵文字等の描画データ（第8章参照）。モノクロ埋め込みビットマップは<code>EBDT</code>/<code>EBLC</code> |
| <code>name</code> / <code>OS/2</code> / <code>post</code> / <code>meta</code> | メタデータ | 書体名・ライセンス・ウェイト分類・埋め込み許可・グリフ名・言語タグ |

### 付与されているメタデータと実務上の落とし穴

フォントファイルは単なる輪郭データの袋ではなく、OS・アプリケーション・PDF生成エンジンが挙動を判断するための豊富な<strong>メタデータ</strong>を内包している。代表的なメタデータテーブルと、日本語・行政システム開発で頻発する落とし穴を確認しよう。

* <strong><code>name</code>テーブル（名称・識別子・ライセンス情報）</strong>：著作権表示（ID 0）、ファミリー名（ID 1）、サブファミリー名（ID 2）、一意識別子（ID 3）、フルネーム（ID 4）、バージョン（ID 5）、PostScript名（ID 6）、ライセンス記述・URL（ID 13/14）、組版用ファミリー／サブファミリー名（ID 16/17）を、プラットフォームIDおよび言語ID（英語<code>0x0409</code>、日本語<code>0x0411</code>等）の組み合わせで複数保持する。
* <strong>RIBBI制約による二重ファミリー名（ID 1/2 と ID 16/17）</strong>：旧来のWindows GDI系アプリケーションは、1つのファミリーにRegular・Italic・Bold・Bold Italicの4スタイル（RIBBI）しか束ねられない制約を持つ。そのためLight（300）やMedium（500）を含む書体では、ID 1に<code>Bunsen Mincho MJ Light</code>のような別ファミリー名、ID 2に<code>Regular</code>を入れて旧アプリで独立選択可能にしつつ、近代的な組版アプリ向けにはID 16に<code>Bunsen Mincho MJ</code>、ID 17に<code>Light</code>を設定して1ファミリーへまとめる二重設計が定石となっている。
* <strong>OS間のファミリー名解決の差異</strong>：メニュー表示用の日本語名とAPIに渡す英語ファミリー名は必ずしも互換ではない。実際に7万字規模の可変OTC書体（文選明朝）をmacOS 15のCore Textで検証した事例では、日本語名（<code>文選明朝</code>）の文字列をそのままAPIへ渡すと別書体へ切り替わってしまい、Core Textの一覧から対応する英語ファミリー名（<code>Bunsen Mincho</code>）を引いて渡す必要があった。クロスプラットフォームで帳票やUIを組む際は、書体名の解決テストをWindows・macOS・Linuxそれぞれで実施すべきである。
* <strong><code>OS/2</code>テーブル（分類・埋め込み許可・行間メトリクス）</strong>：ウェイト値（<code>usWeightClass</code>：300〜700等）、字幅分類、PANOSE分類、収録Unicode/コードページ範囲ビットに加え、実務上極めて重要なのが<strong>埋め込み許可フラグ（<code>fsType</code>）</strong>と<strong>行間メトリクス</strong>である。<code>fsType</code>が「編集可能」や「インストール可能」か、「印刷・プレビュー限定」か、「埋め込み禁止」かによって、PDF出力ソフトや帳票エンジンがフォントを埋め込めるかどうかが決まる。またアセンダ／ディセンダには<code>sTypoAscender</code>系・<code>usWinAscent</code>系・<code>hhea</code>系の3系統が並存するため、書体作成時の整合が取れていないとWindowsとmacOS・Webブラウザで行高やベースライン位置が微妙にずれる。
* <strong><code>post</code>・<code>meta</code>・<code>STAT</code>・<code>DSIG</code>テーブル</strong>：<code>post</code>テーブルは等幅判定（<code>isFixedPitch</code>）や下線位置、PostScriptグリフ名を持つが、Version 2.0で数万〜十数万字すべてのグリフ名を保持すると容量が肥大化するため、多漢字フォントではグリフ名を省略する<strong>Version 3.0</strong>を採るのが一般的である（グリフ名対応は別添の<code>sources.tsv</code>等で管理する）。<code>meta</code>テーブルは対応・設計対象言語（<code>slng</code>/<code>dlng</code>タグ）、<code>STAT</code>テーブルは可変軸のスタイル属性をアプリケーションへ伝える。また<code>DSIG</code>はフォントのデジタル署名テーブルであり、かつて旧バージョンのMicrosoft OfficeがOpenType機能を認識するための判定材料に利用していた経緯から、空のダミー<code>DSIG</code>を付与する慣行が長く残っていた。
* <strong>法的メタデータとライセンス整合</strong>：オープンソースフォントであっても、<strong>SIL Open Font License 1.1（OFL）</strong>の予約フォント名（RFN）規定や、<strong>IPAフォントライセンスv1.0</strong>の派生品における原版同梱・差し替え手順・名称変更義務など、権利条件が<code>name</code>テーブルおよび配布物メタデータと密接に結び付いている。改名やサブセット化を行う自動化パイプラインでは、著作権・ライセンス文字列（ID 0/13/14）の欠落・不整合がないかをCIで自動検証することが不可欠である。

## なぜ複数のフォントファイルに分かれるのか——65,536の壁とOTC・フォールバック実務

公共情報システムや多言語サイトの構築現場では、「なぜ1つのフォントファイルに全部まとめて配布してくれないのか」という疑問が繰り返し生じる。フォントが複数ファイルに分かれる背景には、単一の理由ではなく以下の<strong>5つの技術的・運用的・法的制約</strong>が重なっている。

1. <strong>OpenType 1.x の65,536グリフ上限（16ビットGID）</strong>：従来のOpenType/TrueType仕様では、グリフID（GID）が16ビット符号なし整数で表現されるため、1つのフォントフェイスに格納できるグリフ数は最大65,536個（実質65,535＋<code>.notdef</code>）に厳格に制限される。文字情報基盤（MJ）約6.1万グリフと行政事務標準文字の追加文字（GJ）約9,420字を合わせると約7.1万グリフに達し、さらにUnicode 18.0の全CJK統合漢字・SVS・IVD全6コレクションまで網羅した書体（文選KAGE等）では約12.6万グリフ（3面構成）に及ぶため、1フェイスに物理的に収まらない。
2. <strong>静的フォントのウェイト・スタイル分割</strong>：従来の静的フォントではLight・Regular・Medium・Bold・Italic等の各スタイルを別ファイルで配布する。可変フォント（後述）によって複数ウェイトを1ファイルへ統合できるようになったが、可変軸に非対応のレガシー帳票ミドルウェア等では依然として静的分割が必要となる。
3. <strong>地域字形・文字集合・スクリプトの分割（Pan-CJK設計）</strong>：同じUnicode符号位置でも日本（JP）・簡体字中国語（SC）・繁体字中国語（TC/HK）・韓国（KR）で標準字形が異なるため、地域ごとに別ファイル（またはSuper OTC内の別フェイス）として構成される。
4. <strong>ファイルサイズとWeb配信性能</strong>：数万〜十数万字を収めたフルCJKフォントは数十MB〜100MB超に達する。Webサービスでは初回表示の遅延を防ぐため、<code>unicode-range</code>によるチャンク分割やサーバー側でのWOFF2動的サブセット配信によって、必要な範囲だけを細切れに転送する設計が欠かせない。
5. <strong>ライセンス境界の分離</strong>：既存のオープンソースフォントを拡張する場合、収録グリフ群ごとにライセンスが異なることがある。たとえば文選明朝（Duo）では、IPAmj明朝を原版とするMJ面には<strong>IPAフォントライセンスv1.0</strong>、追加文字（GJ）面には<strong>SIL Open Font License 1.1</strong>が適用されるため、配布物上でも2つの面を独立したフォントとして分離して権利関係を明確に保つ必要がある。

### OpenType Collection（<code>.otc</code>／<code>.ttc</code>）の誤解と真の構造

複数のフォントフェイスを1つのファイルへまとめるコンテナが<strong>OpenType Collection（<code>.otc</code>／<code>.ttc</code>）</strong>である。ここで実務家が最も陥りやすい誤解が、「1つのOTCファイルに入れれば、1つの書体名で全フェイスが自動的に補完表示される」という思い込みである。

実際には、<strong>OTCは「合成フォント」ではなく「テーブル共有コンテナ」</strong>にすぎない。複数フェイス間で共通するテーブルのバイト列を共有してファイルサイズを節約する仕組みであり、Windows（DirectWrite/GDI）やmacOS（Core Text）は、仮に同一のファミリー名・スタイル名を持つ複数の面を1本のOTCに入れても<code>cmap</code>を統合したり自動フォールバックしたりせず、<strong>書体名の衝突や隠蔽</strong>を引き起こす。したがって多面OTCでは、たとえば<code>文選明朝</code>（MJ面）と<code>文選明朝 GJ面</code>（GJ面）、あるいは拡張漢字面（EX面）のように、面ごとに独立したファミリー名を付与するのが正しい設計である。

### OS・環境別のフォールバック統合と単一ファイル当用版

独立した複数面（MJ・GJ・EX等）を、アプリケーション側から見たときに1つの書体名のようにシームレスに使うには、各プラットフォームが備える<strong>フォントフォールバック設定</strong>を組み合わせる必要がある。

| 環境・用途 | 統合・回避の仕組み | 実務上のポイント・注意点 |
|---|---|---|
| **Windows** | レジストリ<strong>FontLink（<code>SystemLink</code>）</strong>／WPF <code>.CompositeFont</code> | FontLinkは<code>C:\Windows\Fonts</code>への全ユーザー導入と日英両名登録、サインアウトが必要。Wordの一部機能やAdobe系など独自描画アプリでは効かない場合がある |
| **Linux** | <strong>Fontconfig</strong>（<code>fonts.conf</code>の<code>&lt;alias&gt;&lt;prefer&gt;</code>） | 管理者権限不要でユーザー単位に設定でき、Pango・Cairo・ブラウザ等でMJ→GJ→EXの順に透過解決可能。<code>fc-match -s</code>で解決順を検証 |
| **macOS** | <strong>Core Text カスケード指定</strong> | システム共通の簡易フォールバック設定はないため、アプリ側で<code>CTFontCascadeListAttribute</code>を明示指定するか、書体を使い分ける |
| **Webブラウザ** | CSS <code>@font-face</code> + <strong><code>unicode-range</code></strong> | ブラウザは<code>.otc</code>の直接読込に非対応のため面別のTTF/WOFF2へ分割。範囲重複時は<strong>後から宣言されたルールが優先</strong>されるため、<code>EX → GJ → MJ</code>の順に宣言する |
| **単一ファイル必須の旧帳票** | <strong>当用版（Subset）フォント</strong> | 複数面フォールバック非対応の帳票製品向けには、実績のある文字を1フェイス（65,535グリフ以内）に絞り込んだ当用版（デジタル庁「行政事務標準当用明朝フォント」等）を利用 |

## 可変フォント（Variable Fonts）の仕組みと多漢字設計の実測知見

2016年のOpenType 1.8で導入された<strong>可変フォント（OpenType Font Variations）</strong>は、1つのフォントファイル内に標準マスターと座標の変位（デルタ）データを格納し、ウェイト（<code>wght</code>）や字幅（<code>wdth</code>）などのデザイン軸を連続値で変化させる技術である。

可変フォントの動作は以下の主要テーブル群で支えられている。

* <strong><code>fvar</code></strong>：デザイン軸（最小値・既定値・最大値）と名前付きインスタンス（300 Light、400 Regular、700 Bold等）を定義する。
* <strong><code>avar</code></strong>：ユーザー指定の正規化軸座標を非線形の折れ線写像で補正し、見た目上の太さの伸びを自然にする。
* <strong><code>gvar</code>（TrueType系）</strong>／<strong><code>CFF2</code>（CFF系）</strong>：各グリフの制御点が軸移動に伴ってどれだけ動くかという変位量を格納する。特に<code>gvar</code>では、移動量を省略した点を前後の変位指定点から自動補間する<strong>IUP（Interpolation of Unreferenced Points）</strong>という仕組みにより、大幅な容量削減が可能になっている。

### 多漢字における太さ設計と容量最適化の実測

欧文と異なり、画数が1画から30画超まで極端に幅広い漢字を可変フォント化することには特有の難しさがある。明朝体の輪郭を単純に一律膨張させると、細い横画や複雑な字の内白（カウンター）が即座に潰れてしまう。

たとえば<code>sorane-dev/moji</code>の文選明朝における「口」の実装では、ウェイト400から700へ変化させる際、<strong>上の横画は約24.9から26.1（1000 UPM換算）に抑える一方、左の縦画だけを64.0から106.7へと大きく太らせている</strong>（黒みを一律膨張で再現しようとすると横画は約50.8まで太ってしまう）。この部位ごとの非対称な変位を制作時に機械学習モデルで予測・補正し、最終的なフォントファイルには<code>glyf</code>＋<code>gvar</code>の変位デルタとして書き出す。表示側アプリケーションは機械学習モデルを一切持たず、<code>fvar</code>→<code>avar</code>→<code>gvar</code>の線形補間だけで任意の中間ウェイト（例：473）を高速に生成できる。

さらに容量面でも、初期の<code>CFF2</code>（3次曲線）版と、最適化後の<code>glyf</code>＋<code>gvar</code>（2次曲線）版とでは劇的な差が現れた。文選明朝（MJ＋GJの2面、約7.1万グリフ）の実測比較を以下に示す。

| 構成（MJ・GJ 2面、<code>wght</code> 300〜700） | 平均点数 / グリフ（MJ / GJ） | 容量 | 容量削減率 |
|---|---|---|---|
| <code>CFF2</code>（3次曲線・初期可変版 v0.10.0） | 445.16 / 642.11 | 239.78 MB | — |
| <code>glyf</code> + <code>gvar</code> 全中間マスター保持 | 135.92 / 146.75 | 91.68 MB | 61.76% |
| <strong><code>glyf</code> + <code>gvar</code> IUP省略＋選択的中間マスター（軽量版 v0.11.0）</strong> | 135.92 / 146.75 | <strong>72.31 MB</strong> | <strong>69.84%</strong> |
| 同上＋原版TrueTypeヒント命令保持（画面版 v0.11.0） | 135.92 / 146.75 | 93.21 MB | 61.13% |

ゼロ誤差でIUP補間復元できる点の変位だけを省き、中間で輪郭が崩れやすいMJ 4,093グリフ・GJ 516グリフに限って<code>wght=500</code>の独立変位を残すことで、品質と大幅な軽量化（約70%削減）を両立できることが実証されている。

### 可変フォントのPDF出力とテキスト抽出における実装上の罠

可変フォントは画面表示だけでなく帳票・PDF出力でも普及が進んでいるが、実測検証からは見落としがちな2つの落とし穴が浮かび上がっている。

* <strong>軸指定のみによるPDFウェイト潰れ</strong>：LinuxのPango 1.57.0＋Cairo 1.18.4を用いて同一PDF内にウェイト300・400・473・700を混在出力した検証（10面×各64字形＝延べ640字形）では、可変軸（<code>wght=473</code>等）だけを指定した場合、<strong>473と700が640字形すべてで同一画素列に潰れてしまう</strong>現象が確認された。一方、<code>Pango.FontDescription</code>で書体選択用の太さ（<code>set_weight</code>）と可変軸（<code>set_variations</code>）を併用したところ、全640字形で太さに応じて正しく濃度が増加した。
* <strong>同一GID共有時のPDFテキスト抽出の差異</strong>：複数の符号列（例：「博」の<code>U+535A U+E0102</code>と基底<code>U+535A</code>、あるいは<code>U+535A U+E010B</code>と<code>U+2B9E4</code>）が同じグリフIDを共有しているフォントからPDFを生成し、抽出器を比較したところ、Poppler（<code>pdftotext -raw</code>）では全30ページで入力どおりの符号列が復元できた一方、<code>pypdf 7.4.2</code>では上記2パターンがそれぞれ別符号列へ逆引き・変化する結果となった。公文書や氏名帳票では、<strong>PDFから逆抽出したテキストを原本扱いせず、元の符号列を別途データとして保持する設計</strong>が不可欠である。

## ヒンティング（Hinting）の原理と極小サイズにおける異体字崩壊

ベクタフォントの輪郭を画面のピクセル格子へ変換する際、特に<strong>12〜24 ppem（pixels per em：1 emあたりの実ピクセル数）</strong>程度の小さなサイズでは、1画素に満たない細い横画が途切れて消えたり、画と画の隙間（内白）が黒く潰れたりする。この問題を緩和するため、輪郭点の座標をピクセル格子へ意図的にスナップ・補正する技術が<strong>ヒンティング（Hinting）</strong>である。なお、ブラウザ上での実ピクセル数（ppem）はおおよそ「CSSの<code>px</code>値 × <code>devicePixelRatio</code>」で近似される（16 CSS pxは倍率1なら16 ppem、倍率2の高密度画面なら32 ppemに相当する）。

### 3つのヒンティング方式とOS描画エンジンの哲学

ヒンティングにはアプローチの異なる3つの方式があり、OSやレンダラーによって採用方針が大きく分かれる。

| 方式 | 仕組み・テーブル | 利点 | 多漢字・可変での課題 |
|---|---|---|---|
| **TrueType バイトコードヒント** | <code>fpgm</code>/<code>prep</code>/<code>cvt </code>/<code>glyf</code>内の仮想マシン命令で制御点番号を直接移動（<code>gasp</code>で適用サイズ指定） | 低解像度・モノクロ表示での精密な線幅・隙間制御が可能 | 容量が大きい（文選明朝2面で<strong>約20.9 MB増</strong>）。点番号が変わると流用不可。可変軸で点が動くと命令と矛盾し墨量が逆転しうる |
| **CFF / CFF2 ステムヒント** | 水平・垂直ステム位置やブルーゾーンを宣言的に記述しラスタライザが解釈 | 輪郭の点番号変更に比較的強く、データがコンパクト | 解釈は描画エンジン側の品質に依存 |
| <strong>自動ヒント（Autohinting）</strong> | フォント内命令に頼らず描画エンジン（FreeTypeのNormal / Light等）が輪郭を解析して自動補正 | ヒントなし軽量版フォントでも小サイズで視認性を改善可能 | 書体やサイズによって内白が余計に開く／墨量が揺れる場合がある |
| **OS別の描画哲学** | Windows（DirectWrite/ClearType）は格子スナップ重視。macOS（Core Text）は原則ヒント命令を無視し輪郭忠実・高DPIを重視 | それぞれの環境で一貫した美観 | 同一フォントファイルでもOSやCairo設定（<code>NONE</code>/<code>SLIGHT</code>/<code>MEDIUM</code>/<code>FULL</code>）で見え方が一変する |

実際、文選明朝 画面版（原版のTrueTypeヒント命令を保持）を可変ウェイトで描画した検証では、命令がウェイト400の点配置を前提に作られているため、16実pxで太さを段階的に上げた際に隣接ウェイト間で<strong>墨量が2%超も逆に減少する字形がMJ面200字・GJ面16字</strong>確認されている。可変フォントに静的時代のヒント命令を単純流用できないことを示す好例である。

### 実測データが示す「12pxでの異体字崩壊」

公共情報システムの氏名確認や戸籍・登記業務の画面設計において、ヒンティングに関して最も深刻な知見が<strong>極小サイズにおける異体字の崩壊（全画素一致）</strong>である。FreeType 2.13.2を用いて文選明朝（Duo v0.11.0・太さ400・濃度しきい値128）を実測した結果から、3つの重要な傾向が明らかになっている。

1. **48実px以上ではヒントの差がほぼ消える**：MJ面61,349字における内白（囲まれた白い領域）の保持率（192px基準との位置対応率）は、16実pxでは補正なし<strong>3.04%</strong>に対して自動Normal<strong>51.29%</strong>・原版ヒント命令<strong>51.84%</strong>と劇的に変わる一方、48実pxでは補正なし<strong>98.78%</strong>・自動Normal<strong>98.74%</strong>・原版ヒント命令<strong>98.75%</strong>とほぼ完全に収束する。
2. **明朝とゴシックで自動ヒントの効き方が逆転する**：GJ全9,420字の内白再現度（4配置×3しきい値合算のF1値、24実px）では、明朝体は細い横画が保たれやすいため補正なし<strong>0.496</strong>から自動Normal<strong>0.649</strong>へ大きく改善する。一方、元から縦横の線幅が太いゴシック体では、補正なし<strong>0.790</strong>が自動Normal<strong>0.768</strong>やLight<strong>0.784</strong>を上回った。
3. **ヒント補正によって法的に別の異体字が全画素完全一致してしまう**：MJ面の異体字8,262組を12実px・太さ400で比較したところ、原版ヒント命令を適用した状態では「博」（<code>U+535A U+E0106</code>と<code>U+535A U+E0105</code>）や「直」を含む<strong>4組がグレースケールの段階でも全画素完全一致</strong>した（濃度128で二値化すると<strong>260組</strong>が一致）。14実pxでも「博」を含む1組が一致したまま残り、16実pxで初めて差が復活する。さらに太さを300〜700まで1刻みで走査すると、12実pxでは<strong>太さ399で「圖」（<code>U+5716 U+E0103</code>と<code>U+5716 U+E0102</code>）が全画素一致に加わり</strong>（390〜394と396〜399で一致、間の395では差が残る）、太さを上げれば必ず見分けやすくなるわけではないことが判明した。一方、<strong>補正なし12実pxでの全画素一致は0組</strong>であった。また同じLinux環境でも、Pango＋Cairoのヒント設定を<code>DEFAULT</code>／<code>MEDIUM</code>／<code>FULL</code>にすると「博」の差が消え、<code>SLIGHT</code>にすると24画素の差が残る。ヘッドレス検証したChrome・Firefox・WebKitのCanvas描画では「博」の2字形に差が残った。

つまり、画面上で2つの異体字が「まったく同じ見た目」で表示されていたとしても、<strong>裏側のUnicode符号列とグリフIDは別物</strong>なのである。これを踏まえた実務上のサイズ・用途別ガイドラインを以下にまとめる。

| 表示サイズ・用途 | 推奨する実装・運用指針 |
|---|---|
| **48実px以上・印刷・高密度画面** | ヒント命令なしの軽量版をそのまま使用。ウェイト連続性と輪郭忠実性を最大化できる |
| **24〜32実px程度の本文表示** | 実アプリ・実OSで既定描画を確認。明朝で細い横画が薄い場合のみ自動ヒントや軽量／画面版を比較し、ゴシックはまず補正なしを基準に評価 |
| **12〜16実px程度の一覧・表組み** | 視認性を高めるため自動ヒント等を比較しつつ、微細な異体字の判別が必須な項目には必ず拡大表示導線を設ける |
| **氏名・住所・異体字の照合画面** | <strong>小サイズ表示だけを根拠にした目視判定を禁止</strong>し、拡大字形と併せてIVSを含むUnicode符号列およびMJ／GJ文字図形名を併記する |

## 多漢字タイポグラフィと日本語組版の設計工学

文字コード仕様が符号位置の正確さを担保しても、7万〜12万字に及ぶ行政文字・異体字が紙面や画面上で破綻なく読めなければ、文字基盤として実用にならない。ここでは、本書の本文書体である文選明朝（`sorane-dev/moji`）の開発・実測から体系化された<strong>多漢字タイポグラフィと日本語組版の設計工学</strong>を、①日本語組版とOpenType機能、②部品合成と文脈仕上げ、③7軸の独立品質評価、④アウトライン衛生と圧縮の4つの観点から整理する。

### 日本語組版の「色味」・仮名字面・和欧混植・約物・縦組み（UAX #50）

日本語の文書は、画数1画の「一」から30画超の「鬱」「𰻝」に至る漢字、曲線主体の平仮名・片仮名、プロポーショナル幅のラテン文字・数字、さらに句読点や括弧類（約物）が1行の中に混在する極めて高難度な組版対象である。実用書体として破綻させないためには、`cmap` による文字割当だけでは不十分であり、以下の4つの設計要素を統合する必要がある。

* <strong>組版色味（Typographic Color Balance）と仮名の字面設計</strong>：紙面全体を少し離れて眺めたときに濃淡のムラがなく均一なグレー（黒み）に見える性質を<strong>組版色味</strong>と呼ぶ。すべての文字を全角仮想ボディ（1 em）いっぱいへ一律に描くと、高画数漢字は黒く潰れ、画数の少ない仮名は大きく間延びして行ががたついて見える。そのため日本語書体では、高画数漢字の懐（ふところ・内白）を広く確保する一方、<strong>仮名の字面を漢字よりわずかに小さく設計する</strong>（文選明朝の設計プロファイルでは漢字比で約94%の字面・小書き仮名はさらに独立比率で調整）。これにより漢字と仮名が自然なリズムで噛み合い、長文の可読性が飛躍的に高まる。
* <strong>和欧混植とプロポーショナル欧文のベースライン整合</strong>：和文中に全角等幅の英数字を混ぜると著しく間延びする一方、欧文フォントを無調整に混ぜると和文中心線と欧文ベースラインが浮き沈みする。和文の視覚的重心に合わせて欧文ベースラインとエックスハイトを正規化し、プロポーショナル送り幅（`hmtx`）とカーニング（`GPOS kern`）を備えることが和欧混植の基本となる。
* <strong>約物の文脈詰め（<code>GPOS chws</code>／<code>halt</code>／<code>palt</code>／<code>vchw</code>）</strong>：日本語の句読点「`、。`」や括弧「`（）「」`」は全角1マス内の特定象限（左下・右寄せ・左寄せ等）に配置されるため、「`。」（`」のように約物が連続すると1マス分の不要な大アキが生じる。JIS X 4051およびW3C JLREQが定める約物詰めの原則をフォント側で支えるのが、OpenTypeの<strong><code>GPOS chws</code>（Contextual Half-Width Spacing：文脈に応じた自動半角詰め）</strong>、縦組み用の<strong><code>vchw</code></strong>、および手動・組版エンジン制御用の<strong><code>halt</code></strong>（半角幅）・<strong><code>palt</code></strong>（プロポーショナル幅）である。これらを適切に実装しておけば、対応ブラウザや組版エンジン（HarfBuzz／`sorane-typeset`等）上で特別なマークアップなしに引き締まった日本語組版が得られる。
* <strong>縦組みとUAX #50（Unicode Vertical Text Layout）</strong>：公文書・法令・書籍で今なお重要な縦書きでは、漢字・仮名は正立のまま配置し、長音符「`ー`」・括弧類・三点リーダ「`…`」・小書き仮名の一部は縦組み専用字形へ置換し、欧文単語や一部記号は90度時計回りに回転させる必要がある。Unicodeでは各文字の縦組み時の既定の向きを<strong>UAX #50（<code>Vertical_Orientation</code>プロパティ）</strong>として以下の4分類で定義しており、フォント側が<strong><code>GSUB vert</code></strong>（縦組み字形置換）と<strong><code>vmtx</code>／<code>VORG</code></strong>（縦送り幅・縦原点座標）を正確に実装することで、横組み・縦組み双方で一貫した組版が成立する。

| UAX #50 分類 | 意味 | 代表的な文字例とフォント側の役割 |
|---|---|---|
| <strong><code>U</code>（Upright）</strong> | 正立のまま縦に並べる | 漢字、平仮名、片仮名、全角数字・記号（`vmtx`/`VORG`で縦送りを制御） |
| <strong><code>R</code>（Rotated）</strong> | 90度時計回りに回転させる | ラテン文字、ASCII数字、欧文約物（横組みグリフを回転して配置） |
| <strong><code>Tu</code>（Transformed, fallback Upright）</strong> | 専用縦字形へ置換（なければ正立） | 小書き仮名（`ぁっゃ`等）、踊り字、一部記号（`GSUB vert`で位置・形状補正） |
| <strong><code>Tr</code>（Transformed, fallback Rotated）</strong> | 専用縦字形へ置換（なければ回転） | 長音符「`ー`」、括弧「`（）「」`」、波ダッシュ「`〜`」、三点リーダ「`…`」（`GSUB vert`が必須） |

### 部品合成（KAGE）と共有部首・文脈仕上げ・マスター互換性

約7万字の行政事務標準文字や約10万字超のUnicode全CJK漢字に対して、複数ウェイトの輪郭をすべて人手で描くことは現実的ではない。そこで第8章でも触れたとおり、漢字を偏・旁・冠や個別の筆画（縦画・横画・払い・折れ等）の構成データからプログラム的に合成する<strong>KAGE（漢字部品合成）</strong>が活用される。

しかし、素朴な部品の貼り合わせだけでは商業印刷や行政帳票に耐える書体にはならない。実際の開発では、以下の3段階の工学的処理が品質の分水嶺となる。

1. <strong>共有部首の統一設計</strong>：さんずい・きへん・しんにょう・くさかんむりといった頻出部首が字ごとにバラバラの設計だと、文書全体の統一感が失われる。`sorane-dev/moji`では共有部首プロファイル（`bunsen-aesthetic`）により代表的な部首を統一部品へ差し替え、数万字を通じた書体の骨格一貫性を確保している。
2. <strong>文脈仕上げ（Contextual Finish）と光学補正</strong>：明朝体では、横画の右端のウロコ、縦画の起筆・収筆、交差点の墨だまり（インク・トラップ）の大きさを、周囲の画の込み具合やウェイトに応じて繊細に変える必要がある。画数が少ない字では堂々と描き、画数が密集した字ではウロコや端部を抑制する文脈仕上げを施すことで、高画数異体字の視認性と明朝体らしい品格を両立できる。
3. <strong>可変フォントのマスター間アウトライン互換性</strong>：可変フォント（Light〜Boldの4マスター等）を部品合成から生成する場合、すべてのマスター間でパス数・制御点数・描画順序が1点たりとも食い違うと補間が破綻する。部品合成パイプラインでは、全グリフに対してマスター間の幾何学的互換性を自動検証（非互換部品0件の保証）する仕組みが不可欠である。この「部品をパラメータ付きで再利用し、可変軸と連動させる」設計思想は、後述する次世代規格<strong><code>VARC</code></strong>の先駆けでもある。

### 「正解画像の模倣」から脱却する7軸の独立品質評価

数万〜十数万字規模の多漢字フォントや自治体向け外字セットを運用する際、最も難しいのが<strong>品質保証（QA）の方法論</strong>である。人手による全数目視検品は不可能である一方、既存の単一フォント（IPAmj明朝等）を「ピクセル一致の正解画像」として機械評価してしまうと、旧フォントが抱える画線ムラや可変非対応の制約まで模倣・固定化してしまう欠点がある。

そこで `sorane-dev/moji` では、評価の役割を明確に2つへ分離した。すなわち、既存公式フォント（IPAmj明朝およびデジタル庁追加文字明朝）は<strong>「点画の有無・字体の正しさ・異体字の弁別が正しいか」を検証する正字審判（Orthographic Oracle）</strong>に徹させ、書体としての造形・組版・バイナリ品質そのものは、特定の教師画像に依存しない<strong>独立した7軸の指標（Intrinsic Quality Framework）</strong>で全グリフを自動計測する方式を確立した。

| 品質軸 | 主な自動計測項目と防げる実務トラブル |
|---|---|
| <strong>1. 構造整合性</strong> | T字接合部の隙間・突き出し検出、閉じた内白（カウンター）の連続ベクタ漏れ、枠外はみ出し（字画の途切れ・欠損防止） |
| <strong>2. 懐の開口と極小可読性</strong> | 閉空間の内接円径・開口部の最小幅、128 / 48 / 24 / 16 px多解像度での内白保持、19画以上の高画数漢字の潰れ検証 |
| <strong>3. 組版色味（墨量均一性）</strong> | 画数帯ごとの墨量平均・標準偏差・P10–P90分布、高画数/低画数比、仮名/漢字比、縦横線コントラストの適正化 |
| <strong>4. ファミリー・部品一貫性</strong> | 縦横ステム幅の変動係数、共有部首の一貫性、ウェイト300〜700間の単調増加と可変フォントマスター互換性 |
| <strong>5. 組版・約物・和欧混植・IVS</strong> | 約物の象限配置、欧文ベースラインとプロポーショナル幅、参照画像なしのIVS字形差弁別、SFNTテーブル整合検証 |
| <strong>6. アウトライン衛生</strong> | 開いたサブパス、曲線極値点（Extrema）欠落、鋭角スパイク、微小線分、非有限座標・過剰コマンド数の排除 |
| <strong>7. 部品合成品質（KAGE）</strong> | 部品再利用比率、極小画線の抑止、外接枠変換の歪み・階層深さの監査 |

こうした決定論的な品質スコアと自動回帰ゲート（スコア悪化時にビルドを停止する仕組み）をCIへ組み込むことで、人手では把握しきれない数万字規模の書体・外字資産であっても、改訂のたびに品質を数値で保証し続けることができる。

### アウトライン衛生とCFFサブルーチン圧縮（描画安定性と配信サイズの両立）

多漢字タイポグラフィの品質は、人間の目に見える造形だけでなく、フォント内部の幾何学データ（アウトライン衛生）と圧縮工学によっても左右される。輪郭曲線の上下左右端にあるべき<strong>極値点（Extrema）の欠落</strong>、折り返すような<strong>ヘアピン曲線</strong>、水平・垂直であるべき制御点ハンドルの微小なズレが残っていると、ラスタライザの誤塗り潰し、ヒンティングの破綻、PDF変換エラーやファイル肥大化の原因となる。

実際、`sorane-dev/moji` において軸揃えハンドルのスナップ・ヘアピン除去・輪郭始点の正規化といったアウトライン衛生処理を施した上で、CFF1輪郭に対し<strong>4パスの入れ子サブルーチン圧縮</strong>（共通する筆画・ウロコ・部品の描画命令列をサブルーチンへ抽出し、Webブラウザのフォント検証器OTSの上限に収まるよう制御）を適用したところ、GJ 500字のBold OTFにおいて描画誤差ゼロ（`draw_err=0`）のまま<strong>ファイルサイズを32.17%削減（569 KB → 386 KB）</strong>できることが実証された。文字コードからフォント・組版までを一貫した文字基盤として設計する上では、このような幾何学検証とバイナリ最適化の積み上げが、印刷品質・画面可読性・Web配信性能のすべてを支えている。

## 次世代フォント標準化動向：Beyond 64K（ISO/IEC 14496-22:2026）とVARC

OpenType 1.xが抱えてきた65,536グリフの上限や多漢字可変フォントの容量肥大化を根本から解消するべく、HarfBuzzやGoogleを中心とした「Boring Expansion」提案がMPEG（ISO/IEC JTC 1/SC 29）で審議されてきた。この取り組みは2025年のFDIS（最終国際規格案）化と2026年春の投票を経て、<strong>2026年7月15日にISO/IEC 14496-22:2026（Open Font Format 第5版）</strong>として正式発行された。

```mermaid
flowchart LR
  L1["現行: 16bit GID<br/>上限 65,535字"] --> N1["Beyond 64K<br/>24bit GID<br/>約1,677万字"]
  L2["現行: 個別輪郭<br/>+ gvar<br/>多漢字で肥大"] --> N2["VARC<br/>可変部品の<br/>動的再利用"]
  L3["現行: 形式二分<br/>glyf=2次<br/>CFF=3次"] --> N3["glyf v1 (3次)<br/>+ avar2<br/>拡張軸写像"]
  style L1 fill:#f4f7fb,stroke:#1c355e
  style L2 fill:#f4f7fb,stroke:#1c355e
  style L3 fill:#f4f7fb,stroke:#1c355e
  style N1 fill:#e8eef7,stroke:#1c355e,stroke-width:2px
  style N2 fill:#e8eef7,stroke:#1c355e,stroke-width:2px
  style N3 fill:#f9f6ee,stroke:#8a6d3b,stroke-width:2px
```

第5版で導入された中核技術は以下の4点である。

1. <strong>Beyond 64K（<code>b64k</code>：24ビットGID拡張）</strong>：グリフ識別子（GID）を16ビットから<strong>24ビット（最大16,777,216グリフ）</strong>へ拡張する。これにより、約7万字の行政事務標準文字（MJ+）も、約10万字超のUnicode全CJK漢字と全IVDコレクションも、将来は1つのフォントフェイスへ無理なく収容できるようになる。また、非対応の旧アプリケーションへ渡された際の振る舞い（拒否・縮退等）をフォント開発者が制御する後方互換機構も組み込まれている。
2. <strong>Variable Components（<code>VARC</code>）</strong>：漢字の偏・旁・冠のような共通部品を、拡大縮小・移動・回転や可変軸パラメータ付きで再利用・合成するためのテーブル仕様である。第8章で触れたKAGE（漢字部品合成）の発想をフォントファイル規格のネイティブ機能として取り込んだものに近く、多漢字可変フォントのファイルサイズを大幅に圧縮できると期待されている。
3. <strong><code>glyf</code>テーブル Version 1（3次ベジェ曲線対応）</strong>：従来2次ベジェ曲線に限られていたTrueType系<code>glyf</code>テーブルで、3次ベジェ曲線を直接記述できるようになり、輪郭形式の変換劣化やツールチェーンの分断を緩和する。
4. <strong><code>avar2</code>（拡張軸マッピング）</strong>：複数デザイン軸間の相互作用を柔軟かつコンパクトに記述し、冗長なマスター輪郭を減らせる。

### 公共情報システムにおける冷静な移行見通し

国際標準が成立したことは極めて大きな節目だが、<strong>規格発行＝ただちに現場で配布可能ではない</strong>点には冷静な見極めが必要である。Windows（DirectWrite/GDI）・macOS（Core Text）・Linux（FreeType/HarfBuzz/Fontconfig）の各OSレンダラー、主要ブラウザ、オフィスソフト、自治体向け帳票ミドルウェア、そして<strong>特に16ビットのCID/GID前提を広く抱えるPDF規格やPDFビューア</strong>が全面的にBeyond 64Kへ追随するには、数年単位以上の移行期間を要する。

したがって当面の公共情報システム開発においては、本章で解説した<strong>多面OTC＋OS別フォールバック設定、当用フォント、WOFF2動的サブセット配信</strong>が引き続き現実解である。さらに技術仕様が24ビットGID化しても、<strong>異なるオープンソースライセンス（IPAフォントライセンスとSIL OFL等）に属するグリフ群の法的分離問題</strong>は技術だけでは解消しない点も忘れてはならない。次章では、これらのフォント資産を実際に動かすOS・データベース・Web・PDFといった各基盤レイヤーでの文字コード実装を掘り下げる。
