# Stashboard_bagsystem_sample

Sample bag mod for [StashBoard](https://github.com/anman1w2ef/StashBoard) (H3VR). It holds bag definitions (`*.stashbag.json`); StashBoard (1.4.0 or later) gives those items a grid panel of their own.

- `package/`: what goes into the Thunderstore zip: manifest, icon, README, CHANGELOG, MAKING_BAGS.md, and `Bags/` (the definitions, `*.stashbag.json`). In the zip, the bag system is in `Bags/` and the item models (the MeatKit build) in `Items/`
- `docs/ja/`: Japanese copies for checking (not in the zip)
- `models/`: the bags' models (OBJ, centimeters, Y up, the flat back at z = 0). `models/detailed/` (the bags as shown; the others give their size and place) and the two pouches are made by `tools/make_models.py`
- `unity/`: the Unity 5.6.7f1 project (MeatKit 3.1.2 with the OtherLoader package) that turns the models into items. Its menu **StashBoard > Make and build bags** (`unity/Assets/StashBags/Editor/StashBagBuilder.cs`) makes the items and builds them with MeatKit. The game's DLLs are not in git: open the project and run MeatKit > Scripts > Import Game first.
- `tools/pack.ps1`: makes the zip from `package/` and the MeatKit build (`-Label 0.1.0-a1` for a test build)

The definition format is described in `package/MAKING_BAGS.md`.

It has seven bags and two pouches of its own (asset bundles loaded by OtherLoader), and makes the game's own Backpack A a bag too.

With Unity closed, the build can also run in batch mode:

```
"C:\Program Files\Unity\Editor\Unity.exe" -batchmode -projectPath unity -executeMethod StashBags.StashBagBuilder.BatchMakeAndBuild -quit -logFile build.log
```

(Unity 5.6 with MeatKit may hang after "Cleanup mono" at the end; the build is done by then and the process can be stopped.)

The project's Virtual Reality SDKs (Player Settings > Other Settings) list only OpenVR. With Oculus in the list too, Quest Link started on the PC at every build (2026-12-08). MeatKit turns VR support on for the build, which the shaders need; the device list does not change the bundles (checked: byte-identical output).

## License

MIT (see LICENSE). The Unity project contains [MeatKit](https://github.com/H3VR-Modding/MeatKit) (MIT, `unity/LICENSE`) with the libraries it comes with (`unity/Assets/Managed/`), and Alloy (MIT, `unity/Assets/Alloy/LICENSE.txt`).
