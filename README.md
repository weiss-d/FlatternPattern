# FlatternPattern

![CI](https://github.com/weiss-d/FlatternPattern/actions/workflows/ci.yml/badge.svg)
![Coverage](https://raw.githubusercontent.com/weiss-d/FlatternPattern/python-coverage-comment-action-data/badge.svg)

An Inkscape extension that turns a pattern fill (or stroke) into real shapes in one click.
The result looks the same, and plotters, cutters and other editors can use it.

**Contents:** [Why?](#why) · [Install](#install) · [Use](#use) · [Output modes](#output-modes) · [Options](#options) · [Limitations](#known-limitations) · [Development](#development)

## Why?

Inkscape 1.4 has no direct way to flatten a pattern. The usual workarounds:

- **Pattern to Objects** gives one tile. You copy, place and clip the rest by hand.
- **Tiled clones** and the **Tiling path effect** ignore the pattern settings.
  You match the size and angle by eye.
- **Trace Bitmap** gives approximate shapes.

FlatternPattern does it in one step:

- Makes every visible tile, cut to the shape of the object.
- Keeps the exact position, scale and rotation of the pattern.
- Works on fills and strokes.
- Works on all selected objects and groups.
- Gives one filled path for cutters in merged outlines mode. No manual Path > Union.
- Undoes the full change with one Ctrl+Z.



![A rectangle with a pattern fill of gradient spheres, before and after clipped copies](docs/images/before-after_colored_clipping.webp)

*Clipped copies: each tile is a copy that you can edit.*



![A rectangle with a pattern fill of black leaves, before and after merged outlines](docs/images/before-after_bw_merge.webp)

*Merged outlines: one filled path.*

## Install

You need Inkscape 1.4. No other dependencies.

1. Download the zip file from the
[latest release](https://github.com/weiss-d/FlatternPattern/releases/latest).
2. Extract it into your user extensions folder.
3. Restart Inkscape.


| System         | User extensions folder                                                            |
| -------------- | --------------------------------------------------------------------------------- |
| Linux          | `~/.config/inkscape/extensions/`                                                  |
| Linux, Flatpak | `~/.var/app/org.inkscape.Inkscape/config/inkscape/extensions/`                    |
| Windows        | `%APPDATA%\inkscape\extensions\`                                                  |
| macOS          | `~/Library/Application Support/org.inkscape.Inkscape/config/inkscape/extensions/` |


Not sure? Inkscape shows the folder at *Edit > Preferences > System*.

## Use

1. Select objects with a pattern fill or stroke. Groups are fine.
2. Select Extensions > Modify Path > FlatternPattern.
3. Select an output mode, then click Apply.

Each object becomes a group with the id `ID-flat`. The original object stays
in the group, with its pattern paint set to `none`. Ctrl+Z undoes all of it.

## Output modes

**Clipped copies** (default). One copy of the tile content goes in each tile.
A clip in the shape of the object hides the rest. The result is exact and
editable. On screen, you can see thin light lines at the tile edges. To hide
them, select "Overlap clipped copies to hide seams".

**Merged outlines.** All tiles become one filled path, for stencils, plotters
and cutters. This mode runs Inkscape in the background, so it is slower. The
path gets one color and no transparency. The extension tells you when the tile
has more colors or transparency.

Merged outlines fall back to clipped copies, with a message, for pattern
strokes and for tiles with images, text, filters, masks, clips, markers,
gradients or nested patterns.

## Options


| Option                                        | Default        | Function                                                       |
| --------------------------------------------- | -------------- | -------------------------------------------------------------- |
| Output mode                                   | Clipped copies | Clipped copies or merged outlines.                             |
| Also flatten stroke patterns                  | On             | Pattern strokes always get clipped copies.                     |
| Keep a hidden copy of the original            | Off            | Adds a hidden `ID-original` after the group.                   |
| Remove unused pattern definitions             | On             | Removes the defs that nothing uses after the change.           |
| Maximum number of tiles                       | 2000           | Stops with no change when the selection needs more.            |
| Seam overlap (merged outlines)                | 0.01           | Makes each tile larger, in user units, to close gaps.          |
| Overlap clipped copies to hide seams          | Off            | Makes the shapes in each copy larger by the seam bleed.        |
| Seam bleed (px)                               | 0.2            | The distance for the option above.                             |
| Match the Inkscape view, not the SVG standard | Off            | See the first item in [Known limitations](#known-limitations). |


## Known limitations

- Inkscape 1.4 shows some patterns with `objectBoundingBox` units at a
different position than browsers do. The output follows the SVG standard,
so it can move in Inkscape. Select "Match the Inkscape view" to keep the
Inkscape position.
- Clipped copies of a stroke use a mask. Some cutters do not support masks.
- A filter with `primitiveUnits="objectBoundingBox"` on the object can look
different after the change. The extension tells you when this occurs.
- On Windows, merged outlines can show a white window for a moment.

The extension skips these objects, with a message:

- Text. Use Path > Object to Path first.
- Clones. Use Edit > Clone > Unlink Clone first.
- Hatch fills, mesh gradients and non-scaling pattern strokes.
- Broken patterns: a circular `href` chain, a negative size, a missing
reference.

## Reporting issues

Use the [issue tracker](https://github.com/weiss-d/FlatternPattern/issues).
A small SVG file that shows the problem helps a lot.

## Development

To use the development version, copy `flatternpattern.inx` and the top-level
`.py` files into the user extensions folder.

The tools use [uv](https://docs.astral.sh/uv/):

```sh
uv sync                        # install the tools
uv run pre-commit install      # install the Git hooks
uv run pytest                  # run the tests
uv run coverage run -m pytest && uv run coverage report
```

The tests import `inkex` from `/usr/share/inkscape/extensions`. Set
`INKSCAPE_EXTENSIONS_DIR` to use another folder. Render tests need `inkscape`
and `rsvg-convert`, and skip when they are not available.

To release, push a tag `vX.Y.Z` on `main`. The tag must match the version in
`pyproject.toml`, and `CHANGELOG.md` must have a section for it. The release
workflow makes a draft release with the zip file. Read it, then publish it.

[`docs/spike-merged-mode.md`](docs/spike-merged-mode.md) records the test of
the Inkscape actions that merged outlines use.

### How it works

1. [`fp_resolve.py`](fp_resolve.py) follows the `href` chain of the pattern
and collects its attributes and content.
2. [`fp_tiling.py`](fp_tiling.py) calculates the tile size and transform, and
finds the tiles that overlap the object.
3. [`fp_clipped.py`](fp_clipped.py) puts a copy of the content in each tile
and clips it to the object.
4. [`fp_merged.py`](fp_merged.py) runs Inkscape two times. The first run
makes one path per tile. The second run joins the tiles and cuts them to
the object.

### Tested with

Automatic tests on Inkscape 1.4.4 on Linux, Windows and macOS, with the bundled `inkex`. The suite currently has 403 tests. 121 of them render the input and the output to PNG and compare the pixels. CI runs all tests on each push to `main` and each pull request. A pull request merges to `main` only when the lint and the tests pass on Linux, Windows and macOS. The tests must also run every line and every branch of the code. A second workflow runs them with the Inkscape 1.5 nightly build to ensure future compatibility.

I also tested the extension dialog manually on Manjaro Linux, Windows 11 and macOS Sonoma.

## How this was made

I made this extension with AI coding help (Claude Code). I designed it,
reviewed the code and tested it. I maintain it and answer the issues myself.

## License

MIT. See [`LICENSE`](LICENSE).
