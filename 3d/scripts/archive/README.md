# Archived scripts

Superseded by the current pipeline; kept for reference only (archived 2026-11-08).

| Script | What it was | Replaced by |
|---|---|---|
| `setup_lower_body.py`, `params_answers.py`, `params_from_firmware.py` | first Params spreadsheet setup | parameters in `parts/*.py` |
| `study_original.py`, `layout_study.py` | analysis of the original STLs | `docs/original/` |
| `layout_v2.py` … `layout_v4.py`, `place_drive.py`, `add_battery_switch.py` | early layout iterations | `layout_v6.py` + `place_lower_body.py` |
| `open_and_plates.py` | opened side plates in the GUI | `place_lower_body.py` |
| `print_plate_wheels.py` | wheel-only plate builder | `print_plate.py` |
| `check_stack.py` | mesh stack-up check (too heavy, froze the GUI) | `docs/stackup.md` + clash check in `place_lower_body.py` |
