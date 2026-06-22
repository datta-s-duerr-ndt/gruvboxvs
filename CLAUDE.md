# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A Visual Studio extension (VSIX) that ports the [jdinhify gruvbox VS Code theme](https://github.com/jdinhify/vscode-theme-gruvbox/) to Visual Studio 2022. It ships 6 themes: Dark and Light variants at three contrast levels (Hard, Medium, Soft).

This is a fork of [jekelly/gruvboxvs](https://github.com/jekelly/gruvboxvs) with the active branch `feat/resharper-cpp-colors` adding:
- Human-readable `.vstheme` XML source (compiled to `.pkgdef` at build time by `Microsoft.VisualStudio.VsixColorCompiler`)
- ReSharper C++ semantic color support (42 classifications)

The extension has minimal C# code — `gruvboxvsPackage.cs` is a near-empty `AsyncPackage` stub required for VSIX packaging. All actual theme content lives in the six `.vstheme` files.

## Build

Build requires Windows with MSBuild and NuGet available (Visual Studio 2022 with the **Visual Studio extension development** workload, or VS Build Tools).

```powershell
# From repo root
msbuild gruvboxvs.sln /t:Restore /p:Configuration=Release
msbuild gruvboxvs\gruvboxvs.csproj /p:Configuration=Release /p:DeployExtension=false
```

Output lands in `gruvboxvs\bin\Release\` as `gruvboxvs.vsix`.

**Critical:** `Microsoft.VisualStudio.VsixColorCompiler` is pinned to version `[17.0.31709.430]` in the `.csproj`. Any other version causes build errors — do not change this.

The `.pkgdef` files in `gruvboxvs/` are **generated build output** (git-ignored). Do NOT hand-edit them; edit the `.vstheme` source files instead.

## How Themes Are Structured

### Source files

Six `.vstheme` XML files are the source of truth:
```
gruvboxvs/
  gruvbox-hard-dark.vstheme
  gruvbox-hard-light.vstheme
  gruvbox-med-dark.vstheme
  gruvbox-med-light.vstheme
  gruvbox-soft-dark.vstheme
  gruvbox-soft-light.vstheme
```

Each `.vstheme` follows the standard VS theme XML schema:
```xml
<Themes>
  <Theme Name="gruvbox-med-dark" GUID="{...}" BaseGUID="{...}">
    <Category Name="Roslyn Text Editor MEF Items" GUID="{75A05685-00A8-4DED-BAE5-E7A50BFA929A}">
      <Color Name="class name">
        <Background Type="CT_RAW" Source="FF282828" />
        <Foreground Type="CT_RAW" Source="FFFABD2F" />
      </Color>
      <!-- ... -->
    </Category>
    <!-- 59 categories total -->
  </Theme>
</Themes>
```

Colors are **AARRGGBB** hex strings. `FF` prefix = fully opaque. Absent colors use `CT_INVALID` with `Source="00000000"` or are omitted entirely. The `BaseGUID` is the VS built-in fallback theme (dark or light).

The `Roslyn Text Editor MEF Items` category (GUID `{75A05685-00A8-4DED-BAE5-E7A50BFA929A}`) holds both the Roslyn C# colors and the ReSharper C++ semantic colors.

### Build pipeline

`Microsoft.VisualStudio.VsixColorCompiler` (pinned to `17.0.31709.430`) compiles each `.vstheme` into a binary `.pkgdef` during the VSSDK build. The manifest pulls all generated pkgdefs via a single dynamic asset entry (`PkgdefProjectOutputGroup`).

## Canonical Gruvbox Palette

**Red is reserved for errors — never assign red to a syntax token.**

### Dark themes

| Role        | Hex       | AARRGGBB    | Notes                                      |
|-------------|-----------|-------------|--------------------------------------------|
| bg hard     | `#1d2021` | `FF1D2021`  | Hard contrast background                   |
| bg medium   | `#282828` | `FF282828`  | Medium contrast background                 |
| bg soft     | `#32302f` | `FF32302F`  | Soft contrast background                   |
| fg          | `#ebdbb2` | `FFEBDBB2`  | Default foreground text                    |
| gray        | `#928374` | `FF928374`  | Comments, muted text                       |
| **red**     | `#fb4934` | `FFFB4934`  | **Errors only — not used for syntax**      |
| green       | `#b8bb26` | `FFB8BB26`  | Strings, namespaces                        |
| yellow      | `#fabd2f` | `FFFABD2F`  | Types, functions, parameters               |
| blue        | `#83a598` | `FF83A598`  | Properties, macros                         |
| purple      | `#d3869b` | `FFD3869B`  | Numbers                                    |
| aqua        | `#8ec07c` | `FF8EC07C`  | Identifiers, fields, operators             |
| orange      | `#fe8019` | `FFFE8019`  | Keywords (replaces red for C++ keywords)   |

### Light themes

| Role        | Hex       | AARRGGBB    | Notes                                      |
|-------------|-----------|-------------|--------------------------------------------|
| bg hard     | `#f9f5d7` | `FFF9F5D7`  |                                            |
| bg medium   | `#fbf1c7` | `FFFBF1C7`  |                                            |
| bg soft     | `#f2e5bc` | `FFF2E5BC`  |                                            |
| fg          | `#3c3836` | `FF3C3836`  |                                            |
| gray        | `#928374` | `FF928374`  | Comments (same shade as dark)              |
| **red**     | `#9d0006` | `FF9D0006`  | **Errors only — not used for syntax**      |
| green       | `#79740e` | `FF79740E`  |                                            |
| yellow      | `#b57614` | `FFB57614`  |                                            |
| blue        | `#076678` | `FF076678`  |                                            |
| purple      | `#8f3f71` | `FF8F3F71`  |                                            |
| aqua        | `#427b58` | `FF427B58`  |                                            |
| orange      | `#af3a03` | `FFAF3A03`  | Keywords                                   |

## ReSharper C++ Colors

42 `ReSharper C++ *` classifications are added to the `Roslyn Text Editor MEF Items` category of every `.vstheme`. Mapping:

| C++ token type                         | Color role          | Dark hex    |
|----------------------------------------|---------------------|-------------|
| Keywords (5 variants), This keyword    | Orange              | `#FE8019`   |
| Types (Class/Struct/Union/Enum/…)      | Yellow (`class name`) | `#FABD2F` |
| Namespace / Module                     | Green               | `#B8BB26`   |
| Enum enumerator, parameters, functions | Yellow              | `#FABD2F`   |
| Constant, fields, locals, operators    | Aqua                | `#8EC07C`   |
| Preprocessor macros                    | Blue (`property name`) | `#83A598` |
| Number literals                        | Purple              | `#D3869B`   |
| String / character literals            | Green               | `#B8BB26`   |
| Doxygen comment                        | Gray                | `#928374`   |
| Doxygen command / value                | Blue / Aqua         | `#83A598` / `#8EC07C` |

## Tools

```
tools/
  pkgdef_to_vstheme.py    # One-time converter: binary .pkgdef -> .vstheme XML
  add_resharper_cpp.py    # Injects 42 R# C++ color entries into every .vstheme
```

Run from the repo root:
```powershell
python tools/pkgdef_to_vstheme.py   # regenerate .vstheme from .pkgdef (if needed)
python tools/add_resharper_cpp.py   # add/update R# C++ entries (idempotent)
```

`add_resharper_cpp.py` is idempotent — it skips names already present. To add a new classification, add it to the `CLASSIFICATIONS` list in that script and re-run.

## Test File

`gruvboxvs/testfiles/csharp.cs` is an intentionally varied C# snippet for visual preview. It is not a test. When evaluating color changes, open this file in the VS experimental instance (F5 from VS).

## CI / GitHub Action

`.github/workflows/build-vsix.yaml` triggers on every push to `feat/resharper-cpp-colors`:
1. Appends the GitHub Actions run number to the `Identity Version` (e.g. `1.1.0.42`).
2. Restores NuGet packages, builds the VSIX.
3. Publishes to a rolling `vsix-latest` prerelease on GitHub.

To install the latest build: download `gruvboxvs.vsix` from the release assets, close Visual Studio, and double-click it.

## Deploying / Testing Locally

F5 from Visual Studio launches an experimental VS instance (`/rootsuffix Exp`) with the extension loaded. Alternatively, double-click the built `.vsix` to install it into a full VS instance.

## Versioning

The version is the `Version` attribute in `gruvboxvs/source.extension.vsixmanifest`. The CI appends the run number as a 4th component; the base 3-part version (`1.1.0`) is bumped manually for significant releases.

## Publishing

The extension targets Visual Studio 2022 (`[17.0, 18.0)`) only, 64-bit (`amd64`). Publisher identity is set in `source.extension.vsixmanifest`. To publish to the Marketplace, upload the `.vsix` via the Visual Studio Marketplace management portal.
