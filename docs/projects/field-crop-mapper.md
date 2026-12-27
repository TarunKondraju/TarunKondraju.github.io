# Field Crop Mapper: Crop Identification and Area from Drone RGB Images

![Field Crop Mapper with a made-up demonstration field](../assets/images/web/field-crop-mapper-screenshot.jpg)

*The application on a synthetic demonstration image.*

## Overview

Field Crop Mapper is an open-source Python application that runs on your own computer and in the browser. It opens drone RGB orthomosaics, lets you mark which crop grows where, trains a semantic segmentation model on those marks and reports crop and area for each field.

**Source code:** [github.com/TarunKondraju/field-crop-mapper](https://github.com/TarunKondraju/field-crop-mapper) (AGPL-3.0)

### Key Features

- **All flights in one list,** dated and placed from the drone photos' metadata.
- **Field and plot drawing** with polygons, rectangles and row-column splitting, with shapefile import and export.
- **One-click crop labels,** including any crop typed by the user.
- **Labels carried between flights** of the same field and season, to be checked by the user.
- **Model training and testing** on the user's own labels, with seasons held out for testing.
- **Data stay on your computer.**

**Role:** Developer  
**Status:** First release (version 0.1.0)

---

## Methods & Tools

**Processing Steps**

1. Point the application at a folder of orthomosaics.
2. Mark fields and their crops.
3. Build training tiles and train the model.
4. Test on held-out seasons, then estimate crop area on new images.

**Tools Used**

- `Python` `Flask` `OpenCV` `rasterio` `GeoPandas` `Ultralytics YOLO26` `JavaScript`

---

## Links

- **Source code (GitHub):** [github.com/TarunKondraju/field-crop-mapper](https://github.com/TarunKondraju/field-crop-mapper)
