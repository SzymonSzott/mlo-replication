"""Auto-import shim — inject thesis plot style globally.

Each scenario plotter imports this module (via a one-line header) so that:
  - rcParams use the unified thesis style,
  - every ``Figure.savefig`` call writes both ``.svg`` and ``.pdf`` siblings,
  - figure titles are suppressed (thesis caption supplies the title).

Usage in any plotter (placed near the top, before any ``matplotlib.pyplot``
import that needs styling — but it is safe to import after pyplot too):

    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir, "_common"))
    import thesis_style  # noqa: F401

After that, *no other changes* are required: the existing ``plt.savefig(...)``
calls produce both formats automatically.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from plot_style import install as _install  # noqa: E402

_install(suppress_titles=True, dual_format=True)
