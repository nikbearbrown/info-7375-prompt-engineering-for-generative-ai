# Label split

**Date:** Dec 17, 2026

## Input

- Made by `tools/split_labels.py` from the frozen `LABELS.csv`
- `LABELS.csv` SHA-256: `4699e2e441698176b0cefd8fd18c045f82bb58bbc718437f9526fe566b91be6c`

## Outputs

| File | Rows | SHA-256 |
|---|---:|---|
| `labels_dev.csv` | 20 | `ab5da53f4b92299bc849697776c0785c652b3c14b9317789d1b36279fe3f466f` |
| `labels_heldout.csv` | 40 | `43f6a7867aeb5ee7699f4a6d3198c98b1cbed5ab528d80014827e4a1a5e51a48` |

- Both files are stored outside the repository in my notes folder.
- The held-out file is not read until the one held-out run.
