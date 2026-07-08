# PaperTrail

A small Python CLI that tames a messy **Downloads** folder. It scans your files, sorts them into sensible categories, and shows a dry-run preview before moving anything.

Zero dependencies — just Python 3. Works great on Windows; also runs on macOS and Linux.

## Why PaperTrail?

Downloads folders tend to collect receipts, tax PDFs, installers, and random screenshots until finding anything is a chore. PaperTrail gives you:

- A **safe preview** before any file moves
- **Smart categories** based on filename patterns
- **Undo support** via a move log
- **No extra packages** to install

## Quick start

```bash
# Clone and enter the project
git clone https://github.com/YOUR_USERNAME/papertrail.git
cd papertrail

# Preview how your Downloads would be sorted (safe)
py papertrail.py scan      # Windows
python3 papertrail.py scan # macOS / Linux

# Dry-run the move plan
py papertrail.py tidy

# Actually organize files
py papertrail.py tidy --apply

# Restore recent moves
py papertrail.py undo
```

On first run, PaperTrail scans your user `Downloads` folder and organizes files into `Downloads/_PaperTrail/`.

## Commands

| Command | What it does |
|---------|--------------|
| `scan` | Show a category breakdown and sample moves |
| `tidy` | Dry-run the organization plan (default) |
| `tidy --apply` | Move files into category folders |
| `undo` | Restore the most recent moves from the log |
| `undo --count 5` | Restore only the last 5 moves |

### Options

```bash
py papertrail.py scan --source "D:/Inbox" --dest "D:/Inbox/_PaperTrail"
py papertrail.py tidy --apply --config config.json
```

## Where files go

Everything lands under `_PaperTrail/` inside your destination folder:

| Folder | Matches |
|--------|---------|
| **Receipts** | receipt, invoice, order confirm |
| **Tax** | tax, IRS, TurboTax, return, W-2, 1099 |
| **Legal** | loan, agreement, contract, signed, notice |
| **Images** | jpg, png, gif, webp, heic |
| **Installers** | exe, msi, setup, installer |
| **Documents** | pdf, docx, xlsx, pptx, csv |
| **Other** | everything else |

Edit the `RULES` list in `papertrail.py` to tune categories for your naming habits.

## Config

Copy `config.example.json` to `config.json` and customize paths:

```json
{
  "source": "C:/Users/you/Downloads",
  "dest": "C:/Users/you/Downloads/_PaperTrail"
}
```

If no config is present, PaperTrail defaults to your home `Downloads` folder.

## Safety

- **Dry-run by default** — `tidy` never moves files unless you pass `--apply`
- **Collision-safe** — duplicate names get ` (1)`, ` (2)`, etc.
- **Undo log** — every move is recorded in `_PaperTrail/papertrail-log.jsonl`
- **Non-destructive scan** — `scan` only reads filenames, never moves anything

## Example output

```
  PaperTrail — scan preview
  ========================================
  Source:  C:\Users\you\Downloads
  Target:  C:\Users\you\Downloads\_PaperTrail
  Files:   66

  Documents    39  ##############################
  Tax           9  #########
  Images        7  #######
  Legal         4  ####
  Receipts      2  ##
  Installers    1  #
```

## Requirements

- Python 3.10+ (stdlib only — no pip install needed)

## License

MIT
