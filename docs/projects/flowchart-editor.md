# Flowchart Editor: Drawing Research Workflow Charts in the Browser

![A small example chart drawn in the Flowchart Editor, with the legend it builds from the chart's colours](../assets/images/web/flowchart-editor-screenshot.jpg)

## Overview

The Flowchart Editor is a single-file, browser-based tool for drawing the workflow chart of a research paper. It needs no server, no account and no installation: open the page in Chrome or Edge and start drawing. Your chart stays in the browser, and nothing is uploaded.

I built it because ordinary diagram tools could not put a result picture inside every box of a workflow, keep method numbers aligned across a crowded figure, and export a print-quality picture at the width a journal asks for. It works for any flowchart in which boxes hold pictures or text.

**Try it:** [open the editor in your browser](../assets/tools/flowchart-editor/index.html) (File tab, then "Load a small example")

**Source code:** [github.com/TarunKondraju/flowchart-editor](https://github.com/TarunKondraju/flowchart-editor) (MIT licence)

### Key Features

- **Boxes, pictures and group frames,** resizable from any side or corner. Pictures can be dragged in or loaded from a whole folder.
- **Arrows** that join boxes or whole groups, with straight, elbow or curved routing and any colour, thickness, dash or arrow head.
- **Selecting many things at once:** box and free-hand selection, all arrows leaving or entering a box, and all arrows of the same colour, dash, routing or thickness.
- **Group and ungroup, front and back, copy, cut, paste and duplicate.**
- **Alignment tools:** align edges and centres, equal or exact gaps, rows, columns and grids, and guides that snap while a box is moved.
- **Shapes:** rounded box, ellipse, diamond, hexagon, triangle and polygons drawn by clicking, with transparent fill and no-border options.
- **A legend built from the chart,** listing the frame, box and arrow colours in use.
- **A right-click menu** holding all of these actions, and a gridlines background that can be switched off.
- **Export to PNG and SVG,** and save or load the whole layout as a JSON file.

**Duration:** 2026  
**Role:** Developer  
**Status:** Released (MIT licence)

---

## Methods & Tools

**Processing Steps**

1. Add pictures and text boxes, and place them on the canvas with the alignment tools.
2. Join the boxes with arrows and colour the frames and arrows by what they mean.
3. Build the legend from the chart, then export the picture at print resolution.

**Tools Used**

- `JavaScript` `HTML` `SVG` `Browser local storage`

---

## Outcomes

- **The workflow figure of a research paper:** the editor was used to draw the workflow chart of a paper on a crop disease study, with a result picture in every box.
- **No-install workflow:** a single file that runs offline in any modern browser.

---

## Links

- **Source code (GitHub):** [github.com/TarunKondraju/flowchart-editor](https://github.com/TarunKondraju/flowchart-editor)
- **Live copy:** [open the editor](../assets/tools/flowchart-editor/index.html)
