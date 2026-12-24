# Making your own StashBoard bags

This is how to turn an item into a StashBoard bag, using this sample as the starting point. It is for StashBoard 1.4.0; the file format may still change in later versions.

You do not need to write code. A bag is **one entry in a JSON file**: it names an item and describes the grid panel the item gets. The item can be:

- **an item that already exists**: from the base game or from another mod (for example the game's Backpack A, in `BackpackA.stashbag.json`), or
- **an item you make yourself**: a model loaded by OtherLoader, as this sample's seven bags are.

## 1. Look at the sample

Install this mod and StashBoard 1.4.0 or later (with a mod manager such as Gale or r2modman). Then open the mod's folder, usually `BepInEx\plugins\AnNmann_1w2ef-Stashboard_bagsystem_sample\`.

The mod is in two folders, one for each part:

| Folder | Part | Files |
|---|---|---|
| `Bags\` | **The bag system**: which items are bags, and their panels | `BackpackA.stashbag.json`: turns the game's Backpack A into a bag. **The simplest example**: one item, four compartments.<br>`SBBags.stashbag.json`: this mod's seven bags and two pouches, with pouch slots and an ammo panel. |
| `Items\` | **The items** (bag models): made with MeatKit and loaded by OtherLoader | `Stashboard_bagsystem_sample.dll`, `stashboard_bags`, `late_stashboard_bags`. Not needed for bags made from existing items. |
| (top) | Help | `MAKING_BAGS.md` (this guide) and `StashBagEditor.html` (an editor for the definition files, step 3). |

The two parts only meet through the ItemID: a definition in `Bags\` names an item, from `Items\` or from anywhere else.

In the game, spawn **Backpack A** (Tools/Toys > Backpack), hold it and press **B / Y**. Compare the panel you see with `BackpackA.stashbag.json`.

## 2. Find the item's ItemID

The definition needs the item's `ItemID` (the `ItemID` of its `FVRObject`).

- **Your own item:** use the ItemID you gave its FVRObject in Unity.
- **Someone else's item:** put it on a StashBoard page, then open `stash.json` in `%USERPROFILE%\AppData\LocalLow\RUST LTD\Hot Dogs Horseshoes and Hand Grenades\StashBoard\` and search for its name. The `"ItemID"` just before its `"DisplayName"` is the one you need. For items from mods, `modnames.json` in the same folder also lists each ID with the mod it comes from.

## 3. Write a definition file

**The easy way: `StashBagEditor.html`** in this mod's folder. Open it in a web browser (no internet needed) and:

- draw compartments by dragging on the grid, and click to put pouch slots, grab points and the padlock,
- fill in ItemID, Face, Up, Rotation, CellSize and the rest at the right,
- see problems as you go (the same checks StashBoard makes when the game starts),
- **Save** the `.stashbag.json` file, or **Open** one to change it (this sample's files open too).

It keeps your last work in the browser. The picture of the bag's axes shows where the panel goes, but how the model sits in those axes shows only in the game, so you still try the result there (steps 4 to 6).

**By hand**: make a new file whose name ends in **`.stashbag.json`**, for example `MyBags.stashbag.json`, and start from this:

```json
{
  "Format": 1,
  "Bags": [
    {
      "ItemID": "MyBackpack",
      "Sections": [
        { "X": 0, "Y": 0, "W": 5, "H": 4 }
      ],
      "Face": "-Z",
      "CellSize": 0.075
    }
  ]
}
```

- `"Format": 1` is the version of the file format. Keep it at 1.
- You can put several bags in one file: add more `{ ... }` entries to `"Bags"`, separated by commas.
- Keep the file in **UTF-8**. A missing or extra comma or bracket makes the whole file unreadable (the log says so; see step 5).

## 4. Put it where StashBoard reads it

StashBoard reads **every `*.stashbag.json` under `BepInEx\plugins`**, in any folder, **once, when the game starts**.

While you are trying things out, make a folder of your own in your profile, for example `BepInEx\plugins\MyBags\`, and put the file there. **Restart the game after every change to the file.**

Do not edit the files inside this sample's folder: the mod manager overwrites them when the sample is updated.

## 5. Check the log

Open `BepInEx\LogOutput.log` in your profile and search for `Bags:`.

| Log line | Meaning |
|---|---|
| `Bags: MyBackpack is a bag (MyBags\MyBags.stashbag.json): 1 compartment(s), 20 cells, ...` | It works. |
| `Bags: ...: MyBackpack is not used: (reason)` | That one bag was left out. Fix what the reason says. |
| `Bags: ... could not be read: ...` | The file is not valid JSON. |
| `Bags: ...: MyBackpack is defined twice; ...` | Another file already defines that ItemID. The first file read wins (files are read in name order). |
| `Bags: no bag definitions ...` | No file was found. Check the file name ends in `.stashbag.json`. |

## 6. Fit the panel in the game

Spawn the item, hold it and press **B / Y** (Streamlined) or **touchpad up** (Standard). Then adjust in this order and restart the game each time:

1. **`Face`**: the side of the bag the panel appears in front of, in the bag's own axes. If the panel is inside or behind the bag, try `-Z`, `+Z`, `+X`, `-X` in turn.
2. **`CellSize`**: how big one cell looks, in meters. The sample uses 0.075. It changes only the look; items take the same number of cells as on a StashBoard page.
3. **`Sections`**: the compartments. See the next step.
4. **`Gap`** and **`Offset`**: fine adjustments of the panel's position, in meters.

**If the panel is on the right side but turned the wrong way** (upside down or lying on its side), the item's model is not upright in its own axes. Fix it with **`Up`**, the bag's axis that should point up on the panel:

| The panel is | Try |
|---|---|
| upside down | `"Up": "-Y"`, or `"Rotation": { "x": 0, "y": 0, "z": 180 }` |
| lying on its side | `"Up": "+X"` or `"Up": "-X"` (or `+Z` / `-Z`) |
| tilted a little | `"Rotation"`, in degrees: `z` turns it within its own plane, `x` and `y` tilt it |

`Up` cannot be on the same axis as `Face` (for example `Face` `-Z` with `Up` `+Z`); the log says so.

## 7. Lay out the compartments

`Sections` is a list of compartments. Each is `W` × `H` cells, with its top-left corner at `X`, `Y`, counted in cells from the top-left of the panel. X and Y can have decimals, which leaves gaps between compartments. An item fits inside one compartment only.

Backpack A, as an example:

```json
"Sections": [
  { "X": 1.5, "Y": 0,   "W": 5, "H": 3 },
  { "X": 1.5, "Y": 3.5, "W": 5, "H": 5 },
  { "X": 0,   "Y": 1.6, "W": 1, "H": 3 },
  { "X": 7,   "Y": 1.6, "W": 1, "H": 3 }
]
```

A 5 × 3 compartment on top, a 5 × 5 below it with half a cell of space between them, and a 1 × 3 pocket on each side.

**Decide the compartments before you release.** What a bag holds is saved by cell. If you later reorder the compartments or change their size, items move to other places. Items that no longer fit anywhere are kept: put the bag into the BAG slot (StashBoard's SIDE tab) to take them out.

## 8. Optional parts

| Field | What it does | Default |
|---|---|---|
| `Name` | The bag's name, in the log | the item's name |
| `Cols`, `Rows` | One W × H compartment, instead of `Sections` | (not needed when `Sections` is there) |
| `Gap` | Meters from the bag's side to the panel | 0.03 |
| `Offset` | `{ "x": .., "y": .., "z": .. }`: moves the panel, in meters, in the bag's own axes | 0 |
| `Up` | The bag's axis that points up on the panel: `+X` ~ `-Z`, not on `Face`'s axis | `+Y` (`+Z` when `Face` is `+Y` or `-Y`) |
| `Rotation` | `{ "x": .., "y": .., "z": .. }`: turns the panel about its own middle, in degrees (`z` 180 = upside down) | 0 |
| `Handles` | The grab points: `[ { "X": .., "Y": .. }, ... ]`, up to 4, in cells (they can be outside the panel) | 2 under the panel |
| `Lock` | Where the padlock shows while the bag is locked in the air: `{ "X": .., "Y": .. }` in cells | under the middle of the panel |
| `Accepts` | `All`, or `Rounds` (rounds only, for an ammo pouch) | `All` |
| `PouchSlots` | How many pouch slots (1 × 1 frames beside the compartments) the bag has, 0 ~ 8 | 0 |
| `PouchSlotAt` | The top-left cell of each pouch slot: `[ { "X": .., "Y": .. }, ... ]`. Slots you leave out are placed for you | one column on the right, then one on the left |
| `StashW`, `StashH` | Leave these out in most cases. They force how many cells the bag itself takes on a StashBoard page and inside other bags, whatever the size rules say (both, 1 ~ 20). The larger one goes along the bag's long side. When you change or remove them, bags already stored change too | Auto: from the size of its body, without the straps; a pouch 2 × 2 |
| `Pouch` | `true`: this bag can go into another bag's pouch slots. Trigger on it there to open its window | `false` |
| `KeepOwnSlots` | `true`: the item's own QuickBelt slots (for example a backpack mod's pockets) keep working beside the panel. What is in them stays in them, and goes onto a StashBoard page with the bag | `false`: they are turned off, and what was in them falls out |
| `AmmoPanel` | `true`: bars at the sides of the panel open the AMMO tab's controls for the rounds in the bag and in the bags inside it. With no `Sections`, `Cols` or `Rows`, the bag is only an ammo panel: its controls open in the middle of the panel whenever the panel is open (4 × 3.2 cells; `CellSize` changes the size). It then finds rounds in the bag it is in | `false` |

Limits: compartments 1 ~ 20 cells each way, at most 16 of them, and they must not overlap. `CellSize` is 0.01 ~ 0.20 m.

See `SBBags.stashbag.json` for pouch slots (`SB_MediumBag1`), a pouch (`SB_Pouch`), and a pouch for rounds with an ammo panel (`SB_AmmoPouch`).

## 9. Making the bag item itself (only for new models)

Skip this step if your bag is an existing item.

A new bag is made like any other OtherLoader item, for example with MeatKit: a model, an `FVRObject` with its ItemID, and a spawner entry. Points to keep in mind:

- Give it a **Rigidbody mass** that fits the bag (this sample uses 0.3 ~ 3.5 kg).
- If it should go on the back slot, make it a backpack as the game's are (QuickBelt slot type **Backpack**).
- The bag's own QuickBelt slots are turned off while StashBoard runs: what it holds goes on the panel. Set `KeepOwnSlots` to `true` to keep them.
- The sample's Unity project, with the editor script that builds its bags (`StashBagBuilder.cs`), is in this mod's GitHub repository.

## 10. Release it

Package it as a normal Thunderstore mod: `manifest.json`, `icon.png`, `README.md`, your `*.stashbag.json` and, for new models, your MeatKit build. Keeping them in two folders, as this sample does (`Bags\` and `Items\`), shows which part is which. The MeatKit DLL loads its asset bundles from its own folder, so keep the DLL and the bundles together.

- **Dependencies:** list the mod the item comes from (if it is not yours) and **StashBoard** (`AnNmann_1w2ef-StashBoard-1.4.0`). Without StashBoard, the file does nothing and the item stays a plain item.
- **Bag contents are saved by StashBoard** (`bags.json`), not by your mod. Removing your mod does not delete them.

## Notes

- If two files define the same ItemID, only one of them is used (the one read first). Do not ship definitions for another mod's items if that mod may ship its own.
- How a bag with an inventory system of its own (for example a volumetric backpack mod) behaves together with StashBoard's panel has not been tested.
- Questions and reports: the StashBoard GitHub repository (`anman1w2ef/StashBoard`).
