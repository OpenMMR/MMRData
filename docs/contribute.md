# Contribute a data set

::: warning Preview
The MMR Data Format is a draft (0.3). Until its release, entries point to test records in the
[Zenodo sandbox](https://sandbox.zenodo.org) and are marked as tests.
:::

## 1 Deposit the data on Zenodo

- Files in the [MMR Data Format](https://openmmr.github.io/MMRDataFormat/) (`.mmr` for measurements, results and
  coil systems), checked with `mmrdataformat validate`.
- Open access under **CC BY 4.0**, **CC0** or **CC BY-NC 4.0**.
- The format version in the description.
- Data published in another format: convert them, and deposit the converted files as a record of their own that
  names the original as its source (related identifier "is derived from"), credits its creators and keeps its
  licence. Describe in the record how the files were derived (a `PROVENANCE.md`: source, what was taken over,
  what was added and from where, what is unknown); the converter itself is welcome but not required.

## 2 Add an entry

Open a pull request that adds `datasets/<slug>.md`, starting from
[`datasets/_template.md`](https://github.com/OpenMMR/MMRData/blob/main/datasets/_template.md):

```yaml
---
doi: 10.5281/zenodo.1234567       # the concept DOI: it always resolves to the newest version
title: Torsional MMR tracked above a 2 × 2 coil array
purpose: [benchmark]               # optional: calibration, characterisation, simulation, benchmark, test
sensors: [mmr]                     # sensor profiles in the files: mmr, lc, magnetoelastic
group: Institute of Medical Engineering, Lübeck   # who measured
system: IMTE2 bench                # optional: the system, if the files do not name it
setup: 2 × 2 planar array, 25 mm square coils
contact: name, e-mail
derivedFrom: 10.5281/zenodo.7654321   # only for converted data: the original
files: [run1.mmr, run1.results.mmr]  # only if the record holds several data sets: this entry's files
related: [10.1234/paper]           # papers that use the data
---
What was measured, why, under which conditions, what is known about the sensors, known problems.
```

No Git? Use the issue form [Suggest a data set](https://github.com/OpenMMR/MMRData/issues/new/choose); a curator
opens the pull request.

## 3 The check

On the pull request a check fetches the record from Zenodo, checks access and licence, downloads the files in the
format (up to 1 GB) and validates them. It reports format versions, sensors and profiles, frames and sampling
rates, whether the data hold tracking (a sensor track) or sensing (measurands, or mode frequencies in frames meant
for sensing), and whether the sensors named in the entry match the files. Tracking and sensing are therefore not
named as purpose; `purpose` is only for what the files do not show.

## 4 Review

A curator (a member of the OpenMMR organisation, not the contributor) reviews what the check cannot: description,
contact, and that the data hold no personal data and nothing that may not be shared. After merging, the
site is rebuilt. A nightly run fetches the Zenodo metadata again, so new versions show up.
