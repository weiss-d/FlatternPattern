# Change log

This file records the changes in each release of FlatternPattern.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The version numbers follow [Semantic Versioning](https://semver.org/).

## [0.2.0] - 2026-12-05

### Added

- Each option shows a tooltip that tells what it does.

### Changed

- The dialog is smaller. The Help tab gives a short summary and a link to the README.
- Merged outlines: when the pattern has an image, text, a gradient or an effect,
  the message tells what merged outlines need and what the pattern has. It also
  tells you to use clipped copies for such patterns.

## [0.1.2] - 2026-12-05

### Fixed

- A `patternTransform` with a wrong number of arguments, for example `scale()`,
  no longer stops the extension. The extension ignores the value, as the SVG
  standard requires.
- A `transform` with a wrong number of arguments on an element in the pattern
  no longer stops the extension. The copies in the tiles do not get the value.
- Merged outlines: when Inkscape gives empty output or output that is not XML,
  the extension makes clipped copies. Before, it stopped with an error.

## [0.1.1] - 2026-10-22

### Fixed

- Merged outlines: a paint that does not show no longer makes the merged shape larger.
  For example, an invisible stroke on the tile content now gives no extra area.
- Clipped copies: the output has fewer groups. A tile with one content element
  gets no wrapper group that holds only that element.

## [0.1.0] - 2026-10-21

First release.

### Added

- Clipped copies: one copy of the tile content in each tile, with a clip in
  the shape of the object.
- Merged outlines: one filled path for each object, for stencils, plotters
  and cutters.
- Pattern strokes, with a mask in the shape of the stroke.
- An option to overlap clipped copies. The overlap hides thin light seams
  between the tiles.
- Removal of the pattern definitions that nothing uses after the change.

[0.2.0]: https://github.com/weiss-d/FlatternPattern/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/weiss-d/FlatternPattern/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/weiss-d/FlatternPattern/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/weiss-d/FlatternPattern/releases/tag/v0.1.0
