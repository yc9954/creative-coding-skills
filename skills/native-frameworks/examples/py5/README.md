# py5 example

`flow_field.py`: module-mode py5 sketch. numpy builds the paper wash and hands it to py5 with
`create_image_from_numpy`; Processing's `noise()` steers about 900 ink lines. Seeded, so the same
`--seed` gives the same pixels.

```bash
python -m venv ~/.cache/cc-py5-venv
~/.cache/cc-py5-venv/bin/pip install py5 numpy pillow     # needs Java 17+ (21 preferred)
xvfb-run -a ~/.cache/cc-py5-venv/bin/python flow_field.py out.png --seed 7   # drop xvfb-run on a desktop
```

`scripts/check_examples.sh` finds py5 in `$PY5_PYTHON`, `~/.cache/cc-py5-venv` or `python3`,
and prints SKIPPED when none of them can import it.
