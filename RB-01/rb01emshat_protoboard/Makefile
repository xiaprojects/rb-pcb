PY ?= python3
BLENDER ?= blender

.PHONY: check gen model render all

## Verify the layout against ../rb01hat/hardware/netlist.csv (nets, shorts, holes, collisions)
check:
	$(PY) tools/layout.py check
	$(PY) tools/layout.py check --variant nocut
	$(PY) tools/layout.py check --variant nocut2
	$(PY) tools/layout.py check --variant nocut3

## Verify, then rewrite docs/generated/ (layout.json, soldering-map.svg, wiring-list.md)
gen:
	$(PY) tools/layout.py gen
	$(PY) tools/layout.py gen --variant nocut
	$(PY) tools/layout.py gen --variant nocut2
	$(PY) tools/layout.py gen --variant nocut3

## Rebuild the 3D model (model/rb01emshat_protoboard.glb) from docs/generated/layout.json
model: gen
	$(BLENDER) -b --factory-startup -P tools/build3d.py
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --variant nocut
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --variant nocut2
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --variant nocut3

## Rebuild the model and the renders (renders/*.png, then convert to JPG)
render: gen
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --render
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --variant nocut --render
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --variant nocut2 --render
	$(BLENDER) -b --factory-startup -P tools/build3d.py -- --variant nocut3 --render
	$(PY) -c "from PIL import Image; import glob,os; [ (Image.open(f).convert('RGB').save(f[:-4]+'.jpg',quality=86), os.remove(f)) for f in glob.glob('renders/*.png') ]"

all: render
