# Offline GEFS replay

Use CPython 3.12 with venv and pip on x86-64 or ARM64 Linux with glibc 2.24 or newer. Extract the ZIP, enter the extracted `recastcrps-gefs` directory and run:

```sh
python3.12 -m venv env
env/bin/python -m pip --isolated install --no-cache-dir --disable-pip-version-check --no-index --only-binary=:all: --find-links=wheels --require-hashes -r requirements.txt
env/bin/python replay/partial_cycles.py
```

The replay checks 353 historical GEFS cycles for hurricanes Lee, Milton and Beryl. For each verifying time it replaces revised winds, clears missing members and compares empirical CRPS against the direct pairwise calculation. A successful run reports 132, 63 and 158 cycles respectively. Across the 24 incomplete cycles, it checks 672 active withdrawals and 72 absent member slots.

The ZIP contains the two public 0.1.0 Linux wheels and the six NOAA-derived complete and partial forecast tables. pip selects the compatible wheel and verifies its digest. The fixtures and replay code come from the [pinned project source](https://github.com/pgg898200-ship-it/streamsieve/tree/c2fe78046ed66d70b3e3091e872195c207f86f74/integrations/recastcrps/replay). The source documents the National Hurricane Center ATCF decks, member selection, timing assumptions and data attribution. The included MIT license covers the project code.

To rebuild the ZIP in a Git checkout containing the three revisions listed in `offline/build.py`, run `python3.12 offline/build.py` from the RecastCRPS source directory. A shallow checkout may need to fetch those revisions first.
