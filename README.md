# MMRData

A curated catalogue of open data sets of wireless magnetic sensors (magneto-mechanical resonators, LC sensors,
magnetoelastic strips) in the [MMR Data Format](https://github.com/OpenMMR/MMRDataFormat).
Site: https://openmmr.github.io/MMRData/

**Status: preview.** The MMR Data Format is a draft (0.3). Until its release the catalogue lists test records in
the Zenodo sandbox, marked as tests.

## How it works

- The data stay on **Zenodo**: files, DOIs, versions, licences. The catalogue holds one entry per data set,
  `datasets/<slug>.md`: a few fields (DOI, title, purpose, sensors, setup, contact) and a description.
- New data sets come as **pull requests** adding an entry; the members of the OpenMMR organisation review and
  merge them. How to contribute: [contribute](https://openmmr.github.io/MMRData/contribute) on the site.
- A **check** (`scripts/check.py`) fetches each record from Zenodo, checks access and licence (CC BY 4.0, CC0,
  CC BY-NC 4.0), downloads the files in the format up to a size limit, validates them and writes what it found
  to `generated/`, with preview pictures drawn from the files (`scripts/previews.py`: the setup from above
  with sensors and tracks, the received spectrum, what was sensed over time) and what the data set contains
  (tracking, sensing). It runs on every pull request (with a comment) and nightly for all entries.
- The **site** (`docs/`, VitePress) is built from the entries and the check results and deployed to GitHub
  Pages.

Data in another format enter as a derived Zenodo record in the MMR Data Format that names the original as its
source.

## Local

```sh
pip install -r scripts/requirements.txt
python scripts/check.py                  # all entries; or give entries as arguments
cd docs && npm install && npm run dev
```

## Licence

Catalogue text under CC BY 4.0 ([LICENSE-CC-BY-4.0.md](LICENSE-CC-BY-4.0.md)), scripts and site code under MIT
([LICENSE](LICENSE)). Each data set is under the licence of its Zenodo record.
