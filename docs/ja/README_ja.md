# StashBoard bag system sample

[StashBoard](https://thunderstore.io/c/h3vr/p/AnNmann_1w2ef/StashBoard/) 用の、バッグ 7 種類とポーチ 2 種類です。それぞれに専用のグリッドのパネルが付きます。**好きなバックパックをバッグにすることもできます。** 必要なのは、ItemID と、この mod に入っているエディターだけです。

![銃をバッグに、マガジンをポーチに入れる](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/bag.gif)

**StashBoard 1.4.0 以降が必要です。** ないと、何も入らないただのバックパックになります。

## バッグ

アイテムスポナーの **StashBoard bags** フォルダにあります。場所は、OtherLoaderPatched があれば **MODDED CATEGORIES** の中、なければ **Tools/Toys > Backpack** の中です。

| バッグ | 区画（マス） | ポーチのスロット |
|---|---|---|
| **Small bag 1** | 3x2 と、1x2 のポケット | 2 |
| **Small bag 2** | 3x4 | 2 |
| **Medium bag 1** | 4x5 | 4 |
| **Medium bag 2** | 5x6 | 4 |
| **Medium bag 3** | 4x2、4x4 と、左右に 1x3 のポケット | 4 |
| **Large bag 1** | 5x7 | 6 |
| **Large bag 2** | 5x8 と、左右に 2x4 のポケット | 6 |
| **Pouch** | 3x3 | - |
| **Ammo pouch** | 2x3（弾だけ。弾薬パネル付き） | - |

- バッグは背中のスロット、ポーチは普通のクイックベルトのスロットに入ります。どれもハーネスにできます。
- ゲームの **Backpack A** もバッグになります：5x3、5x5 と、左右に 1x3 のポケット。
- 入れた物は、そのバッグ 1 つだけのものです。

## 使い方

![背中からバッグを取って開き、ポーチを開く](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/sample/open.gif)

| バッグを持って | Streamlined | Standard（タッチパッド） |
|---|---|---|
| パネルを開く・閉じる | **B / Y** | タッチパッドの上 |
| 空中に留める・外す | **A / X** | タッチパッドの下 |

- **動かす・向きを変える：** パネルの下の手のマークを掴みます。
- **ポーチ：** 区画の横のスロットに入れます。トリガーを引くと、中身が窓で開きます。
- **Ammo pouch：** 窓の左右のバーでトリガーを引きます。そこのスロットにマガジンを入れると、バッグの中の弾を込められます。
- **閉じる：** ハーネスにしたバッグは、閉じると元のスロットに戻ります。2 m 離れても閉じます（距離は StashBoard の OPTIONS > GENERAL > BAGS で変えられます）。

![Ammo pouch の弾をマガジンに込める](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/sample/ammo-pouch.gif)

## 自分のバッグを作る

**ItemID さえわかれば、誰でもアイテムをバッグにできます。** コードも Unity も要りません。エディターの画面でパネルを描いて、ファイルを保存するだけです。ゲームのバックパックにも、ほかの mod のバックパックにも使えます。

![エディター：ItemID を入れて、区画を描いて、保存する](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/sample/editor.gif)

1. この mod のフォルダの **`StashBagEditor.html`** をブラウザで開きます（ネット接続は不要）。
2. アイテムの **ItemID** を入れます（画像の Backpack A は、この mod がもう使っているので、ほかのアイテムにしてください）。
3. マスの上でドラッグして、区画を描きます。クリックで、ポーチのスロットを置けます。
4. **Save** を押します。ファイルを `BepInEx\plugins` の下に作った自分のフォルダに置いて、ゲームを再起動します。

StashBoard のバッグになっている間、アイテム自身のスロットは使えなくなります。先に中身を出しておいてください。残したいときは、エディターの **KeepOwnSlots** を ON にします。

**ItemID の調べ方：** アイテムを StashBoard のページにしまいます。それから `%USERPROFILE%\AppData\LocalLow\RUST LTD\Hot Dogs Horseshoes and Hand Grenades\StashBoard\` の `stash.json` を開き、アイテムの名前で探します。名前のすぐ前にある `"ItemID"` がそれです。

同じフォルダの `MAKING_BAGS.md` に、残りのこと（パネルの位置、ポーチ、自分のモデル、公開のしかた）が書いてあります。

## データ

バッグの中身は StashBoard が保存します（`bags.json`）。この mod を外しても消えません。
