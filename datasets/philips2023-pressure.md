---
doi: 10.5072/zenodo.667232
title: "Pressure sensing with a two-sphere MMR and a reference sensor (Philips, Gleich et al. 2023)"
purpose: [sensing]
sensors: [mmr]
setup: "Philips 4 × 4 array of flat spiral coils (15 turns, 140 mm pitch) that transmit and receive"
contact: "OpenMMR (conversion), https://github.com/OpenMMR/MMRData/issues; data: Philips Research (Gleich et al.)"
derivedFrom: 10.5281/zenodo.7664908
related: [10.5281/zenodo.8009951]
files: [pressure.mmr, pressure.processings.h5]
---
A sealed pressure sensor with two oscillating spheres (1.8 mm long, about 70 mm above the array); pressure changed by hand with a syringe, measured also by a commercial sensor (auxiliary channel referencePressure). The sensor's line at 3.85 to 3.98 kHz follows the pressure (paper: 0.34 Hz/mbar). 500 frames; the authors' frequency procedure finds this line in only part of the frames.

Converted from the authors' public data (CC BY-NC 4.0): see `PROVENANCE.md` in the record for what was taken over, added and changed, and what is not known (among others the scale of the samples and the frame times).
