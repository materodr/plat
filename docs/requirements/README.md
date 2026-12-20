# Requirements Format

Every requirement in this folder follows the format below.

The process from a feature or fix issue to its merge into `develop`, and the release steps, is drawn in [docs/process/feature_fix_flow.md](../process/feature_fix_flow.md), with the process requirements that state each step.

## Requirement IDs

An ID is a prefix, a hyphen and a 5-digit integer padded with zeros: `<PREFIX>-<NNNNN>`.

| Prefix | Meaning | File |
|---|---|---|
| `COR` | Code and organization requirement | [code_and_organization.md](code_and_organization.md) |
| `HLPR` | High-level process requirement: what the process of collaboration guarantees | [high_level_process_requirements.md](high_level_process_requirements.md) |
| `LLPR` | Low-level process requirement: how the process works | [low_level_process_requirements.md](low_level_process_requirements.md) |
| `HLFR` | High-level functional requirement | [high_level_functional_requirements.md](high_level_functional_requirements.md) |
| `LLFR` | Low-level functional requirement | [low_level_functional_requirements.md](low_level_functional_requirements.md) |

- Numbers are plain integers counted from 1 (`00001`, `00002`, ...). Each prefix has its own count.
- Five digits give room for 10000 requirements per prefix and beyond (up to `99999`).
- No sub-numbering (no `1.2`). An LLFR is linked to its HLFR, and an LLPR to its HLPR, with a `Parent:` line, not through its number.
- An ID is never reused or renumbered. New requirements continue from the next number, even after a deletion. The only exceptions are the three renumberings of 2026-12-19 (issues #6, #8 and #10), which removed the deleted requirements and numbered the others, at last in the order of their files, the split of the PCR requirements into HLPRs and LLPRs on 2026-12-20 (issue #20), which numbered them anew, and the merge of the LLPRs on 2026-12-20 (issue #24), which removed the merged and deleted ones and numbered the others in the order of their file; [renumbering_2026-12-19.md](renumbering_2026-12-19.md) maps each old ID to its new one.
- A deleted requirement keeps its ID in the file, and its title and text are replaced by `DELETED` (LLPR-00055).
- Regular expression for a valid ID: `^(COR|HLPR|LLPR|HLFR|LLFR)-\d{5}$`

## Requirement entry

Each requirement is a level 3 heading (`###`) with the ID and a short title, followed by the requirement statement. In the two functional requirement files, the requirements are grouped by part of the interface under level 2 headings (`##`), and in the LLPR file by their parent HLPR:

```markdown
### COR-00001 Programming language
The code must be written in Python.
```

A requirement may end with an optional `Note:` line that adds guidance without adding a new requirement:

```markdown
### COR-00022 Version file
The version number of the app must be read from the file `src/version_counter`, which holds only that number.

Note: The file starts at `1.0`. Each pull request into `develop` raises the number by 0.001 (LLPR-00049).
```

A deleted requirement:

```markdown
### LLPR-00150 DELETED
DELETED
```

An LLFR also names its parent HLFR, and an LLPR its parent HLPR, in italics, after the statement and its note. An LLFR with several parents lists them separated by commas (`*Parent: HLFR-00001, HLFR-00002*`):

```markdown
### LLFR-00001 <short title>
<statement>

*Parent: HLFR-00001*
```
