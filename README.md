# easy-calphad

[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/igorjrd/easy-calphad/HEAD?urlpath=voila%2Frender%2Fsrc%2Feasy_calphad%2Fapp.ipynb)

CALPHAD calculations in the browser, with nothing to configure:
[calphad-ipywidget](https://pypi.org/project/calphad-ipywidget/) plus a catalog of open
thermodynamic databases.

## Use

**Online** — click the Binder badge above. The first start takes a few minutes.

**On your computer** — with [uv](https://docs.astral.sh/uv/):

```
uvx easy-calphad
```

| Command | Effect |
| --- | --- |
| `easy-calphad` (or `start`, `run`) | opens the app (Voilà, no code visible) |
| `easy-calphad start my.tdb` | also loads your database (path or URL), and opens it first |
| `easy-calphad lab` | opens JupyterLab with `easy-calphad.ipynb`, to also use Python |
| `easy-calphad start --port 8888 --no-browser` | chooses the port, does not open the browser |

With `uvx`, each command is prefixed: `uvx easy-calphad start my.tdb`. The development
version runs with `uvx --from git+https://github.com/igorjrd/easy-calphad easy-calphad`.

**In a notebook**

```python
from easy_calphad import app

widget = app()  # or app("my.tdb")
widget
```

The returned object is a `CalphadWidget`; see calphad-ipywidget for its Python API.

## Status line

Above the app, a line shows whether the kernel (which does the calculations) answers, and
the CPU and memory in use: those of the session on Binder, of the computer when local. It
stops asking while the tab is hidden or after 5 minutes without use, so that a forgotten
tab does not keep a Binder session alive.

## Databases

| Database | Alloys |
| --- | --- |
| MatCalc `mc_fe` 2.062 | steels and other Fe-based alloys |
| MatCalc `mc_al` 2.037 | aluminium alloys |
| MatCalc `mc_ni` 2.036 | nickel superalloys |

They are the [MatCalc open databases](https://www.matcalc.at/index.php/databases/open-databases)
(TU Wien), under the Open Database License, adapted so that pycalphad reads them. See
[NOTICE.md](src/easy_calphad/databases/NOTICE.md) for the license and the changes.

### Reading the results

- Compositions are in the unit selected in the widget; check it before comparing.
- `BCC_B2` is an order-disorder model: when disordered it is the same as `BCC_A2`, and
  either name may show up (for example for delta ferrite).
- All phases of a database start selected, including metastable ones and `GRAPHITE`.
  Untick `GRAPHITE` to get the metastable Fe-cementite equilibrium of steels.
- These are free databases for study and first estimates. Check important results
  against experiments or an assessed commercial database.

## Development

```
uv run pytest
uv run easy-calphad
uv run python scripts/update_databases.py   # downloads and adapts the databases again
```

To add a database, put the file in `src/easy_calphad/databases/` (or use a URL) and add
an entry to `catalog.json`. Only add files whose license allows redistribution.

## Acknowledgements

This app is only possible thanks to the work of others:

- [pycalphad](https://github.com/pycalphad/pycalphad), which does the thermodynamic
  calculations (Otis, R. & Liu, Z.-K., 2017,
  [doi:10.5334/jors.140](https://doi.org/10.5334/jors.140));
- [pycalphad/scheil](https://github.com/pycalphad/scheil), which does the Scheil
  solidification simulations;
- [MatCalc](https://www.matcalc.at/) and the authors of its databases at TU Wien, for
  making [thermodynamic databases openly available](https://www.matcalc.at/index.php/databases/open-databases)
  for use and distribution.

## License

The code is under the [MIT License](LICENSE). The bundled databases are **not**: they
remain under the Open Database License, as described in
[NOTICE.md](src/easy_calphad/databases/NOTICE.md).
