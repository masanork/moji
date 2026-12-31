<p class="chapter-kicker">CHAPTER 11 · 第11章</p>

# OS・DB・Web・PDFにおける文字コードの実装

前章ではフォントファイルの内部構造、メタデータ、ヒンティング、次世代規格を確認した。実際の公共情報システムでは、文字コードとフォントは単体で機能するわけではなく、OS・ファイルシステム・テキストシェーピングエンジン・データベース（RDBMS）・Webブラウザ・PDFといった各レイヤーの実装が噛み合って初めて正しく表示・検索・保存される。本章では、現代のシステムを構成する主要基盤における文字コードと外字の実装を解説する。

## 主要OSにおける文字コード実装

### Windows

Windowsの日本語文字コードは、**内部処理のUnicode（UTF-16）化**と、**レガシー互換のためのコードページ932（CP932／Windows-31J）の温存**という二層構造で発展してきた。

Windows 3.0以前のMS-DOS時代は、NEC PC-98シリーズやIBM DOS/Vなどメーカーごとに漢字字形（JIS78/JIS83）や独自拡張文字が異なっていた。1993年発売の日本語版**Windows 3.1**では、TrueTypeフォント（MS 明朝・MS ゴシック、JIS90字形準拠）が標準搭載されるとともに、NEC特殊文字・NEC選定IBM拡張文字・IBM拡張文字を統合した**CP932**が整備され、PC間の日本語表示・外字環境が初めてプラットフォームレベルで統一された。続くWindows 95/98/Me（9x系）はメモリ制約と既存資産互換のためCP932を主軸としたが（VFATファイル名のUCS-2格納や限定的なUnicode API・MSLU `unicows.dll` は存在）、ビジネス向けの**Windows NT系**（NT 3.1以降）は当初からカーネルとWin32 Wide APIの内部文字コードにUnicode（NT 3.x/4.0では**UCS-2**、Windows 2000以降でサロゲートペア対応の**UTF-16**）を採用した。

なお、Shift_JISベースのCP932は構造上**JIS X 0212（補助漢字）を符号化できない**。Windows 2000/XPでJIS X 0212補助漢字が利用可能になったのは、CP932ではなく**Unicode（UTF-16）経路**によるものである。

| OSバージョン（日本語版主な時期） | 内部Unicode | サロゲートペア | IVS | 主なJIS対応・備考 |
|---|---|---|---|---|
| Windows 3.1（1993年） | 非対応（CP932） | 非対応 | 非対応 | JIS X 0208-1990（JIS90字形）、TrueType導入 |
| Windows 95/98/Me（1995〜2000年） | 限定的（CP932主体） | 非対応 | 非対応 | JIS X 0208-1990（VFATファイル名はUCS-2） |
| Windows NT 3.x（1993〜1995年） | Unicode 1.1（UCS-2） | 非対応 | 非対応 | JIS X 0208-1990、NTFS・Wide APIでUCS-2採用 |
| Windows NT 4.0（1996年） | Unicode 2.0（UCS-2） | 非対応 | 非対応 | JIS X 0208-1990 |
| Windows 2000（2000年） | Unicode 2.1/3.0（UTF-16） | 限定的 | 非対応 | Unicode経由でJIS X 0212対応 |
| Windows XP（2001年） | Unicode 3.0/3.1（UTF-16） | 対応（要設定/フォント） | 非対応 | Unicode経由でJIS X 0212対応 |
| Windows Vista（2007年一般発売） | Unicode 4.1/5.0（UTF-16） | 対応 | 非対応 | <strong>JIS X 0213:2004（JIS2004字形）</strong>標準化、メイリオ導入 |
| Windows 7（2009年） | Unicode 5.1/5.2（UTF-16） | 対応 | 限定的対応 | DirectWrite等でIVS描画に対応開始 |
| Windows 8 / 8.1（2012〜2013年） | Unicode 6.0〜6.3（UTF-16） | 対応 | 標準対応 | MS-IMEからのIVS入力・描画を強化 |
| Windows 10（2015年〜） | Unicode 7.0〜13.0（UTF-16） | 対応 | 標準対応 | 1803でUTF-8ベータ設定、1903でメモ帳既定UTF-8化・アプリ単位UTF-8マニフェスト推奨 |
| Windows 11（2021年〜） | Unicode 13.0〜16.0＋（UTF-16） | 対応 | 標準対応 | 継続更新。UTF-8マニフェストによるネイティブUTF-8対応を推進 |

Windows 10 バージョン1903（2019年）以降では、メモ帳の既定エンコーディングがCP932から<strong>UTF-8（BOMなし）</strong>へ切り替わり、アプリケーションマニフェストに`<activeCodePage>UTF-8</activeCodePage>`を宣言することでANSI API経由でもUTF-8を扱う方法がMicrosoftから正式に推奨されている。

#### Windows VistaのJIS2004字形変更とIVS導入の教訓

2007年に一般発売されたWindows Vistaでは、標準フォント（「メイリオ」および「MS 明朝／ゴシック Ver.5.0」）がJIS X 0213:2004（JIS2004）の例示字形へ一斉に切り替わった。その結果、同じ文字コードのデータであっても、Windows XP以前とVista以降で見た目が変化する問題が社会的な混乱を引き起こした。

* **「葛」の字形問題**：JIS90では下部が「ヒ」となる字形（葛󠄂）が例示されていたが、JIS2004では下部が「人」となる字形（葛）へ変更された。東京都葛飾区では本来の字形が表示できるようになった一方、2004年（平成16年）に市制施行した奈良県葛城市では、当時パソコンで一般に表示された「ヒ」の字形（葛󠄂）を市名に採用していたため、Vista以降で意図と異なる字形が表示される事態が生じた（現在では両字形とも行政手続上同等に扱われている）。
* **一点しんにょうと二点しんにょうの問題**：JIS2000まで一点しんにょうで表示されていた表外漢字（「辻」「謎」「遡」「逢」など。なお常用漢字の「辺」「道」は変更対象外）が、JIS2004で二点しんにょう（辻󠄂 → 辻）へ変更され、氏名や帳票の見た目が変わった自治体・官公庁では一時的にJIS90互換フォントを導入して急場をしのぐ対応が行われた。
* <strong>「鯖」の字形問題（円鯖・月鯖問題）</strong>：表外漢字「鯖」（`U+9BD6`）の旁「青」の下部は、JIS78では康熙字典体の「円」（円鯖：`鯖󠄃`）だったが、JIS83／JIS90で常用漢字「青」に合わせた「月」（月鯖：`鯖󠄂`）へ変更されWindows XP以前で広く定着した。JIS2004で再び印刷標準字体の「円鯖」へ戻されたことで、Vista以降で表示が一斉に変わり（「錆」「瀞」等も同様）、自治体や印刷現場で大きな混乱を招いた。

この経験がOSレベルで字形を明示指定する**IVS**の必要性を決定づけ、Windows 7以降でDirectWriteおよびMS-IMEのIVS対応が実装されたことで、「葛」と「葛󠄂」、「辻」と「辻󠄂」、「鯖󠄃」（円鯖）と「鯖󠄂」（月鯖）を同じOS上で安全に書き分けられる基盤が整った。

#### Windows APIのANSI版とUnicode版

Win32 APIには、コードページ（CP932等）を受け取るANSI版（末尾`A`、例：`CreateFileA`、`lstrlenA`）と、UTF-16を受け取るUnicode版（末尾`W`、例：`CreateFileW`、`lstrlenW`）の2系統が存在する（なおC標準ライブラリの`strlen`/`wcslen`も同様にバイト列とワイド文字で区別される）。新規のWindowsアプリケーションでは原則としてUnicode版APIまたはUTF-8マニフェストを用いるべきである。

### macOSおよびiOS

Appleの旧Classic Mac OS（漢字Talk〜Mac OS 9）では、Shift_JISを独自拡張した**MacJapanese**が一貫して使用されていた（丸囲み数字や記号配置がCP932と異なり、Windowsとのデータ交換で文字化けの原因となった）。2001年の**Mac OS X**（現macOS）への刷新でUNIX（Darwin）ベースのアーキテクチャへ全面移行し、iOS／iPadOSとも共通のUnicode基盤を持つに至った。

macOSとiOSの文字コード実装には、レイヤーごとの重要な特徴がある。

* **ファイルシステム層（UTF-8とHFS+ NFD問題）**：POSIX層およびファイル名はUTF-8で扱われる。かつての標準ファイルシステムであった<strong>HFS+</strong>では、ファイル名にApple独自の<strong>NFD（正規分解）</strong>が自動適用されていたため、濁音・半濁音を含む日本語ファイル名（「が」→`か`＋`U+3099`）をWindowsやLinuxへ転送すると濁点が分離する問題が多発した。2017年のmacOS High Sierra以降標準となった**APFS**は、保存時に正規化を行わない<strong>正規化保存（Normalization-Preserving）</strong>方式へ移行しているが、旧HFS+ボリュームや一部API・アーカイブ経由でNFDファイル名が流入するケースは今なお残る。
* **フレームワーク・言語層**：Objective-Cの`NSString`およびCore Foundationの`CFString`は概念上UTF-16ベースだが、**Swift 5（2019年）以降の`String`型は内部表現をネイティブUTF-8へ刷新**し、文字単位も書記素クラスタ（Extended Grapheme Cluster）として扱う。
* **フォントとIVS**：高品質なヒラギノ系フォントが標準搭載されており、Core Textおよび日本語IMを通じてIVS表示・入力に高い水準で対応している。

### Linux / UNIX（POSIX）

公共情報システムのサーバー基盤・クラウドネイティブ環境の中核を占めるLinuxでは、1990年代〜2000年代初頭のEUC-JP主流時代を経て、現在では<strong>UTF-8ロケール（<code>ja_JP.UTF-8</code>／<code>C.UTF-8</code>）</strong>が全面的に標準となっている。

Linuxのファイルシステム（ext4、XFS等）はファイル名を単なるバイト列（`/`と`NUL`以外）として**正規化せずそのまま保存**する。そのため、macOS（HFS+由来）からアップロードされたNFDファイル名と、Windows/Linux由来のNFCファイル名が同一ディレクトリ内に別ファイルとして共存してしまう現象が起こりうる。テキスト処理基盤としてはglibc、ICU、Fontconfig、HarfBuzzが中核を担い、システムフォントにはNoto Sans/Serif CJK JPやIPA系フォントが広く用いられる。

### AndroidおよびChromeOS

* **Android**：アプリケーション層（JavaおよびKotlin）の`String`はUTF-16ベースである一方、LinuxカーネルやNDK（C/C++）層ではUTF-8が用いられる。日本語フォントは近年**Noto Sans CJK JP**／**Noto Serif CJK JP**が標準となっている（かつての端末独自フォントやモトヤ系フォントから統一が進んだ）。ただしメーカー・OSバージョン間でIVS対応やフォント収録範囲に差が残る場合があり、行政アプリではWebフォントや検証端末での確認が重要である。
* **ChromeOS**：LinuxカーネルとChromeブラウザを中核とし、OS全体がUTF-8を基本とする。Webページの解釈はHTTPヘッダやHTMLの`<meta charset>`宣言を優先し（未指定時はUTF-8またはロケール既定にフォールバック）、日本語フォントとしてNoto Sans CJK JP等が搭載されている。

## 国際化基盤ライブラリ：CLDR・ICU（ICU4C / ICU4J / ICU4X）と文字変換基盤

Unicodeの文字プロパティ・正規化・書記素分割・照合順序・大文字小文字変換・文字種変換を、各OSやアプリケーションが個別にゼロから実装することは現実的ではない。現代のほぼすべてのOS・ブラウザ・RDBMS・プログラミング言語ランタイムは、共通のデータ基盤である**Unicode CLDR**と、その標準参照実装である**ICU**（および次世代の**ICU4X**）に依拠している。

### Unicode CLDR（UTS #35）とBCP 47ロケールタグ

<strong>CLDR（Common Locale Data Repository）</strong>は、世界中の言語・地域ごとの照合順序テーラリング、暦法（和暦の「令和」等）、日付・時刻・数値書式、文字種変換ルール、例示文字セットをXML形式（<strong>LDML：Locale Data Markup Language、UTS #35</strong>）で一元管理するオープンリポジトリである。

アプリケーションがCLDRの規則を参照する際は、<strong>BCP 47言語タグ</strong>とUnicode拡張サブタグ（`-u-`）を組み合わせてロケールを指定する。例えば、日本語環境では以下のような指定がICUやJavaScript `Intl`・PostgreSQL等で共通に機能する。

* `ja-JP`：日本の日本語（基本ロケール）
* `ja-JP-u-ca-japanese`：日本の和暦カレンダー（明治・大正・昭和・平成・令和）を使用
* `ja-JP-u-co-unihan`：日本語の部首・画数順照合を使用
* `ja-u-ks-level2`：第2次ウェイトまで比較（濁点・半濁点は区別し、平仮名／片仮名・全半角差は無視）

### ICU（ICU4C / ICU4J）のアーキテクチャと主要機能

<strong>ICU（International Components for Unicode）</strong>は、1999年にIBMがオープンソース化し現在はUnicodeコンソーシアムが管理する国際化ライブラリ群である。C/C++版の**ICU4C**（Windows 10 1903以降のシステム同梱`icu.dll`、macOS/iOS、Android、Linux、Chrome/V8、Node.js、PostgreSQL、PHP、Python `PyICU`等の土台）と、Java版の**ICU4J**（Java標準の`java.text`より新しいUnicode/CLDR版と高度な機能を提供）の2系統が長らく世界の事実上標準を担ってきた。

| コンポーネント | 対象規格 | 主な役割・実務での利用場面 |
|---|---|---|
| `UnicodeSet` / `uchar` | UCD（UAX #44） | 文字プロパティ判定・文字集合演算（漢字・制御文字・異体字セレクタ抽出） |
| `Normalizer2` | UAX #15 | NFC/NFD/NFKC/NFKD および `NFKC_Casefold` の高速処理 |
| `BreakIterator` | UAX #29 / #14 | 書記素クラスタ分割、辞書併用による日本語単語分割、行折り返し・文境界判定 |
| `Collator` | UCA（UTS #10） | CLDRテーラリングに基づく多言語ソート・ソートキー生成・強度制御 |
| `CaseMap` | Unicode §3.13 | ロケール対応の大文字・小文字変換およびロケール非依存のCase Folding |
| `Transliterator` | CLDR Transforms | 規則ベースの文字種変換・翻字（`Fullwidth-Halfwidth`、`Hiragana-Katakana` 等） |
| `ucnv` | レガシー符号化 | Shift_JIS/CP932/EUC-JP/ISO-2022-JP/EBCDIC等とUnicodeの相互変換 |
| `USpoofChecker` / `UIDNA` | UTS #39 / #46 | ホモグリフ・スクリプト混在検査（`skeleton`生成）、国際化ドメイン名Punycode処理 |

### 次世代の国際化基盤：ICU4X（Rust製・ゼロコピー・モジュール設計）

ICU4Cは極めて包括的である一方、①全ロケールをまとめたデータファイル（`icudt*.dat`）が数十MBに達してWebAssemblyやモバイル・組込み環境へ載せにくい、②C++ ABIのバージョン依存が強くOS・コンテナ間で共存させにくい、という課題を抱えていた。

この制約を打破するため、Unicodeコンソーシアム主導で開発されている次世代実装が**ICU4X**である。ICU4Xは**Rust**で記述されており、`icu::segmenter`・`icu::collator`・`icu::normalizer`・`icu::casemap`といった機能ごとに独立した軽量クレートへ分割されている。必要なロケールと機能のデータだけをビルド時にRustコードへ埋め込む（Baked Data）またはバイナリブロブとして**ゼロコピー**で直接参照できるため、メモリフットプリントを劇的に削減しつつ、C/C++・JavaScript/TypeScript（Wasm）・Dart等の多言語へFFI経由で統一的なUnicode処理を提供できる（近年はFirefoxやChrome、Android、Google・Appleの各種コンポーネントでも段階的採用が進んでいる）。

### ICU Transliteratorと安全な日本語正規化パイプライン

日本語システムの名寄せ・検索前処理では「全角英数を半角へ」「半角カナと独立濁点（`ｶﾞ`）を全角カナ（`ガ`）へ」「平仮名と片仮名を統一」といった文字種変換が頻出する。安易にUnicodeの**NFKC**を適用すると、第7章で述べたように<strong><code>神</code>→<code>神</code>や<code>塚</code>→<code>塚</code>といったCJK互換漢字まで不可逆的に変質させてしまう</strong>。

ICUの<strong><code>Transliterator</code></strong>（CLDR Transforms）を用いれば、対象文字種を絞った規則ベース変換（例：`[:Halfwidth:] Halfwidth-Fullwidth` や `[:Latin:] Fullwidth-Halfwidth`、`Hiragana-Katakana`）をパイプラインとして連結できる。CJK漢字領域に触れずに英数字・記号・半角カナだけを安全に正規化できる点は、行政・金融システムにおける検索キー生成で極めて実用的である。

### 運用上の落とし穴：ICUバージョン差とデータドリフト

ICUは年次で更新されるUnicode・CLDRと同期して進化するため、**同じシステム群の中でも実行環境ごとに参照するICUバージョンが食い違う**現象が実務上の隠れた障害源となる。

* **フロントエンド vs バックエンドの不一致**：ブラウザやNode.jsはV8エンジンに同梱された独自版ICUを使う一方、バックエンドのPostgreSQLやLinuxアプリはOSのシステムICUを参照する。結果として、新しい絵文字の書記素クラスタ数（`Intl.Segmenter`）や照合順序の判定結果がクライアントとサーバーで食い違うことがある。
* **データベース更新時の照合順序ドリフト**：OSやコンテナベースイメージの更新によってシステムICUのバージョンが上がると、CLDRの照合ルール微修正によりPostgreSQL等のB-treeインデックスの順序が変化しうる。PostgreSQLでは照合オブジェクトにICUバージョンが記録され、不一致を検知すると警告を出す仕組みがあるため、メジャーアップグレード時には `ALTER COLLATION ... REFRESH VERSION` と `REINDEX` を運用手順へ組み込む必要がある。

### WHATWG Encoding Standardと文字変換ライブラリ実務（`iconv`・`ucnv`・`encoding_rs`）

レガシー文字コード（Shift_JIS・EUC-JP・ISO-2022-JP等）とUTF-8を相互変換する境界層では、Web標準である**WHATWG Encoding Standard**と変換ライブラリの挙動差を正確に把握しておく必要がある。

* **WHATWG Encoding Standardの割り切り**：Webブラウザ間の相互運用性を統一するため、WHATWG仕様では多数の歴史的エンコーディングを整理・集約している。特に重要な点として、HTMLやHTTPで <strong><code>Shift_JIS</code>（または <code>shift-jis</code>・<code>sjis</code> 等）と宣言されたラベルはすべて <code>Windows-31J</code>（CP932）のスーパーセットとしてデコードされる</strong>（同様に `ISO-8859-1` は `windows-1252` として扱われる）。またWeb標準APIの `TextDecoder` はこれらレガシー符号化からの読込に対応する一方、<strong><code>TextEncoder</code> はUTF-8出力のみに限定</strong>されており、新規Web出力をUTF-8へ収束させる設計となっている。
* **変換ライブラリごとの差異と危険なフラグ**：サーバーサイドで使われる変換基盤には、GNU `libiconv`／glibc `iconv`、Windowsの`MultiByteToWideChar`／`WideCharToMultiByte`、ICUの`ucnv`、Rustの`encoding_rs`（WHATWG準拠、FirefoxやChromium系の基盤）などがある。実務上もっとも注意すべきは以下の2点である。
  1. **変換テーブル名の指定ミス**：`iconv` で `SHIFT_JIS` を指定すると純粋なJIS X 0208表が使われて`①`や`髙`・波ダッシュ`～`がエラーになる一方、`CP932`（`MS932`）を指定すればWindows互換表が使われる。
  2. **サイレント破損を招くエラー処理フラグ**：`iconv` の `//IGNORE`（変換不能文字を無言削除）や `//TRANSLIT`（近似ASCIIへ変換）、Windows APIの既定**Best-Fit変換**（`WC_NO_BEST_FIT_CHARS`未指定時）は、データ欠損だけでなく第15章で述べるセキュリティバイパスの原因となる。変換境界では原則として厳格エラー（Fatal）または明示的な公式縮退マップを用い、変換不能文字をログ記録・検知できる設計を徹底すべきである。

## フォント描画・OpenType・PDFにおける実装

OSやブラウザがUnicodeの符号列を画面や紙面に描画するまでには、<strong>テキストシェーピング（Text Shaping）</strong>と<strong>ラスタライズ（Rasterization）</strong>を含む多段の描画パイプラインが介在する。一般的には「①双方向並べ替え・スクリプト分割（ICU / FriBidi等） → ②フォント選択・フォールバック（Fontconfig / DirectWrite / Core Text） → ③**テキストシェーピング**（**HarfBuzz**・DirectWrite・Core Text） → ④**輪郭ラスタライズとヒンティング**（**FreeType**・Skia・Direct2D・Core Graphics） → ⑤画面合成・PDF出力（Cairo / Skia等）」という責務分担で処理される。

テキストシェーピングエンジンは、第10章で解説したOpenTypeフォント内部のテーブル群——Unicode符号列（BMP・追加面・IVS/SVS）をグリフID（GID）へ写像する<strong><code>cmap</code>（Format 4/12/14）</strong>、地域字形（<code>locl</code>）・JIS90/JIS2004切替（<code>jp90</code>/<code>jp04</code>）・縦書き（<code>vert</code>）・ルビ（<code>ruby</code>）・合字（<code>liga</code>）を置換する<strong><code>GSUB</code></strong>、カーニングや結合文字の精密配置・約物詰めを担う<strong><code>GPOS</code></strong>——を順に解釈してグリフを決定・配置する。複数面OTCを使う場合のOS別フォールバック設定（FontLink・Fontconfig・Core Text）やヒンティング・可変軸の挙動差については第10章を参照されたい。

```mermaid
flowchart LR
  CP["Unicode 符号列<br/>(IVS / lang 含む)"] --> CMAP["cmap 参照<br/>Format 4/12/14"]
  CMAP --> GSUB["GSUB 置換<br/>locl / vert / jp04"]
  GSUB --> GPOS["GPOS 配置<br/>詰め・結合位置"]
  GPOS --> OUT["描画 / PDF<br/>(+ /ToUnicode)"]
  style CP fill:#f4f7fb,stroke:#1c355e
  style CMAP fill:#f4f7fb,stroke:#1c355e
  style GSUB fill:#f4f7fb,stroke:#1c355e
  style GPOS fill:#f4f7fb,stroke:#1c355e
  style OUT fill:#e8eef7,stroke:#1c355e,stroke-width:2px
```

### PDFにおける文字コードと`/ToUnicode` CMap

公共情報システムでは住民票の写しや通知書、公文書などをPDFで出力する機会が極めて多い。PDFは本質的に「グリフIDと描画座標の記録」であるため、フォント埋め込み時にグリフIDから元のUnicode文字列（サロゲートペアやIVSを含む）へ逆引きする<strong><code>/ToUnicode</code> CMap</strong>が正しく生成されていないと、「見た目は正しく印刷されるのに、PDF上でテキスト検索やコピー＆ペーストを行うと文字化け・欠落する」という深刻な障害が生じる。また第10章で示したとおり、可変フォントのPDF出力では書体選択ウェイトと可変軸の併用が必要な環境があるほか、同一GIDを複数IVSが共有するフォントではPDF抽出ツールによって復元される符号列が異なりうる。公文書の長期保存（PDF/A）やアクセシビリティ（PDF/UA）を満たす上でも、組版・帳票エンジンがFormat 14 IVSと正確な`/ToUnicode` CMapを出力できるかを事前に検証し、印刷用原本文字列はPDFとは別に保持する必要がある。

## データベース（RDBMS）における文字コード実装

業務システムにおいて、文字コード起因の障害が最も深刻かつ修復困難な形で顕在化するのがリレーショナルデータベース（RDBMS）である。主要製品における実装上の勘所を整理する。

| RDBMS | 推奨文字コード設定 | `VARCHAR(n)`の単位と注意点 | 照合順序（Collation）・実務上の落とし穴 |
|---|---|---|---|
| **Oracle Database** | `AL32UTF8` | 既定は`BYTE`（`NLS_LENGTH_SEMANTICS=CHAR`でもIVS付き1漢字は**2文字・7〜8バイト**消費） | 旧`UTF8`（CESU-8互換）は非推奨。必ず`AL32UTF8`を選定。12cR2以降は列単位`COLLATE`とUCA照合（`UCA1210_JAPANESE`や`BINARY_AI`/`BINARY_CI`等）を利用可能 |
| **PostgreSQL** | `UTF8` | **コードポイント数**（IVS付き1漢字は2文字分）。バイト上限超過にも留意 | glibcロケール更新によるインデックス破損に注意。PG 15以降はDB全体の<strong><code>LOCALE_PROVIDER = icu</code></strong>（`ja-x-icu`等）、PG 17以降はOS・ICU双方から独立した`builtin`（`C.UTF-8`）プロバイダも選択可能 |
| **MySQL / MariaDB** | `utf8mb4` | **コードポイント数** | <strong><code>utf8</code>（<code>utf8mb3</code>）は最大3バイトでBMP外漢字（𠮷・𠮟）・IVS・絵文字が保存不可！</strong>`utf8mb4_0900_ai_ci`は「は/ば/ぱ」を同一視するため、`utf8mb4_ja_0900_as_cs_ks`や`utf8mb4_bin`を選定。また`0900`系は<strong><code>NO PAD</code></strong>（末尾空白を区別）であり旧`PAD SPACE`照合からの移行時に一致判定が変わる点に注意 |
| **SQL Server** | `NVARCHAR`（UTF-16）または`VARCHAR`＋`_UTF8` | `NVARCHAR(n)`はUTF-16符号単位数（BMP外漢字は2、IVS付きは3〜4）、`_UTF8`はバイト数 | <strong><code>_SC</code></strong>（Supplementary Characters）を指定しないと`LEN()`等がサロゲートペアを分断。日本語向けには`_KS`（仮名区別）・`_WS`（全半角区別）に加え、SQL Server 2017以降では<strong>IVSを区別できる<code>_VSS</code>（Variation Selector-Sensitive：<code>Japanese_XJIS_140_*_VSS</code>等）</strong>も提供 |
| **SQLite** | `UTF-8`（既定） | 動的型付け・バイト／文字上限なし | 既定は`BINARY`比較。`NOCASE`はASCIIのみ対象。日本語照合が必要な場合はICU拡張やアプリケーション側ソートキー列を併用 |

いずれのRDBMSにおいても、<strong>「氏名15文字だから`VARCHAR(15)`」といった従来設計は破綻する</strong>。行政事務標準文字では1漢字が最大2コードポイント（基底文字＋IVS）、UTF-8で最大8バイト、UTF-16で最大4符号単位を消費しうるため、カラム長には十分な余裕を持たせ、論理上の文字数検証はアプリケーション側で書記素クラスタ単位で行う設計が不可欠である。

### 照合順序（UCA / Collation）と検索・一意制約の落とし穴

文字コード設定（UTF-8 / `utf8mb4`）だけでは不十分であり、文字列の並べ替え（`ORDER BY`）・等価比較（`=`）・一意制約（`UNIQUE`）を支配する<strong>照合順序（Collation）</strong>の選定誤りが、本番稼働後の深刻な障害を引き起こす。第7章で解説したUCAの多層ウェイトを踏まえ、RDBMS実務で頻発する落とし穴は以下の4点である。

* **MySQL既定照合順序による清音・濁音・絵文字の同一視**：MySQL 8.0の既定である`utf8mb4_0900_ai_ci`（UCA 9.0.0ベース、Accent-Insensitive / Case-Insensitive）は第1次ウェイトのみで等価判定を行うため、<strong>「は」「ば」「ぱ」や「ハ」「バ」「パ」がすべて同一とみなされる</strong>。さらに`utf8mb4_unicode_ci`等の古い照合順序では、異なる絵文字同士（例：`🍣`と`🍺`）が同一視されることすらある。日本語で濁音・半濁音を区別したい場合は`utf8mb4_ja_0900_as_cs`（平仮名・片仮名は同一視）、平仮名と片仮名まで区別したい場合は`utf8mb4_ja_0900_as_cs_ks`、コード値やIVSを含む厳密一致には`utf8mb4_bin`を選定すべきである。
* **MySQLにおける `NO PAD` と `PAD SPACE` の移行罠**：従来のMySQL照合順序（`utf8mb4_general_ci`や`utf8mb4_bin`等）は末尾スペースを無視する`PAD SPACE`規則（`'abc' = 'abc '` が真）だったのに対し、MySQL 8.0の`utf8mb4_0900_*`系は末尾スペースを区別する<strong><code>NO PAD</code></strong>規則へ変更されている。アップグレード時に既存クエリの一致判定や`UNIQUE`制約の挙動が変わりうるため事前検証が欠かせない。
* **IVSと照合順序の関係**：UCAベースの多くの照合順序では異体字セレクタ（`U+E0100`〜`U+E01EF`）が「無視可能（ignorable）」として扱われるため、`葛`と`葛󠄂`が`=`で等価判定されることがある。検索では利点になる一方、`UNIQUE`制約や差分検知で異体字を区別したいカラムではバイナリ照合（PostgreSQLの`C` / `C.UTF-8`、MySQLの`utf8mb4_bin`、SQL Serverの`_VSS`等）を明示指定する必要がある。
* **OSのglibc更新・ICU更新によるPostgreSQLインデックス破損**：PostgreSQLでOS依存のglibcロケール（`ja_JP.UTF-8`等）を照合順序に用いた場合、OSのメジャーアップグレードに伴うglibcの照合ルール変更で既存B-treeインデックスの並び順が壊れ、検索漏れや重複キーが発生する。新規構築ではOSに依存しない**ICU照合順序**（`LOCALE_PROVIDER = icu`、`ja-x-icu`等。PG 16以降は独自ルールを指定できる`icu_rules`も利用可能）または厳密一致用の`C`／PG 17の`builtin`（`C.UTF-8`）を採用し、ICUアップグレード時はバージョン監視と`REINDEX`を徹底する。なお、`deterministic = false`（非決定論的照合）は柔軟な大文字小文字・濁点無視比較を実現できる一方、`LIKE`検索や一部インデックス利用に制約がある点にも留意する。

## 外字とWebフォントの実装

標準の文字集合に含まれない文字（人名・地名の稀少異体字や特殊記号など）を扱う**外字**の実装は、時代とともに大きく変遷してきた。

### 汎用機・Windows EUDC・私用領域（PUA）

* **汎用機時代の独自外字**：IBM（IBM漢字拡張文字）、富士通（JEF拡張外字）、日立（KEIS外字）、NEC（JIPS拡張外字）、NTT（DIPS外字）はいずれもベンダー固有の外字領域を備えていたが、異機種間での互換性がなく、自治体システム移行における最大の障壁となった。
* **Windowsの外字エディター（EUDC）**：ユーザーが独自グリフを作成し、CP932の外字領域（Unicodeの`U+E000`〜`U+E757`に対応、1,880字）やUnicode私用領域（`U+E000`〜`U+F8FF`）へ割り当て、レジストリのフォントリンク設定で表示する仕組みである。なお1996年には国内主要ベンダーによる<strong>XKP（Windows NT 漢字処理技術協議会）</strong>が発足し、約3,000字の「統一外字」や外字運用ガイドラインを策定した（ただし標準OSに組み込まれて普及するには至らず、外字互換性の抜本解決には至らなかった）。
* **機種依存文字とサロゲートペア・IVS**：CP932のNEC特殊文字・IBM拡張文字はすべてUnicodeへマッピングされているが、そのうち**CJK互換漢字**（`塚` `U+FA10`、`神` `U+FA19`等）は正規化で変化する危険がある。一方、かつて外字扱いされていた多くの人名・地名漢字は、Unicodeの追加面（UTF-16では2つの符号単位からなるサロゲートペアで表現）や**IVS/IVD**として標準化されたことで、私用領域（PUA）に頼らない相互運用が可能になりつつある。

### Webフォントによる外字・行政文字の配信

不特定多数の利用者が多様なOS・端末（Windows、macOS、iOS、Android、ChromeOS）からアクセスする行政Webサービスでは、端末側にIPAmj明朝や行政事務標準フォントがインストールされている前提を置けない。そのため、CSSの`@font-face`ルールでサーバーからフォントを配信する**Webフォント**が現実的な解決策となる。

* **フォーマットとサブセット化**：行政事務標準文字のフルフォントは数十MBに及ぶため、そのまま配信するとページ表示性能を著しく損なう。高い圧縮率を持つ**WOFF2**形式を採用し、画面上に実際に出現する文字（および必要なIVSマッピング）のみを動的に抽出する**動的サブセット化**や、`unicode-range`による分割読み込みを組み合わせることが重要である。
* **フォールバックとライセンス**：Webフォントの読み込み失敗時に備え、`font-family`には適切なシステムフォントへのフォールバックを指定し、商用フォントを用いる場合はWeb配信・サブセット改変が許諾されたライセンスであることを必ず確認する必要がある。

## データ交換・通信プロトコルにおける文字コード実務

単一システム内をUTF-8で統一しても、外部API・電子メール・CSV・ZIPアーカイブといった境界プロトコルの仕様差を見落とすと文字化けやデータ欠損が生じる。

* **JSON（RFC 8259）とサロゲートペア・孤立サロゲート**：RFC 8259はオープンなシステム間で交換するJSONの符号化方式を<strong>UTF-8（BOMなし）</strong>と規定している。ただしASCIIエスケープ表記`\uXXXX`はUTF-16符号単位ベースであるため、`𠮷`（`U+20BB7`）は`\uD842\uDFB7`のようにサロゲートペア2組で表現される。古いパーサーや手組みの正規表現で`\uXXXX`を単純変換すると孤立サロゲートが生じて破損する。さらに、JavaScriptの`JSON.parse`が単独の孤立サロゲート（`"\uD800"`等）を受理する一方、Rust（`serde_json`）・Go・PostgreSQL `jsonb`等の厳格なUTF-8実装はこれを構文エラーとして拒否するため、システム境界では不要なASCIIエスケープを避け正当なUTF-8スカラ値のみを送受信する。
* **CSV（RFC 4180）とExcel UTF-8 BOMのジレンマ**：行政・業務データの定番であるCSVは仕様上エンコーディング宣言を持たない。Windows版Microsoft ExcelはBOMなしのUTF-8 CSVをダブルクリックで開くとCP932と誤認して文字化けするため、現場ではExcel閲覧用に<strong>BOM付きUTF-8（先頭<code>EF BB BF</code>）</strong>を出力する運用が広く行われている。しかしBOM付きCSVをそのままUNIXツールやプログラムのCSVパーサーへ渡すと、先頭ヘッダ列名が`"\uFEFFid"`のように不可視文字付きで読み込まれてキー不一致障害を起こす。システム間自動連携のCSVは**BOMなしUTF-8**を原則とし、受領側パーサーでは念のため先頭BOMの透過的除去に対応し、人間がExcelで開く用途のみ明示的にBOM付き出力またはPower Query利用を規定するのが安全である。
* **電子メール（MIME / RFC 2047 / SMTPUTF8）と添付ファイル名**：長らく日本の電子メールはISO-2022-JP（JISコード）を前提とし、半角片仮名や機種依存文字・サロゲートペア漢字が送信時に欠落する問題が続いてきた。現代のシステムでは本文に<strong>UTF-8（<code>Content-Type: text/plain; charset=UTF-8</code>＋Base64/Quoted-Printable、または8BITMIME）</strong>を標準とする。またメールの`Subject:`や`From:`等のヘッダに日本語を含める場合は**RFC 2047**のencoded-word形式（`=?UTF-8?B?...?=`）を用い、75文字制限で折り返す際にマルチバイト文字やIVSの途中で分割しない標準MIMEライブラリを使う必要がある。日本語の添付ファイル名にはRFC 2231 / RFC 5987形式（`filename*=UTF-8''...`）を使用する。なお国際化メールアドレス（ローカル部に非ASCII文字を含むアドレス）にはSMTPUTF8（RFC 6530〜6532）の経路全体対応が必要であり、現状の行政・業務通知メールではASCIIアドレス前提の検証を維持する運用が一般的である。
* **URL・国際化ドメイン名（UTS #46 / Punycode）・HTTPヘッダ**：URL（RFC 3986）のパスやクエリに日本語を含める場合はUTF-8バイト列をパーセントエンコーディング（`%E6%BC%A2`等）し、ホスト名に非ASCII文字を含む場合は第7章で述べた<strong>UTS #46／Punycode（<code>xn--...</code>）</strong>へ変換して名前解決する。HTTPレスポンスヘッダの`Content-Disposition`で日本語ファイル名を返す際も、古い`filename="..."`へ生バイト列やShift_JISを入れず、`filename*=UTF-8''...`（RFC 5987）を用いることでブラウザ間の文字化けを防げる。
* **ZIPアーカイブのファイル名文字化け**：ZIP仕様では、ヘッダの汎用ビットフラグ（Bit 11）が立っていればUTF-8、立っていなければ環境依存コードページと解釈される。従来のWindowsエクスプローラーはCP932でZIPを作成し、macOSはUTF-8（しかもNFD正規化）で作成するため、OSを跨いだファイル授受でファイル名文字化けや濁点分離が頻発してきた（Windows 11の近年の更新で改善が進んでいるものの、業務システムが自動生成するZIPでは**必ずUTF-8フラグBit 11を明示セットし、ファイル名はNFCに統一する**設計を徹底すべきである）。
