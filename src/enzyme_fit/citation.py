"""Citation text shared by the CLI and GUI (`enzyme-fit cite`)."""

from enzyme_fit import __version__

CITATION_APA = (
    "Khachatryan, K. (2026). enzyme-fit: fitting Michaelis-Menten and "
    "substrate-inhibition enzyme kinetics models to initial-velocity data "
    f"(Version {__version__}) [Computer software]. "
    "University of Agriculture in Krakow. "
    "https://github.com/karenkhachatryan-lab/enzyme-fit"
)

CITATION_BIBTEX = f"""@software{{khachatryan_enzyme_fit_2026,
  author  = {{Khachatryan, Karen}},
  title   = {{enzyme-fit: fitting Michaelis-Menten and substrate-inhibition enzyme kinetics models to initial-velocity data}},
  year    = {{2026}},
  version = {{{__version__}}},
  url     = {{https://github.com/karenkhachatryan-lab/enzyme-fit}}
}}"""
