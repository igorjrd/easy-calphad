# Bundled databases

`mc_fe_v2062.tdb`, `mc_al_v2037.tdb` and `mc_ni_v2036.tdb` are adapted versions of the
[MatCalc open databases](https://www.matcalc.at/index.php/databases/open-databases),
assessed at TU Wien. Copyright holder and editor information is kept in the header of
each file.

They are made available under the
[Open Database License 1.0](http://opendatacommons.org/licenses/odbl/1.0/); rights in
individual contents are licensed under the
[Database Contents License 1.0](http://opendatacommons.org/licenses/dbcl/1.0/). The
adapted versions in this folder are distributed under the same terms.

## Changes

Made by `scripts/update_databases.py` so that pycalphad can read the files. The exact
list for each file is in its header.

- MatCalc-only commands (`REFERENCE_ELEMENT`, `ADD_COMPOSITION_SET`) and the `HMVA` and
  `SE` parameters, which are not part of the Gibbs energy, are commented out.
- `ATTACH_CONTRIBUTION ... ORDER_DISORDER` is rewritten as `TYPE_DEFINITION ... DIS_PART`.
- The phases `BCC_DISL` (steels) and `GP_MAT` (aluminium), meant for kinetic
  simulations, are commented out.
- Typing errors that prevent parsing are fixed.
- The free-text reference list at the end of each file is commented out.

These adaptations have not been reviewed by the MatCalc authors.
