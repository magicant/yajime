# How to build Yajime in Windows

<!-- disableFinding(LINK_RELATIVE_G3DOC) -->

## Summary

If you are unsure about what the following commands do, please review the
descriptions below to understand the operations before running them.

```
git clone https://github.com/magicant/yajime.git
cd yajime\src

python build_tools/update_deps.py
python build_tools/build_qt.py --release --confirm_license
python ../yajime/set_version.py 1
bazelisk build package --config release_build

python build_tools/open.py bazel-bin/win32/installer/Yajime64.msi
```

If Yajime is already installed, replace `1` as described in
[Set the version number](#set-the-version-number).

> [!TIP]
>
> You can also download `Yajime64.msi` from GitHub Actions. Check
> [Build with GitHub Actions](#build-with-github-actions) for details.

## Setup

### System Requirements

64-bit Windows 10 or later.

### Software Requirements

Building Yajime on Windows requires the following software.

*   [Visual Studio 2022 Community Edition](https://visualstudio.microsoft.com/downloads/#visual-studio-community-2022)
    with the following components.
    *   Windows 11 SDK
    *   MSVC v143 - VS 2022 C++ x64/x86 build tools (Latest)
    *   MSVC v143 - VS 2022 C++ ARM64/ARM64EC build tools (Latest)
    *   C++ ATL for latest v143 build tools (x86 & x64)
    *   C++ ATL for latest v143 build tools (ARM64/ARM64EC)
*   Python 3.12 or later.
*   `.NET 6` or later (for `dotnet` command).
*   [Bazelisk](https://github.com/bazelbuild/bazelisk)

> [!TIP]
>
> The following Visual Studio components can be skipped if you do not build
> Yajime for ARM64.
>
>  *   MSVC v143 - VS 2022 C++ ARM64/ARM64EC build tools (Latest)
>  *   C++ ATL for latest v143 build tools (ARM64/ARM64EC)

> [!TIP]
>
> Visual Studio 2026 Community Edition is also supported to build Yajime. When
> both VS 2022 and 2026 are installed, VS 2022 will be used.

> [!NOTE]
>
> Bazelisk is a wrapper of [Bazel](https://bazel.build) that allows you to use a
> specific version of Bazel.

### Download the repository from GitHub

```
git clone https://github.com/magicant/yajime.git
cd yajime\src
```

Hereafter you can do all the operations without changing directory.

### Check out additional build dependencies

```
python build_tools/update_deps.py
```

In this step, additional build dependencies will be downloaded, including:

*   [LLVM 23.1.6](https://github.com/llvm/llvm-project/releases/tag/llvmorg-23.1.6)
*   [MSYS2 2025-02-21](https://github.com/msys2/msys2-installer/releases/tag/2025-02-21)
*   [Ninja 1.11.0](https://github.com/ninja-build/ninja/releases/tag/v1.11.0)
*   [Qt 6.9.1](https://download.qt.io/archive/qt/6.9/6.9.1/submodules/qtbase-everywhere-src-6.9.1.tar.xz)
*   [.NET tools](../dotnet-tools.json)

## Build

### Build Qt

```
python build_tools/build_qt.py --release --confirm_license
```

If you would like to manually confirm the Qt license, omit the
`--confirm_license` option.

### Set the version number

```
python ../yajime/set_version.py 1
```

This rewrites `src/version.bzl` so that the version number becomes
`year.month.number` (for example, `26.12.1`), where `number` is a serial number
you choose. Without this step, the version number stays that of Mozc, which is
lower than `year.month.number`.

If Yajime is already installed, choose a number that makes the version higher
than the installed one, and increase it every time you rebuild. The installer
refuses to replace a newer version, and it does not update the installed files
when the version is the same.

Do not commit the change to `src/version.bzl`. To undo it, run
`git restore version.bzl`.

### Build Yajime

Assuming `bazelisk` is in your `%PATH%`, run the following command to build
Yajime for Windows.

```
bazelisk build package --config release_build
```

#### Install Yajime

After building Yajime, run the following command to install it:

```
python build_tools/open.py bazel-bin/win32/installer/Yajime64.msi
```

#### Uninstall Yajime

To uninstall Yajime, press <kbd>Win</kbd>+<kbd>R</kbd> to open the Run dialog
and type `ms-settings:appsfeatures-app`, or run the following command in the
terminal:

```
start ms-settings:appsfeatures-app
```

Then, uninstall `Yajime` from the list of installed applications.

### Cross compilation

By default, `Yajime64.msi` is built for the host CPU architecture. To explicitly
specify the target CPU architecture, specify build options as follows:

#### To build x64 installer

```
python build_tools/build_qt.py --release --confirm_license --target_arch=x64
bazelisk build package --config release_build --platforms=//:windows-x86_64
```

#### To build ARM64 installer

```
python build_tools/build_qt.py --release --confirm_license --target_arch=arm64
bazelisk build package --config release_build --platforms=//:windows-arm64
```

#### To build a universal installer for both X64 and ARM64

```
python build_tools/build_qt.py --release --confirm_license --target_arch=x64
bazelisk build package --config release_build --platforms=//:windows-x86_64 --config win_universal_installer
```

## Bazel command examples

### Bazel User Guide

*   [Build programs with Bazel](https://bazel.build/run/build)
*   [Commands and Options](https://bazel.build/docs/user-manual)
*   [Write bazelrc configuration files](https://bazel.build/run/bazelrc)

### Run all tests

```
bazelisk test ... --build_tests_only -c dbg
```

> [!NOTE]
>
> `...` means all targets under the current and subdirectories.

--------------------------------------------------------------------------------

## Build with GitHub Actions

GitHub Actions are already set up in
[windows.yaml](../.github/workflows/windows.yaml). With that, you can build and
install Yajime with your own commit as follows.

1.  Fork https://github.com/magicant/yajime to your GitHub repository.
2.  Push a new commit to your own fork.
3.  Click "Actions" tab on your fork, and run the workflow manually.
4.  Wait until the workflow run succeeds.
5.  Download `Yajime64.msi` from the action result page.
6.  Install `Yajime64.msi`.

Files on the GitHub Actions page remain available for up to 90 days.

The third part of the version number is the number of times the workflow has run
in your fork. If the installer reports that a newer version is already
installed, uninstall Yajime before installing yours.

--------------------------------------------------------------------------------

## Build with GYP (deprecated):

⚠️ The GYP build is deprecated and no longer supported.

Please check the previous version for more information.
https://github.com/google/mozc/blob/3.33.6089/docs/build_mozc_in_windows.md#build-with-gyp-maintenance-mode
