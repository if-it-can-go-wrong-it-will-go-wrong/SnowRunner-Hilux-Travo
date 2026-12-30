# Hilux Travo for SnowRunner

**English** · [Українською](README.uk.md) · [Download 5.12.1 preview for Windows x64](https://github.com/if-it-can-go-wrong-it-will-go-wrong/SnowRunner-Hilux-Travo/releases/download/v5.12.1/Hilux-Travo-5.12.1-Windows-x64.zip) · [Release notes and checksum](https://github.com/if-it-can-go-wrong-it-will-go-wrong/SnowRunner-Hilux-Travo/releases/tag/v5.12.1)

A left-hand-drive Hilux scout with a choice of two animated pop-up campers, five tyre sizes and three suspension heights. Built around **[Hilux 2026 by CarlosTrevino](https://mod.io/g/snowrunner/m/prueba-para-las-personas)**. The original truck stays in the store, so you can drive both and compare them.

![A black Travo with the TP07 raised and a white Travo with the TP03 closed](screenshots/hilux-travo.jpg)

*Two ways to set up the same pickup. The black Travo rides on 35″ tyres with a 50 mm lift. The white one sits on the stock suspension and 31″ tyres.*

**5.12.1 preview** · [Previous release 5.12](https://github.com/if-it-can-go-wrong-it-will-go-wrong/SnowRunner-Hilux-Travo/releases/tag/v5.12)

Travo now uses a separate [inner glass surface](https://expeditions-guides.saber.games/truck_modding/general_info/fbx_file_structure/special_meshes/) for the driver's view. The camera and exterior use the same two glass textures. The new material has a lighter tint and no metallic finish. We checked the geometry and texture data. The view and reflections still need a visual check in SnowRunner. All four screenshots show 5.12.

**Updating from the 5.12 Windows kit?** Close SnowRunner, extract the 5.12.1 ZIP into a new folder and choose **1** in `Travo.cmd`. Keep the original backup. The update preserves vehicle IDs, purchases and both camper sizes.

## Install on Windows

1. Back up your save. In the SnowRunner Mod Browser, subscribe to **[Hilux 2026 by CarlosTrevino](https://mod.io/g/snowrunner/m/prueba-para-las-personas)**, let the download finish and enable it. The kit supports the original **Windows v5.0.1** files. Exit the game completely.
2. Extract [the release ZIP](https://github.com/if-it-can-go-wrong-it-will-go-wrong/SnowRunner-Hilux-Travo/releases/download/v5.12.1/Hilux-Travo-5.12.1-Windows-x64.zip) into a new writable folder outside the game and mod folders. Open **`Travo.cmd`**. On first run, press **Y** to download portable Python and NumPy. The launcher checks both downloads and keeps them in this folder.
3. Choose **1** to install and confirm with **Y**. If prompted for a path, select the folder named `5690570` containing `Hilux2026.pak` and `pc.pak`.
4. Keep the original mod enabled. Open **Truck Store → Scouts → Toyota Hilux Travo (Copy)** in a US garage. The base price is 30,500.

The kit builds the second vehicle locally inside the original mod's two archives. It backs up both files before writing and leaves your saves alone. You only need the one subscription. See [credits and permissions](NOTICE.md) before use. Keep the assembled files private.

## Campers and controls

In **Customize → Frame Addons**, fit the **Factory pickup bed**. Remove the sports bar, bed cover, roof rack and fuel cans if fitted. Choose one QIAN camper and a weight. The 800 kg option models a loaded camper with the heaviest supplies, water and batteries low in the bed.

![Rear view of the closed TP03 and deployed TP07 showing the fittings, window panels and struts](screenshots/qian-campers.jpg)

| In-game specification | TP03 | TP07 |
|---|---:|---:|
| Nominal shell length | 3,050 mm | 3,350 mm |
| Mattress | 2,000 × 1,550 mm | 2,000 × 1,780 mm |
| Roof width including edge trim | 1,690 mm | 1,848 mm |
| Roof travel | 620 mm | 770 mm |
| Weight options | 450 or 800 kg | 450 or 800 kg |

**To open the roof**, leave the garage, park, start the engine and open **Functions** (default **V**). Select **TP03 · Raise / lower roof** or **TP07 · Raise / lower roof** once. Select the same action again to fold it down. Let the cycle finish before toggling again.

The rigid panels fold along black diagonal corners. The struts telescope with the lid, the awning stays on the fixed body and the lid pauses on the way down to give the panels room to fold.

Both models are **approximate recreations** for a five-foot pickup bed, made in Blender from photographs and published dimensions of the QIAN [TP03](https://www.qiancamper.com/product/tp03-slide-in-camper.html) and [TP07 slide-in](https://www.qiancamper.com/product/tp07-slide-in-camper.html). The hard-wall TP03 is our own interpretation. Dimensions and masses above describe the game models.

## Wheels and suspension

![Three Hilux builds in the rain with the AT39 setup in the right foreground](screenshots/travo-at39.jpg)

*The truck on the right runs Travo AT39 R17 with the 90 mm lift. Both campers are open behind it.*

The **35″ setup takes inspiration from the Arctic Trucks AT35**. The 37″ and 39″ options keep a 17″ rim and add sidewall height. Pick the **Travo** tyres in the garage to get the matching wheels. Standard Scout tyre options use their own models.

| Travo tyre | Width | Rim | Compatible suspension |
|---|---:|---:|---|
| OE 31″ · 265/60 R18 | 265 mm | 18″ | Stock, +50, +90 mm |
| AT33 | 285 mm | 17 × 9″ | Stock, +50, +90 mm |
| AT35 | 315 mm | 17 × 10″ | +50 or +90 mm |
| AT37 | 315 mm | 17 × 10″ | +90 mm |
| AT39 | 343 mm | 17 × 10″ | +90 mm |

Fit the suspension first to unlock the larger sizes. The factory tyre has an outside diameter of 775.2 mm and appears as 31″ in the garage.

## What changed from Hilux 2026

The original model was large for a double-cab pickup. Travo shortens the wheelbase by 670 mm and brings the overall length down by about 1.25 m. The suspension, attachment points, camera, wheel centres and body geometry were adjusted together.

| Measured in the game files | Hilux 2026 v5.0.1 | Travo 5.12.1 |
|---|---:|---:|
| Class | Offroad | Scout |
| Length with factory bumpers | 6,575 mm | 5,320 mm |
| Width across the stock bed, excluding mirrors | 2,203 mm | 1,885 mm |
| Wheelbase | 3,755 mm | 3,085 mm |
| Front track | 1,970 mm | 1,530 mm |
| Rear track | 1,960 mm | 1,555 mm |
| Axle centre to cab roof, excluding antenna | 1,844 mm | 1,440 mm |
| Sum of truck body masses, excluding wheels | 5,135 kg | 1,990 kg |

These are rounded mesh and physics measurements. The axle-to-roof measurement removes the effect of tyres and suspension. With the OE tyre radius, nominal height to the antenna is about 1,865 mm. Actual ride height changes with load and terrain.

- **Drivetrain**

  Choose the 2.4 2GD-FTV (150 PS, 400 Nm) or 2.8 1GD-FTV (204 PS, 500 Nm), Toyota AC60F six-speed automatic and either rear-wheel drive or selectable 4WD. The tank holds 80 litres. Engine figures describe the real-world references used to tune the game.
- **Handling**

  Revised throttle response, brake delay, four-wheel parking brake, tyre deformation and damping. Stiffer rear springs help support a loaded camper. The front discs and calipers now follow steering.
- **Body and equipment**

  Corrected headlamp fit, engine start indicator, damage zones, bumpers, hitch, winch and accessory mounts. Separate part identifiers keep oversized Hilux 2026 accessories off the smaller Travo.
- **Paint**

  White, grey, gold and deep black, each in smooth gloss and a matte Raptor-style finish. The matte finish avoids a coarse bump pattern across the doors.

## Behind the wheel

![Left-hand-drive cabin with the illuminated tachometer, speedometer, fuel gauge and radio display](screenshots/cockpit.jpg)

The driver, steering column, camera and instruments move to the left. The conversion corrects the steering pivot, button lettering and badges, closes gaps at the wheel and air vents, and revises the A-pillar grab handle. The tachometer, speedometer and fuel gauge work behind the wheel. The centre screen shows a static radio and map graphic.

The truck, upgrades and camper controls have **English and Russian** in-game text. The guide is available in [Ukrainian](README.uk.md). The store and HUD use dedicated Travo artwork.

## Check, restore and compatibility

- **2 · Check** verifies the installed archives. A mod update or re-download can replace local changes. If Travo is missing, verify the files before loading your save. A different original version needs a compatible kit.
- **3 · Restore** puts the verified original files back. Sell your Travo trucks and their upgrades in-game first, then exit SnowRunner. The backup is in `%LOCALAPPDATA%\HiluxTravo\5.12\5690570`.
- Driving, wheel selection and both roof mechanisms were tested in-game with the development build. The Windows kit reproduces all 93 Travo entries and has been tested on copies for installation, upgrade from 5.12, verification, rollback and restore. The combined subscription has yet to be verified in a live game. Co-op and consoles are untested.

[SnowRunner](https://www.focus-entmt.com/en/games/snowrunner) by Saber Interactive and Focus Entertainment · [Original Hilux 2026 by CarlosTrevino](https://mod.io/g/snowrunner/m/prueba-para-las-personas) · [Credits and third-party notices](NOTICE.md)

*Unofficial, free community project. All product names and marks belong to their respective owners.*
