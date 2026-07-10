# MarineVision ML Tooling

This directory contains dataset configuration, training scripts, and export utilities for training and deploying YOLO-based defect detectors.

## Dataset Collection & Labeling

### Labeling Workflow

**Option 1: CVAT (Computer Vision Annotation Tool)**
- Web-based annotation platform; supports image and video annotation
- Install locally or use hosted version at cvat.org
- Create a new task, upload images/video frames
- Use bounding box tool to annotate defects
- Ensure class names match the canonical 8 classes (see below)
- Export in YOLO format: generates `images/` and `labels/` directories

**Option 2: Roboflow**
- Cloud platform for dataset management and versioning
- Upload raw images, create project
- Annotate in web UI or bulk-import from CVAT
- Auto-generate YOLO-format dataset splits (train/val/test)
- Built-in augmentation: rotation, blur, brightness, flips
- Export as YOLO v8 format

**Option 3: Manual annotation (labelImg)**
- Lightweight desktop tool: `pip install labelImg`
- Quick for small datasets (~100 images)
- Less scalable than CVAT/Roboflow for production workflows

### Class Definitions

Canonical order (matches `dataset.yaml` index):
0. **corrosion** — rust, oxidation, discoloration on metallic surfaces
1. **crack** — linear fractures, stress fractures, cracks in welds
2. **leak** — fluid seepage, water/oil stains, dripping
3. **missing_bolt** — absent fasteners, empty holes, stripped threads
4. **damaged_component** — bent, broken, deformed parts (pumps, panels, fittings)
5. **cable_disorder** — tangled, loose, frayed, exposed wiring
6. **safety_hazard** — obstructions, sharp edges, unsafe conditions
7. **surface_wear** — scratches, abrasion, polish loss, minor surface damage

## YOLO Directory Layout

After labeling and export, organize your dataset as:

```
data/
├── images/
│   ├── train/
│   │   ├── image_001.jpg
│   │   └── ...
│   ├── val/
│   │   ├── image_100.jpg
│   │   └── ...
│   └── test/
│       └── ...
└── labels/
    ├── train/
    │   ├── image_001.txt
    │   └── ...
    ├── val/
    │   ├── image_100.txt
    │   └── ...
    └── test/
        └── ...
```

Each `.txt` file contains one line per bounding box:
```
<class_id> <x_center> <y_center> <width> <height>
```
All coordinates normalized to [0, 1].

## Training

### Quick Start

```bash
cd ml

# Train from scratch (YOLOv8 Nano)
python training/train.py \
  --data path/to/dataset/dataset.yaml \
  --model yolov8n.pt \
  --epochs 100 \
  --batch 16 \
  --imgsz 640 \
  --device 0 \
  --out weights/marinevision.pt

# Fine-tune a pre-trained model
python training/train.py \
  --data path/to/dataset/dataset.yaml \
  --model yolov8m.pt \
  --epochs 50 \
  --batch 8 \
  --device 0 \
  --out weights/marinevision.pt
```

### Arguments

- `--data`: Path to YOLO dataset.yaml (required)
- `--model`: Pre-trained model name (yolov8n/s/m/l/x.pt) or path. Default: yolov8n.pt
- `--epochs`: Training epochs. Default: 100
- `--imgsz`: Image size (height and width). Default: 640
- `--batch`: Batch size. Default: 16
- `--device`: GPU device ID (0, 1, etc.) or 'cpu'. Default: 0
- `--out`: Output path for best weights. Default: ml/weights/marinevision.pt

### Model Selection

- **yolov8n** (Nano): Smallest, fastest (mobile/edge devices)
- **yolov8s** (Small): Good balance of speed/accuracy
- **yolov8m** (Medium): Better accuracy, slower inference
- **yolov8l** (Large): High accuracy, requires GPU
- **yolov8x** (Extra Large): Best accuracy, high compute

For shipyard deployment on Jetson/edge: start with nano or small.

### Monitoring

Training logs and metrics saved to `runs/detect/train*/`. View in TensorBoard:
```bash
tensorboard --logdir=runs/detect/
```

## Validation

```bash
python training/validate.py --data path/to/dataset/dataset.yaml --weights weights/marinevision.pt
```

Prints per-class mAP (mean Average Precision) table for all 8 defect classes.

## Exporting for Edge Deployment

### ONNX Format (TensorRT, NCNN, CoreML)

```bash
# Standard ONNX
python export/export_edge.py \
  --weights weights/marinevision.pt \
  --out weights/marinevision.onnx

# Half-precision (float16, smaller model)
python export/export_edge.py \
  --weights weights/marinevision.pt \
  --half \
  --out weights/marinevision_fp16.onnx
```

The script prints platform-specific deployment notes.

### NVIDIA Jetson (TensorRT)

After ONNX export:
```bash
# On Jetson device
trtexec --onnx=weights/marinevision.onnx --saveEngine=weights/marinevision.trt
```

Then configure backend:
```bash
export MARINEVISION_DETECTOR_BACKEND=yolo
export MARINEVISION_YOLO_WEIGHTS_PATH=/path/to/weights/marinevision.trt
```

### Raspberry Pi (NCNN)

After ONNX export:
```bash
# Use onnx2ncnn converter (requires onnx-simplifier + ncnn toolchain)
onnx2ncnn weights/marinevision.onnx weights/marinevision.param weights/marinevision.bin
```

Configure backend:
```bash
export MARINEVISION_DETECTOR_BACKEND=yolo
export MARINEVISION_YOLO_WEIGHTS_PATH=/path/to/weights/marinevision.param
```

## Wiring Trained Weights into Backend

Once trained and exported, integrate into the MarineVision backend:

1. Copy weights to `ml/weights/`:
   ```bash
   cp /path/to/trained/best.pt ml/weights/marinevision.pt
   ```

2. Set environment variables:
   ```bash
   export MARINEVISION_DETECTOR_BACKEND=yolo
   export MARINEVISION_YOLO_WEIGHTS_PATH=/absolute/path/to/ml/weights/marinevision.pt
   ```

3. Start the backend:
   ```bash
   cd backend
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. Verify via health endpoint:
   ```bash
   curl http://localhost:8000/healthz
   # Response includes: "backend": "yolo"
   ```

## Dataset Versioning

Use Roboflow or DVC (Data Version Control) for dataset versioning:

```bash
# With DVC
dvc add data/
git add data/.gitignore data.dvc
git commit -m "Dataset v2: added 200 leak images"
```

## Troubleshooting

- **No detections in backend**: Verify model weights file exists and backend can load it. Check `docker logs` for `VisionError`.
- **High false positives**: Retrain with harder negatives (clean ship surfaces). Increase confidence threshold in backend settings.
- **Slow inference**: Use smaller model (nano/small) or export with `--half` for 2x speedup.
- **GPU memory error during training**: Reduce `--batch` size or use `--imgsz 416`.

## References

- YOLOv8 Docs: https://docs.ultralytics.com
- CVAT: https://www.cvat.ai/
- Roboflow: https://roboflow.com/
- NVIDIA TensorRT: https://developer.nvidia.com/tensorrt
- NCNN: https://github.com/Tencent/ncnn
