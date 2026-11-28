# GENESIS — Auditing identifiability in embryo development and transfer research

## Reporting an embryo cohort

Start with the [one-page quick-start](templates/QUICKSTART_FOR_EMBRYO_RESEARCHERS.pdf). Choose the scenario that describes how your records are linked. Enter your observations in a copy of the [blank Excel workbook](templates/GENESIS_Embryo_Reporting_Templates_Blank.xlsx) or one of the four operator CSVs in [templates](templates/). The [field dictionary](templates/Template_Field_Dictionary.csv) defines the units, count constraints and missing-value conventions.

[S2 Text](S2_Text_QuickStart_and_Reporting_Templates.pdf) shows how to preserve two published training splits with the same denominator. The [filled example](templates/EXAMPLE_PMC13065755_C01_Filled.csv) links eight stratum rows and one bilateral source comparison to their audit evidence. The table decomposition is conditional on the source-table split. The comparison remains open for human review.

## Paper and evidence

The public code repository is [GENESIS on GitHub](https://github.com/huailizhu854-spec/GENESIS-embryo-identifiability). The permanent archive for release v1.0.0 is [Zenodo DOI 10.5281/zenodo.24590881](https://doi.org/10.5281/zenodo.24590881).

Read the [manuscript](GENESIS_Manuscript_Round7_Patched.pdf) and [S1 mathematical specification](S1_Text.pdf). The 53 study audit JSONs are under [audits](audits/), and the M1–M7 registry, checklists and numerical provenance are under [Data](Data/). The [adjudication workbench](adjudication/adjudication_workbench.csv) preserves the 33 unresolved comparisons in 24 studies. The [prospective coding forms](human_blind_coding/) contain empty rating and signature fields. No empirical inter-rater coefficient is available.

## Offline verification

Use Python 3.12. Install the distributions in `requirements.lock` in a private environment, or use a previously prepared offline wheel directory with `python -m pip install --no-index --find-links WHEELS -r requirements.lock`, substituting the directory containing the wheels for WHEELS. Run the following in the repository root with UTF-8 enabled. These two commands read the release and verify the project artifacts without publisher files.

```sh
python -B -X utf8 scripts/reproduce_reporting_release.py
python -B -X utf8 scripts/check_public_hygiene.py --root .
```

The first command checks the file manifest and schema, regenerates the four blank CSVs, dictionary and Excel workbook byte for byte, and reconstructs the worked example and both guides from audit records, the workbench, exact solver results and a published-workbook aggregate receipt. The receipt records an input SHA-256 and aggregate counts. Replaying individual source rows requires the original files.

## Repeating the full-source verification

Use a separate local copy of this repository. The manifests identify 197 source objects by SHA-256 and size. If you already hold them, place them at the recorded relative locations in that copy. Otherwise inspect the acquisition plan and use the official-source recovery script separately while connected. It verifies identity before accepting any object. Publisher files stay in the private copy.

```sh
python -B -X utf8 scripts/fetch_public_sources.py --plan
python -B -X utf8 scripts/fetch_public_sources.py
```

After local restoration, the following offline command checks all source hashes, runs the complete numerical/source test suite, replays both source readers, recomputes solver results and rebuilds the manuscript and S1 Markdown in a temporary analysis copy. It compares those outputs with this release and rereads the case workbook. Canonical office documents and PDFs are retained by SHA-256. Generating new layout files additionally requires compatible Pandoc, LibreOffice and fonts. Document rendering may differ between platforms.

```sh
python -B -X utf8 scripts/reproduce_reporting_release.py --full
```

See [third-party data policy](THIRD_PARTY_DATA_POLICY.md) for source recovery and reuse, and [CITATION.cff](CITATION.cff) for authorship. `release_files_sha256.csv` covers the distributed files except the manifest itself. Keep the included .gitattributes file when importing this tree into Git so every platform preserves the recorded bytes.
