# StashBoard bag system sample

Seven bags and two pouches for [StashBoard](https://thunderstore.io/c/h3vr/p/AnNmann_1w2ef/StashBoard/), each with a grid panel of its own. **You can also turn any backpack you like into one**: all you need is its ItemID and the editor in this mod.

![Guns go into the bag, magazines into its pouch](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/bag.gif)

**Needs StashBoard 1.4.0 or later.** Without it, the bags are plain backpacks that hold nothing.

## The bags

They are in the item spawner, in the folder **StashBoard bags**: under **MODDED CATEGORIES** with OtherLoaderPatched, otherwise under **Tools/Toys > Backpack**.

| Bag | Compartments (cells) | Pouch slots |
|---|---|---|
| **Small bag 1** | 3x2 and a 1x2 pocket | 2 |
| **Small bag 2** | 3x4 | 2 |
| **Medium bag 1** | 4x5 | 4 |
| **Medium bag 2** | 5x6 | 4 |
| **Medium bag 3** | 4x2, 4x4, and a 1x3 pocket on each side | 4 |
| **Large bag 1** | 5x7 | 6 |
| **Large bag 2** | 5x8 and a 2x4 pocket on each side | 6 |
| **Pouch** | 3x3 | - |
| **Ammo pouch** | 2x3, rounds only, with an ammo panel | - |

- Bags go on the back slot, pouches into ordinary quickbelt slots. All of them can be harnessed.
- The game's own **Backpack A** becomes a bag too: 5x3, 5x5, and a 1x3 pocket on each side.
- What you put in stays with that one bag.

## How to use

![Take the bag from your back, open it, then open its pouches](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/sample/open.gif)

| Holding the bag | Streamlined | Standard (touchpad) |
|---|---|---|
| Open or close the panel | **B / Y** | Touchpad up |
| Lock the bag in the air, or unlock it | **A / X** | Touchpad down |

- **Move or turn it:** grab a hand mark under the panel.
- **Pouches:** put a pouch into a slot beside the compartments. Pull the trigger on it to open it in a window.
- **Ammo pouch:** pull the trigger on the bar at either side of its window. Put a magazine into the slot there and fill it with the rounds in the bag.
- **Closing:** a harnessed bag goes back to its slot when you close it. The panel also closes when you walk 2 m away (you can change the distance in StashBoard's OPTIONS > GENERAL > BAGS).

![Fill a magazine from the ammo pouch](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/sample/ammo-pouch.gif)

## Make your own bags

**If you know an item's ItemID, you can make it a bag.** No code and no Unity: draw the panel in the editor and save the file. It works for the game's backpacks and for backpacks from other mods.

![The editor: type the ItemID, draw the compartments, save](https://raw.githubusercontent.com/anman1w2ef/StashBoard/main/docs/images/sample/editor.gif)

1. Open **`StashBagEditor.html`** in this mod's folder with a web browser (no internet needed).
2. Type the item's **ItemID** (not Backpack A's as in the picture: this mod already uses it).
3. Drag on the grid to draw compartments. Click to add pouch slots.
4. Press **Save**. Put the file into a folder of your own under `BepInEx\plugins`, and restart the game.

The item's own slots are turned off while it is a StashBoard bag, so empty them first. **KeepOwnSlots** in the editor keeps them.

**How to find an ItemID:** store the item on a StashBoard page. Then open `stash.json` in `%USERPROFILE%\AppData\LocalLow\RUST LTD\Hot Dogs Horseshoes and Hand Grenades\StashBoard\` and search for the item's name. The `"ItemID"` just before the name is the one.

`MAKING_BAGS.md` in the same folder has the rest: where the panel sits on the bag, pouches, your own models, and releasing your bags.

## Your data

StashBoard saves what a bag holds (`bags.json`). Removing this mod does not delete it.
