# Three files, the right sizes, the wrong delivery

[한국어 안내](file-receipt.ko.md) · [Browser version](../examples/file-receipt.html) · [Python version](../examples/file_receipt.py)

You sent a statement, a dispatch note and a short text file. Three files arrived, totaling exactly 1,235 bytes. Even the individual sizes agree. How many of the original files made it through?

**On GitHub, open [file-receipt.html](../examples/file-receipt.html) and choose Download raw file near the top right.** Open the saved HTML in a recent desktop browser and select **Try the mix-up**. The practice files are built in. Get the tool directly from this repository. Avoid opening HTML attachments from unknown sources.

## Only one file matches

| Size on both sides | Original → received | What the check exposes |
| ---: | --- | --- |
| 83 B | `statement.csv` → `statement.csv` | First difference at byte 43. Both totals are 95,000 KRW, but [four orders differ](order-check.md). |
| 1,138 B | `note.pdf` → `note.pdf` | First difference at byte 712. Only the received file has a fictional training token under the black rectangle. |
| 14 B | `readme.txt` → `copy.txt` | A new name for identical content. |

![Common appearance of the two fictional PDF dispatch notes, each with a black rectangle and a total of 95,000 KRW.](file-receipt-note.png)

The example deliberately places text under the box in one copy. Both sample PDFs look alike when rendered. Select **Try corrected copies** to see all three names and contents match. The tool compares your files without extracting text or certifying redaction.

## Use your own files

**Both sets are on one device.** Select **Compare**, choose the originals and received copies separately, then select **Compare files**. The tool pairs identical names and bytes first, followed by identical bytes under other names. It flags remaining same-name differences. Positions start at 1. Check that renamed files still serve the right purpose, especially if two names were swapped.

**The sets are on different devices.**

1. The sender selects **Send** and chooses only the final files. Select **Build receipt**, review the order and file names, then **Save receipt only**. The page sends nothing.
2. Use a separate trusted channel to give the recipient the receipt. Explain what each number represents if needed.
3. The recipient gets the tool directly from this repository and chooses **Receive**. Select the JSON separately from the received files. Leave the receipt out of the second selection.
4. Select **Check receipt**. Resolve missing numbers or extra files with the sender. When replacing a file, reselect the entire set, including unchanged copies.

Two identical originals need two received copies. Reordering or renaming is fine for a receipt check. An additional file counts as extra even if every receipt entry has a match. The tool cannot infer which unmatched file was meant for a missing slot.

You can give the recipient [this guide](https://github.com/lazyest-hyun/lazyest-qa/blob/main/docs/file-receipt.md). The link contains no file information.

## Use the same receipt from a terminal

Python 3.9 or later and its standard library are enough. Run these commands from the repository root. Paths you type may remain in your shell history.

```sh
python3 examples/file_receipt.py make -o handoff.json README.md README.ko.md
python3 examples/file_receipt.py check handoff.json README.ko.md README.md
python3 examples/file_receipt.py check handoff.json README.md README.md
```

The second command passes with reversed order. The last exits with code 1 because the second slot is missing and an extra copy of the first file was supplied. Each `pairs` entry lists the receipt slot and the corresponding input position. `missing` lists empty slots, and `extra` lists unmatched input positions. An error exits with 2 and success with 0. The `make` command creates a new file. Choose another name if the output already exists.

## Before you share

- Select 1 to 20 nonempty regular files per set, at most 16 MiB each and 32 MiB in total. Keep them on your device and unchanged during the check. The Python example rejects file symlinks.
- A receipt is at most 4 KiB. It contains the format name `lazyest.files.v1` and an ordered list of byte sizes and SHA-256 values. Reformatting or changing line endings can invalidate it.
- File names, paths and contents are omitted. Anyone with a matching file can still recognize it. Keep real receipts out of public posts and issues.
- A replacement receipt could match replacement files. Check sender identity, safety and correctness separately. If SHA-256 is unavailable in your browser, use direct comparison or the Python example.
- **Clear** and switching modes remove selections and results on this page. Downloaded files remain on disk.
