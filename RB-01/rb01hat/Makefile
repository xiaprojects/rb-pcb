PY ?= python3
RB_EMS_GO ?= ../../rb-ems-go

.PHONY: check docs pins rbems rbems-rev0 clean

## Validate hardware/*.csv (pin conflicts, reserved GPIOs, I2C clashes, supplies, BOM coverage)
check:
	$(PY) tools/netlist.py check

## Validate, then regenerate docs/generated/* (GPIO map, wiring list, RB-01 system diagram)
docs:
	$(PY) tools/netlist.py gen
	$(PY) tools/rb01_diagram.py

## Cross-check the HAT pin mapping against the rb-ems-go JSON configs
rbems:
	$(PY) tools/netlist.py rbems $(RB_EMS_GO)

## The same for the DIY build, Rev 0. It needs its own ADC config: ADC=path/to/ems-adc.json (docs/07-rb-ems-alignment.md)
rbems-rev0:
	$(PY) tools/netlist.py rbems $(RB_EMS_GO) rev0 $(ADC)

## Print the resolved pin map (same view the bring-up script uses)
pins:
	$(PY) software/bringup/rb01hat_bringup.py pins

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
