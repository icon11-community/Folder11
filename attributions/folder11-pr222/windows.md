# Windows utility Folder11 source credits

All artwork originates from the official public projects. SVGs contain paths and gradients only, no embedded raster, network reference, copied app executable, or script. Raster assets were converted locally to vectors. The standalone small variants preserve the original-color mark on a transparent 256×256 canvas as in Folder11’s existing examples; the three folder color schemes share matching small filenames.

## UniGetUI
- Source: https://github.com/marticliment/UniGetUI/blob/b4120db84e9db763b2306b2afcc7f7ab5f26c2db/media/assets/devolutions-unigetui-icon.svg
- Official Devolutions UniGetUI vector; cropped transparent side padding only. Preserve original gradient geometry and stops.

## Windhawk
- Source: https://github.com/ramensoftware/windhawk/blob/929b711c063b7b976b3e1727bde30dd34823e68c/src/windhawk-core/ui/icons/main-icon-no-background.svg
- Official transparent hawk SVG path; original white symbol uses the official full icon background shade #333333 on the white folder for visibility. No geometry redrawn.

## FanControl
- Source: https://github.com/Rem0o/FanControl.Releases/blob/01dd18377d7b933505107da9b970fe939b020cd2/FanControl.zip
- Extracted the actual 256px icon from official FanControl.exe PE resources in the repository ZIP, without running it; traced the original two-color fan, black outline and center, and retained white blades for original logo.

## CrystalDiskInfo
- Source: https://github.com/hiyohiyo/CrystalDiskInfo/blob/cabe686f0b09a8d0a777a24b410c0041630010ad/resN/DiskInfo.ico
- Official Normal Edition icon 256px layer. Removed the blue square app background using hue and foreground connected-component mask; traced original hard disk and magnifier into vector color facets.

## CrystalDiskMark
- Source: https://github.com/hiyohiyo/CrystalDiskMark/blob/0ceaa7aee343d039438104fc18b7a7304531cd3d/res/DiskMark.ico
- Official standard icon 256px layer. Removed its green square background with a hue / foreground mask, preserving the stopwatch and hard drive; color vector trace retains clock-face detail.

## EarTrumpet
- Source: https://github.com/File-New-Project/EarTrumpet/blob/3e76d9128c4d6279edcbcc421396dd8cd0097d85/EarTrumpet.Package/Assets/Square44x44Logo.altform-unplated_targetsize-256.png
- Official 256px Store release icon, cropped transparent padding; omitted soft shadow, traced original gold trumpet with aperture and dark overlap.

## TranslucentTB
- Source: https://github.com/TranslucentTB/TranslucentTB/blob/62276f0d1b43be03ada0ae90063f2cb95a74c2f3/AppPackage/Assets-Release/Square44x44Logo.targetsize-256_altform-unplated.png
- Official release 256px transparent taskbar/app artwork. Three original letter paths traced from raster; subtle vertical color gradients reconstructed from sampled official raster colors at five positions.

Folder geometry: Folder11-compatible template generated with the shared local folder11-icons/scripts/generate.mjs, unmodified.
The app artwork remains subject to the respective upstream project’s license and branding terms.
