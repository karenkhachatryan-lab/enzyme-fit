# Examples

## `pectinase_jalil_ibrahim2021.csv` — literature-referenced validation case

Initial reaction velocity (U/mg) of pectinase from *Aspergillus niger* LFP-1 (grown on pomelo peel substrate) hydrolyzing citrus pectin at substrate concentrations from 2-10 mg/mL.

**Provenance:** the original raw assay data was not accessible to us. The values in this CSV were instead computed from the Michaelis-Menten equation using the parameters reported in the source publication (Km = 3.89 mg/mL, Vmax = 1701 U/mg, R² = 0.9970), evaluated at the substrate concentrations tested in that study. They are therefore **literature-parameter-derived reference points, not digitized raw experimental data**.

Source: Jalil, M.T.M., & Ibrahim, D. (2021). Partial purification and characterisation of pectinase produced by *Aspergillus niger* LFP-1 grown on pomelo peels as a substrate. *Tropical Life Sciences Research*, 32(1), 1-22. https://doi.org/10.21315/tlsr2021.32.1.1

**Expected validation outcome:** fitting `enzyme-fit` to this CSV with the Michaelis-Menten model should recover parameters close to the published values (Km ≈ 3.89 mg/mL, Vmax ≈ 1701 U/mg), since the points were generated from that exact model. This is a smoke test that the Michaelis-Menten implementation is numerically correct and reproduces a real literature enzyme kinetics result — it is *not* a test of fit quality against experimental noise (see `synthetic_noisy_substrate_inhibition.csv` for that).

```bash
enzyme-fit fit examples/pectinase_jalil_ibrahim2021.csv --output examples/pectinase_report --models MichaelisMenten
```

## `synthetic_noisy_substrate_inhibition.csv` — illustrative noisy dataset

Synthetic (substrate, velocity) data generated from a Haldane substrate-inhibition curve (Vmax=120, Km=4, Ki=50) with added Gaussian noise (3% of signal), to illustrate a typical noisy experimental dataset where a plain Michaelis-Menten fit cannot capture the decline in velocity at high substrate concentration and AIC-based model selection correctly prefers the Haldane model. Not tied to any real enzyme.

```bash
enzyme-fit fit examples/synthetic_noisy_substrate_inhibition.csv --output examples/synthetic_report
```
