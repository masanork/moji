<p class="chapter-kicker">CHAPTER 12 · 第12章</p>

# Unicodeによるシステム開発の実践

前章ではOS・データベース・Web・PDFにおける文字コードの実装を確認した。本章では、実際のアプリケーション開発および自治体・官公庁の現場で多用されるスクリプト・ローコード環境において、サロゲートペア・IVS・正規化を安全に取り扱うための具体的な設計・実装指針を整理する。

## プログラミング言語別の文字コード対応

現代の主要言語はいずれもUnicodeに対応しているが、「文字列の内部表現」と「`length`や部分文字列切出しの単位」は言語ごとに大きく異なる。特に<strong>「UTF-16符号単位」「コードポイント単位」「書記素クラスタ（見た目上の1文字）単位」</strong>の3つの粒度の違いを混同すると、追加面漢字（「𠮷」「𠮟」）やIVS（「葛󠄂」）を破損させる深刻なバグを引き起こす。

### 主要言語の文字列モデル比較

| 言語 | 内部表現 | 標準の長さ関数（`"𠮷"` / `"葛󠄂"`） | 計測単位 | IVS・書記素クラスタ対応の標準／推奨手段 |
|---|---|---|---|---|
| **C / C++** | 処理系・型依存（`char`/`char8_t`/`char16_t`/`char32_t`） | バイト数または符号単位数 | バイト／符号単位 | **ICU**（`BreakIterator`） |
| **Java** | UTF-16（Java 9+ Compact Strings） | `length()` → **2** / **3** | UTF-16符号単位 | `codePoints()`、正規表現 `\X`（Java 9+）、**ICU4J** |
| **C# / .NET** | UTF-16 | `Length` → **2** / **3** | UTF-16符号単位 | `System.Text.Rune`、**`StringInfo`**（.NET 5+で完全EGC対応） |
| **Python 3** | PEP 393（1/2/4バイト固定幅配列） | `len()` → **1** / **2** | コードポイント | `regex` モジュール（`\X`）、`PyICU` |
| **Ruby** | CSI（文字列ごとに保持、既定UTF-8） | `length` → **1** / **2** | コードポイント | **`String#grapheme_clusters`**（Ruby 2.5+） |
| **JavaScript / TS** | UTF-16 | `length` → **2** / **3** | UTF-16符号単位 | **`Intl.Segmenter`**（ECMA-402／主要ブラウザ・ランタイム標準） |
| **Rust** | UTF-8（妥当性保証） | `len()` → **4** / **7**（バイト） | バイト（`.chars()`はコードポイント） | **`unicode-segmentation`**、`icu4x` |
| **Go** | 任意バイト列（慣例UTF-8） | `len()` → **4** / **7**（バイト） | バイト（`rune`はコードポイント） | `rivo/uniseg`、`golang.org/x/text` |
| **Swift** | UTF-8（Swift 5+） | `count` → **1** / **1** | **書記素クラスタ** | 言語標準の `Character` 型でネイティブ対応 |

### C / C++

C/C++は文字コードを低レベルに扱う言語であり、型ごとに役割が異なる。`char`（1バイト、UTF-8格納可）、C++20/C23で追加されたUTF-8専用の`char8_t`、UTF-16符号単位の`char16_t`、UTF-32コードポイントの`char32_t`に加え、処理系依存の`wchar_t`（Windowsでは2バイトUTF-16、UNIX系では4バイトUTF-32）がある。なお、UTF-8では追加面の文字を直接4バイトで表現するためサロゲートペアは使わない。

標準ライブラリの`<codecvt>`はC++17で非推奨、C++26で削除されたため、文字コード変換やIVSを含む書記素クラスタ処理には<strong>ICU（International Components for Unicode）</strong>や`iconv`を用いるのが実務標準である。

### Java

Javaの`String`は概念上UTF-16である（Java 9以降はラテン文字のみの場合に1バイト配列へ圧縮するCompact Stringsを内部採用）。外部入出力では`Charset`や`StandardCharsets.UTF_8`を明示指定する（Java 18以降は標準文字セットもUTF-8となった）。

重要な落とし穴として、**`String#length()`・`charAt()`・`substring()`はUTF-16の`char`符号単位で動作する**ため、`"𠮷".length()`は`2`、`"葛󠄂".length()`は`3`を返し、不用意な`substring()`はサロゲートペアやIVSを破壊する。コードポイント単位の処理にはJava 5以降で導入された`codePoints()`や`offsetByCodePoints()`を使い、IVSを含む書記素クラスタ単位の処理にはJava 9以降の正規表現`\X`（`java.util.regex.Pattern`）や**ICU4J**の`BreakIterator`を利用する（なお`Character.UnicodeBlock`には`VARIATION_SELECTORS`および`VARIATION_SELECTORS_SUPPLEMENT`が定義されている）。

### C#（.NET）

C#の`string`もUTF-16であり、`Length`や`Substring()`はJavaと同じくUTF-16符号単位で動作する。コードポイント単位の処理には.NET Core 3.0以降で追加された<strong><code>System.Text.Rune</code></strong>を、IVS・結合文字・絵文字を含む書記素クラスタ（UAX #29 Extended Grapheme Cluster）単位の分割・計測には<strong><code>System.Globalization.StringInfo</code></strong>（**.NET 5以降**でIVSおよびZWJ絵文字に完全対応）を用いる。

なお、.NET Frameworkから.NET 5以降へ移行する際、Shift_JIS（CP932）やEUC-JPを`Encoding.GetEncoding("shift_jis")`で取得するには、起動時に`Encoding.RegisterProvider(CodePagesEncodingProvider.Instance);`の登録が必須となる点に注意が必要である。

### Python 3

Python 3の`str`型はUnicodeコードポイント列を抽象化している。標準実装のCPython（3.3以降、**PEP 393**）では、文字列に含まれる最大コードポイントに応じて内部メモリを1バイト（Latin-1）・2バイト（UCS-2）・4バイト（UCS-4）の固定幅配列として自動選択する設計であり、内部表現はUTF-8ではない。

そのため、`len("𠮷")`は`1`となりサロゲートペアを意識せずに済む一方、**IVSを含む文字は2コードポイントとして扱われる（`len("葛󠄂") == 2`）**。文字列スライス（`s[:1]`）を行うと異体字セレクタが欠落して基底文字だけが残るため、書記素クラスタ単位の処理にはサードパーティの`regex`ライブラリ（`\X`）や`PyICU`を併用する。標準ライブラリの<strong><code>unicodedata</code></strong>モジュールでは正規化（`normalize`）、一般カテゴリ（`category`）、東アジア文字幅（`east_asian_width`）および参照Unicode版（`unidata_version`）を取得でき、大文字・小文字を区別しない比較には`str.lower()`ではなく<strong><code>str.casefold()</code></strong>を用いる。ファイル入出力時はWindows環境での既定エンコーディング差異を避けるため、常に`open(..., encoding="utf-8")`またはUTF-8モード（`PYTHONUTF8=1`／PEP 686によりPython 3.15で既定化）を明示する。

### Ruby

Rubyは単一の内部エンコーディングへ変換するのではなく、文字列オブジェクトごとにエンコーディング情報を保持する**CSI（Code Set Independent）モデル**を採用している（既定エンコーディングはUTF-8）。`String#length`はコードポイント数を、`String#bytesize`はバイト数を返す。

Ruby 2.5以降では標準メソッド<strong><code>String#grapheme_clusters</code></strong>が提供されており、`"葛󠄂城市".grapheme_clusters`のように呼び出すだけで、サロゲートペアやIVS・結合文字を壊さずに見た目上の1文字単位で安全に分割・計測できる。なお、`String#unicode_normalize`はNFC/NFD/NFKC/NFKDを実行するものであり、IVSを正規化・除去する機能ではない（むしろCJK互換漢字を含む文字列への適用は意図せぬ字形変化を招く点に留意すべきである）。

### JavaScript / TypeScript

ブラウザ・Node.js・Deno・Electron・Tauriのすべてで、JavaScriptの`string`はUTF-16符号単位列として定義されている。そのため、`"𠮷野家".length`は`4`（`"𠮷"`が2符号単位）、`"葛󠄂城市".length`は`5`（`"葛󠄂"`が基底1＋IVS2＝3符号単位）となる。

スプレッド構文（`[...text]`）や`Array.from(text)`は**コードポイント単位**で反復するためサロゲートペア（`"𠮷"`）は保てるが、**IVS（`"葛󠄂"`）を基底文字とセレクタに分離してしまう**。したがって、`Array.from(text).reverse().join("")`のようなコードはIVSを破壊するバグとなる。IVSや結合文字を正しく扱うには、ECMA-402標準APIの<strong><code>Intl.Segmenter</code></strong>を用いて書記素クラスタ単位で処理する（`granularity: "word"`を指定すればICU/CLDRに基づく日本語の単語分割も行える）。また、日本語の辞書順比較や数値順ソート（例：`第2条` ＜ `第10条`）には<strong><code>Intl.Collator("ja", { numeric: true, sensitivity: "variant" })</code></strong>を活用する。

```javascript
const city = "葛󠄂城市"; // 葛(U+845B) + VS19(U+E0102) + 城 + 市
console.log(city.length);       // 5 (UTF-16符号単位)
console.log([...city].length);  // 4 (コードポイント数：IVSが分離される)

const segmenter = new Intl.Segmenter("ja", { granularity: "grapheme" });
const graphemes = [...segmenter.segment(city)].map((s) => s.segment);
console.log(graphemes);         // ["葛󠄂", "城", "市"]
console.log(graphemes.length);  // 3 (見た目上の文字数)
```

なお、`String.prototype.normalize()`はNFC/NFKC等のUnicode正規化を行うメソッドであり、IVSの正規化には使用できない。

### Rust・Go・Swift

* **Rust**：`String`および`&str`は言語レベルで妥当なUTF-8バイト列であることが保証される。`.len()`はバイト数、`.chars()`はUnicodeスカラ値（コードポイント）列を返す。書記素クラスタ単位の処理には`unicode-segmentation`クレート（`.graphemes(true)`）や、第11章で解説したモジュール式国際化基盤<strong><code>icu4x</code></strong>（`icu::segmenter`・`icu::collator`・`icu::normalizer`等）を、Shift_JIS等との相互変換にはWHATWG準拠の`encoding_rs`クレートを用いる。
* **Go**：`string`は不変の任意バイト列（慣例としてUTF-8）であり、`len()`はバイト数、`for _, r := range s`はコードポイント（`rune`）単位で反復する。書記素クラスタ分割には`rivo/uniseg`、正規化や文字コード変換には`golang.org/x/text`パッケージを活用する。
* **Swift**：Swift 5（2019年）以降、内部表現がUTF-8へ統一された上、標準の`Character`型自体が**UAX #29の書記素クラスタ**として設計されている。`"𠮷".count`も`"葛󠄂".count`も標準のまま`1`を返すため、現代の言語の中で最も安全にUnicode文字列を扱える設計となっている。

### COBOL

行政・金融のレガシー基幹系で今なお稼働するCOBOLは、文字コード仕様を言語本体で固定せず、コンパイラと実行環境（EBCDIC/JEF/KEIS/Shift_JIS等）に委ねてきた。近年のCOBOL処理系ではUTF-8やUTF-16（`PIC N`）をサポートする製品も増えているが、既存システムをUnicode化する上では以下の構造的障壁がある。

* **固定バイト長フィールド前提の破綻**：従来の`PIC X(20)`（Shift_JISで漢字10文字）は、UTF-8＋IVSでは1漢字が最大8バイトを要するため収容不能となり、レコードレイアウト・帳票定義・電文フォーマット・DB定義の全面見直しを伴う。
* **バイトオフセット操作と技術者スキル**：既存の文字列切出しロジックが固定バイト位置を前提としている場合、サロゲートペアやIVSの途中で分断する不具合が多発する。段階的モダナイゼーションにおいては、COBOL領域の責務を段階的に縮小しつつ、境界APIで厳格な変換・縮退ルールを管理する必要がある。

### 現場のエンドユーザーコンピューティング（EUC）環境

自治体や官公庁の業務現場では、基幹システムから出力したCSVや帳票データを職員が自ら加工する<strong>エンドユーザーコンピューティング（EUC）</strong>環境が広く利用されている（※文字コードの`EUC-JP`とはまったく別の用語である）。これら現場ツールにおける文字コードの落とし穴を正確に把握しておくことは、データ破損事故を防ぐ上で極めて重要である。

#### Windowsバッチファイル（`cmd.exe`）

NTFSファイルシステム自体はファイル名をUTF-16で保持しているが、`cmd.exe`のコンソールおよびバッチスクリプトは既定で日本語コードページ（CP932）で動作する。`chcp 65001`でUTF-8へ切り替えることは可能だが、一部コマンドや既存ツールとの互換性問題が残り、バッチファイル内でサロゲートペアやIVSを含む文字列を安全に解析・操作することは現実的ではない。`copy`等のファイル単位操作であれば透過的に扱えるものの、テキスト内容の加工を伴う業務はPowerShell（特にPowerShell 7+）等へ移行すべきである。

#### PowerShell

PowerShellはWindows標準の強力な自動化環境だが、<strong>Windows PowerShell 5.1（OS標準搭載）</strong>と<strong>PowerShell 7以降（クロスプラットフォーム版）</strong>で文字コードの既定挙動が大きく異なる点に最大限の注意が必要である。

* **既定エンコーディングの違い**：PowerShell 5.1では`Get-Content`/`Set-Content`がシステムのANSIコードページ（CP932）、`Out-File`やリダイレクト（`>`）がUTF-16 LE（BOM付き）を既定とする。一方、**PowerShell 7以降ではすべてのコマンドレットがUTF-8（BOMなし）を既定**とする。なお、`-Encoding Unicode`は「ANSIコードページ」ではなく**UTF-16 LE**を意味する（ANSIを指定したい場合はPS 5.1では`Default`、PS 7では`ansi`またはコードページ番号を指定する）。
* **メモリ内部表現とサロゲートペア・IVS**：PowerShellの文字列は.NETの`System.String`（UTF-16）であるため、**`("𠮷").Length`は`2`、`("葛󠄂").Length`は`3`を返し、`Substring(0, 1)`はサロゲートペアやIVSを破壊する**。書記素クラスタ単位で安全に文字数計測・分割を行うには、PowerShell 7（.NET 5+）上で`[System.Globalization.StringInfo]`を利用する必要がある。

```powershell
# PowerShell 7 (.NET 5+) での書記素クラスタ長取得例
$s = "葛󠄂城市"
$s.Length                                            # 5 (UTF-16符号単位)
([System.Globalization.StringInfo]$s).LengthInTextElements  # 3 (正しい文字数)
```

#### VBAマクロ（Microsoft Office）

ExcelやAccessのVBAは内部でUTF-16を保持するため、サロゲートペアやIVSの文字列をセルや変数へ格納・受け渡しすること自体は可能である（Office 2013以降およびMicrosoft 365ではOS標準IMEから直接IVS入力・表示が可能）。しかし、VBAの`Len()`・`Left()`・`Mid()`・`Right()`はUTF-16符号単位で動作するため、サロゲートペアやIVSを分断してしまう。また、`StrConv(..., vbFromUnicode)`はCP932へ変換する関数であり、CP932にないサロゲートペアやIVS文字は`?`へ不可逆的に破壊されるため決して使ってはならない。さらに、ExcelでUTF-8のCSVをダブルクリックで開くとBOMなしUTF-8がCP932と誤認されて文字化けする現象も現場で頻発するため、Power Query（データ取得）で明示的にUTF-8を指定する運用を徹底する。

#### Microsoft Power Platform

Power Apps、Power Automate、Power BI、Microsoft Copilot Studio（旧Power Virtual Agents）、Power PagesからなるPower PlatformはUnicode（UTF-8/UTF-16）を標準でサポートし、Dataverse等への永続化ではサロゲートペアやIVSも保持される。ただし、Power Fxの`Len`・`Left`・`Mid`・`Right`関数はUTF-16符号単位ベースであり、サロゲートペアやIVSを1文字として分割できない点、およびブラウザ間のコピー＆ペーストやPDF出力時のフォント環境によってIVS表示が左右される点に留意し、事前の実機検証を行う必要がある。

## 文字数カウント・バリデーション・変換境界の落とし穴

### レイヤ間で食い違う「1文字」の定義

Webアプリケーションや業務システムで最も多い文字コード起因の不具合は、**画面・API・データベース・帳票の各レイヤがそれぞれ異なる単位で「文字数」を数えている**ことから生じる。例えばIVS付きの1漢字「`葛󠄂`」（`U+845B`＋`U+E0102`）は、各レイヤでまったく異なる長さとして計測される。

```mermaid
flowchart LR
  UI["HTML maxlength<br/>UTF-16: 3単位"] --> API["JSON / API<br/>書記素: 1文字"]
  API --> DB1["PostgreSQL<br/>符号位置: 2文字"]
  DB1 --> DB2["Oracle BYTE<br/>UTF-8: 7バイト"]
  style UI fill:#f9f6ee,stroke:#8a6d3b
  style API fill:#e8eef7,stroke:#1c355e,stroke-width:2px
  style DB1 fill:#f4f7fb,stroke:#1c355e
  style DB2 fill:#fdf2f2,stroke:#9b2c2c
```

HTMLの`<input maxlength="10">`は**UTF-16符号単位**でカウントするため、`𠮷`（2単位）や`葛󠄂`（3単位）を含む氏名は10文字未満でも入力が途中で打ち切られ、最悪の場合はIVSセレクタだけが削られて別字形へ変質する。画面側では安易に`maxlength`属性に頼らず、書記素クラスタ単位（`Intl.Segmenter`等）で論理文字数を検証し、DB・API側には1漢字あたり最大2コードポイント／UTF-8最大8バイトを収容できる物理上限を設定する二段構えの設計が不可欠である。

### 正規表現による日本語バリデーションの罠（UTS #18）

入力チェックや形態素処理で長年使い回されてきた古い正規表現には、Unicode多漢字時代の重大な落とし穴が潜んでいる。Unicode正規表現の標準仕様は<strong>UTS #18（Unicode Regular Expressions）</strong>でレベル1〜3に分けて定義されており、実務では以下の点に留意する必要がある。

* **`[一-龠]`や`[亜-熙]`の破綻**：JIS X 0208時代の慣用表現である`[亜-熙]`は第1・第2水準漢字の並び順に依存するため、Unicodeでは無関係な漢字を大量に含む一方、拡張漢字を取りこぼす。`[一-龠]`（`U+4E00`〜`U+9FA0`）であっても、**BMP外漢字（`𠮷` `U+20BB7`・`𠮟` `U+20B9F`等）、CJK拡張A〜J、CJK互換漢字（`塚` `U+FA10`等）、さらに繰り返し記号「`々`」（`U+3005`）や「`ヶ`」（`U+30F6`）、IVSセレクタをすべて弾いてしまう**。
* **`\p{Script=...}` vs `\p{Script_Extensions=...}`（`scx`）の罠**：現代の正規表現エンジンでは符号位置の範囲直書きを避け、<strong><code>\p{Script=Han}</code></strong>や<strong><code>\p{Ideographic}</code></strong>を活用する。ただし長音符「`ー`」（`U+30FC`）や踊り字「`々`」（`U+3005`）・「`〆`」（`U+3006`）のように複数スクリプトで共用される文字は`Script=Common`に分類されるため、`\p{Script=Katakana}`や`\p{Script=Han}`だけでは取りこぼす。共用文字も含めて判定するには **`\p{Script_Extensions=Katakana}`**（`scx`）を使い分ける。
* **エンジン間の対応差と `/v` フラグ**：JavaScriptの `/u` フラグを忘れるとサロゲートペアが分断されるほか、ES2024の **`/v`（`unicodeSets`）フラグ**では集合演算（`[\p{Script_Extensions=Han}--\p{Unified_Ideograph}]` 等）や複数コードポイントの文字列プロパティ（`\p{RGI_Emoji}`）が標準利用できる。一方、Python標準の `re` モジュールは `\p{...}` や書記素クラスタ `\X` に非対応（サードパーティの `regex` が必要）、Go標準の `regexp`（RE2ベース）も `\X` に非対応といったエンジン差があるため、採用言語のUTS #18準拠度を確認して設計する必要がある。

### 波ダッシュ問題・ハイフン群・CP932変換表差

日本のレガシーシステム（Shift_JIS / EUC-JP / 汎用機）とUnicodeシステムの間で今なおトラブルの温床となっているのが、**JIS X 0208とUnicodeの対応表の食い違い（いわゆる波ダッシュ問題）**と、見た目が酷似した**ハイフン・ダッシュ・長音記号群**の混在である。

| 名称 | JIS X 0208 | 規格（Unicode標準 / macOS等） | CP932（Windows-31J / Java MS932） | 実務上の影響 |
|---|---|---|---|---|
| 波ダッシュ／全角チルダ | 1-33 | `〜` `U+301C` | `～` `U+FF5E` | WindowsとmacOS/Linux間で変換すると`?`へ化ける・検索不一致 |
| ダッシュ／水平線 | 1-29 | `—` `U+2014` | `―` `U+2015` | 住所の番地表記や文書記号で文字化け・突合不一致 |
| マイナス／全角ハイフンマイナス | 1-61 | `−` `U+2212` | `－` `U+FF0D` | 数値・電話番号・住所番地の表記揺れ |
| 双柱（平行記号） | 1-34 | `‖` `U+2016` | `∥` `U+2225` | 法律・数学表記での変換欠落 |
| セント・ポンド・否定記号 | 1-81等 | `¢` `£` `¬` (`U+00A2`等) | `￠` `￡` `￢` (`U+FFE0`等) | 金融・論理式データでの変換不一致 |

また、住所の番地や電話番号・口座番号では、ASCIIハイフンマイナス（`-` `U+002D`）、ハイフン（`‐` `U+2010`）、マイナス（`−` `U+2212`）、片仮名長音符（`ー` `U+30FC`）、ダッシュ（`―` `U+2015`）、全角ハイフンマイナス（`－` `U+FF0D`）の6種以上が入力時に無自覚に混入する。検索・名寄せパイプラインではこれらを同一記号へ正規化する一方、原本保存時は安易に破壊しない設計が求められる。

## ミドルウェア選定・移行・新規設計の実践指針

公共情報システムの新規構築やモダナイゼーションにあたっては、「製品カタログに『Unicode対応』と書いてある」という表面的な確認だけでは不十分である。以下の技術観点を調達仕様・設計レビュー・結合テストの必須チェック項目として組み込むことが求められる。

### 調達・設計で確認すべき6つの必須要件

1. **サロゲートペア・IVSのエンドツーエンド透過性**：画面入力 → API（JSON/UTF-8） → RDBMS格納（`AL32UTF8`/`UTF8`/`utf8mb4`等） → 検索 → CSV出力 → 帳票・PDF生成の全経路で、4バイト漢字（`𠮷`, `𠮟`）およびIVS（`葛󠄂`, `辻󠄂`）とCJK互換漢字（`神`, `塚`）が1ビットも欠落・変質しないことを実データで検証する。
2. **原本保持と検索用正規化インデックスの分離**：氏名・住所の原本カラムには安易なNFC/NFKCを掛けず正確な符号列（IVS含む）を保持し、名寄せ・検索専用の別カラムまたは関数インデックスにのみ正規化・縮退・基底文字化を適用する。
3. **文字数制限とバイト長設計の再定義**：画面・API・DBの桁数設計を「Shift_JIS 2バイト前提」から脱却させ、1漢字＝最大2コードポイント・UTF-8最大8バイトを収容できる物理サイズを確保しつつ、業務上の文字数チェックは書記素クラスタ単位（`Intl.Segmenter`、`StringInfo`、`grapheme_clusters`等）で実装する。
4. **帳票ミドルウェア・PDF生成のフォント対応**：行政事務標準文字（約7万字）を出力する帳票・PDFエンジンが、OpenType `cmap` Format 14（IVS）、複数フォント／OTCコレクションへの自動フォールバック、および正確な`/ToUnicode` CMap出力に対応しているかを確認する。
5. **照合順序（Collation）とメタデータ**：DBの照合順序が清音・濁音・半濁音や異体字を業務要件どおりに区別できるか確認し、ファイル名・テーブル名・連携ヘッダ等のメタデータにおけるエンコーディング規約（UTF-8 BOMなし等）を明文化する。
6. **レガシーシステムとの段階的移行・境界制御**：全面的なUnicode化を一度に完了できない基幹システムでは、新旧システムの境界（APIゲートウェイやETL基盤）に変換・縮退の責務を集約し、公式の縮退マップを用いた変換ルールとエラー処理（代替文字や例外通知、ログ記録）を一元管理する。内部で私用領域（PUA）や独自外字を残さざるを得ない過渡期であっても、外部連携インターフェースは原則としてUnicode（UTF-8＋IVS／MJ文字図形名対応）へ統一し、将来的な完全移行への道筋を確保しておくことが重要である。
