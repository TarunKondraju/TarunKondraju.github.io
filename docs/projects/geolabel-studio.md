# GeoLabel Studio: Browser-Based Image Labelling for Remote Sensing

![GeoLabel Studio grading buildings from before and after satellite images, Lhende glacial lake outburst flood, Nepal](../assets/images/web/geolabel-screenshot-item.jpg)

## Overview

GeoLabel Studio is a single-file, browser-based labelling tool for remote-sensing and other image interpretation. It needs no server, no account and no installation: open `index.html` in a browser and start labelling. I built it to produce reference labels for flood-damage mapping from before and after satellite imagery, and it works for any task that compares several images of the same place.

The screen above shows the item mode on real data: the 2021 and 2026 images of one building from the Lhende glacial lake outburst flood, with the building graded as no damage, damaged, destroyed or cannot assess. Zooming or panning one panel moves all of them together, so the same spot stays aligned in every image. The class list is on the right, and the item list with search and filters is on the left. Progress counts update as each item is graded, and the labels are saved automatically in the browser.

**Source code:** [github.com/TarunKondraju/Geolabel_studio](https://github.com/TarunKondraju/Geolabel_studio) (MIT licence)

### Key Features

- **Any number of synchronised panels** per item, with wheel zoom and Space-drag pan moving together.
- **Three labelling modes:** *Item* (grade a whole item with one keystroke), *Objects* (drag a box to grade every pre-located object, such as building centres, inside it) and *Boxes* (draw bounding boxes in the active class).
- **One JSON manifest per project:** classes, colours, keys, items, image paths, optional object positions and pre-labels.
- **Autosave, undo, notes, filters and search**, with export and import of CSV and JSON.
- **Data stay on your computer.**

![GeoLabel Studio object mode with Sentinel-2 before, Sentinel-2 after and PlanetScope panels](../assets/images/web/geolabel-screenshot-objects.jpg)

*Object mode with three synchronised panels (Sentinel-2 before, Sentinel-2 after and PlanetScope) for Event C. Each dot is a pre-located building; dragging a box grades every building inside it.*

**Study Area:** Himalayan glacier and rock-ice flood cascades, Nepal (2025 to 2026)  
**Duration:** 2026  
**Role:** Developer  
**Status:** Released (MIT licence)

---

## Methods & Tools

**Data Sources**

- Before and after satellite imagery and radar panels for each site.
- Optional object positions (for example building centres) and pre-labels.

**Processing Steps**

1. Load a project manifest and its images in the browser.
2. Review the synchronised panels and grade items, objects or boxes.
3. Export the reference labels as CSV or JSON for model training and accuracy assessment.

**Tools Used**

- `JavaScript` `HTML` `Browser local storage`

---

## Outcomes

- **Reference labels for building-damage mapping:** the tool was used to produce the labels and derived tables published as an open dataset for three Himalayan glacier and rock-ice flood cascades in Nepal (see the dataset link below).
- **No-install workflow:** a single file that runs offline in any modern browser, so field and desk teams can label without setting up software.

---

## Links

- **Source code (GitHub):** [github.com/TarunKondraju/Geolabel_studio](https://github.com/TarunKondraju/Geolabel_studio)
- **Software archive (Zenodo):** [10.5281/zenodo.24737361](https://doi.org/10.5281/zenodo.24737361)
- **Open dataset made with it (Zenodo):** [Reference labels and derived tables for building-damage mapping of three Himalayan glacier and rock-ice flood cascades, Nepal, 2025 to 2026, 10.5281/zenodo.24737499](https://doi.org/10.5281/zenodo.24737499)
