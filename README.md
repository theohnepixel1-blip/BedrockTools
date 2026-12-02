# Armor Durability Status | Beta

A lightweight native mod for Minecraft Bedrock on Android (LeviLauncher) focused only on **Armor HUD / Armor Durability** display.

This is a stripped-down fork of [BedrockTools](https://github.com/QYCottage/BedrockTools) that keeps only the Armor HUD module.

## Features

- Armor HUD with durability status
- Native C++20 mod for LeviLauncher + Preloader
- Persistent configuration via the LeviLauncher mod menu

## System Requirements

- Android 9 or newer
- 64-bit ARM device (`arm64-v8a`)
- [LeviLauncher](https://github.com/LiteLDev/LeviLaunchroid)
- A Minecraft Bedrock version supported by the release you are using

## Installation

1. Install LeviLauncher.
2. Download the latest `.levipack` release.
3. Import the package from LeviLauncher's mod manager and enable it.
4. Launch Minecraft through LeviLauncher.

## Development Setup

Requirements:

- Android NDK r28c
- xmake
- Python 3

Build for Android ARM64:

```sh
xmake f -y -p android -a arm64-v8a -m release --ndk=/path/to/android-ndk-r28c --ndk_sdkver=28 --ndk_stdcxx=c++_shared
xmake -y
```

## License

MIT License

Original BedrockTools by [RadiantByte](https://github.com/RadiantByte) / QYCottage.
This fork keeps only the Armor HUD functionality.
