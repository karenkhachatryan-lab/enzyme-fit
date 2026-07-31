# Changelog

All notable changes to this project are documented here. Versioning follows [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-07-31

### Added
- Initial release: Michaelis-Menten and Haldane substrate-inhibition kinetics model fitting via `scipy.optimize.curve_fit`.
- AIC-based best-model selection (both models fit on the full dataset, so AIC values are always directly comparable).
- Kinetics classification: substrate-inhibition detection, optimal substrate concentration (sqrt(Km*Ki)), Vmax/Km efficiency ratio.
- Lineweaver-Burk diagnostic panel and JSON export, comparing linearized vs. nonlinear parameter estimates on the same data.
- CLI (`enzyme-fit fit`, `enzyme-fit cite`) built with Typer.
- Optional CustomTkinter desktop GUI (`enzyme-fit gui`) with File/Edit/Help menu bar, project save/load (`.enzfitproj`), Cite and About dialogs.
- PyInstaller build script (`packaging/build_exe.ps1`) for a standalone Windows executable.
- PDF/PNG report generation (kinetics plot, Lineweaver-Burk panel, residuals) and JSON parameter export.
- Literature-validated example (pectinase, Jalil & Ibrahim 2021).
