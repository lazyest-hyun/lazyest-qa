# Which release contains these files?

[한국어](release-match.ko.md) · [Browser example](../examples/release-match.html) · [Python example](../examples/release_match.py)

Two people send you a file called `official-plugins.json`. Each file is **37,640 bytes**. Did they both send a copy from the same release?

Open [release-match.html](../examples/release-match.html) in this repository, choose **Download raw file**, then open the saved file in a browser. Try these buttons in order. No installer, app or plugin is required.

| Button | Files in the example | What to look for |
| --- | --- | --- |
| Same size | Two manifests and Agents.zip | The manifests have different SHA-256 values. One occurs only in 0.14.1 and the other only in 0.14.0. No version includes both. |
| Shared tools | Agents.zip and Studio.zip | Both files occur unchanged in four versions. |
| Add one clue | The same tools plus Input.zip | This particular copy of Input.zip appears only in 0.15.0. |

## Compare files or a receipt

- **Choose local files** to compare a DMG, ZIP, manifest or checksum file. Choose up to 40 files, 1 byte to 16 MiB each, 64 MiB total. The lookup compares size and SHA-256, even after a rename. It displays the published name and matching versions. The first file in the list is #1. A repeated item refers back to its first occurrence.
- Choose **Open receipt** for the original `lazyest.files.v1` JSON from the [File receipt exercise](file-receipt.md). A receipt lists sizes and SHA-256 values in order for up to 20 files, 16 MiB each and 32 MiB total. This option looks up the records in the receipt. To check if the files in hand match that receipt, use the File receipt exercise.
- Any **Not listed** entry makes the overall answer inconclusive. It may come from another version or have different contents. Even one common candidate cannot tell you whether a release is complete.

The page never unpacks or runs the files. No names or contents are sent. Choose **Clear** to remove the results. Share receipts carefully because their values may identify the files. The exercise cannot establish publisher identity, signatures, notarization, compatibility or safety.

## Use the same table in Python

Run Python 3.9 or later from the repository root. Keep [file_receipt.py](../examples/file_receipt.py) and the HTML page next to the Python example. Python reads only the reference table from the page.

```sh
python3 -I -B examples/release_match.py
python3 -I -B examples/release_match.py -- ./official-plugins.json ./Input.zip
python3 -I -B examples/release_match.py --receipt ./lazyest-receipt.json
```

The first command runs the example. For the others, substitute files in a directory you control. Look at `common` for the shared version numbers and `items` for the individual matches. The status is `one` for one candidate, `several` for more than one, `mixed` when all files match individually but share no version, and `incomplete` when any entry is unknown. Exit code 0 means the lookup finished. Code 2 indicates an input or example file error.

## Reference data

The exercise uses metadata from the [public releases on GitHub](https://github.com/lazyest-hyun/lazyest-apps-releases/releases) observed at 19:31 KST on 29 December 2026. It groups the published name, size and SHA-256 from the [release assets](https://docs.github.com/en/rest/releases/assets) by version.

| Version | Tags recorded | Entries |
| --- | --- | ---: |
| 0.15.0 | v0.15.0 | 29 |
| 0.14.1 | v0.14.1, plugins-0.14.1 | 30 |
| 0.14.0 | v0.14.0, plugins-0.14.0 | 30 |
| 0.13.0 | v0.13.0, plugins-0.13.0 | 30 |

The 119 entries have 64 distinct combinations of size and SHA-256. On 31 December we rechecked all 29 records on the [0.15.0 release page](https://github.com/lazyest-hyun/lazyest-apps-releases/releases/tag/v0.15.0). The other 90 were absent from the attachment lists that day, so they rely on the earlier record alone. This fixed sample cannot tell you the latest version or whether earlier files remain available.

[File receipt exercise](file-receipt.md) · [More QA examples](../README.md)
