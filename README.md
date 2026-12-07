# infolib
#### _Simple and complete statistical overview for a pandas DataFrame_

[![CI](https://img.shields.io/github/actions/workflow/status/AntonelloManenti/infolib/ci.yml?branch=main&style=flat&logo=githubactions&logoColor=white&label=CI)](https://github.com/AntonelloManenti/infolib/actions/workflows/ci.yml)
[![PyPI - Version](https://img.shields.io/pypi/v/infolib?style=flat&logo=pypi&logoColor=white&label=PyPI)](https://pypi.org/project/infolib/)
[![PyPI - Status](https://img.shields.io/pypi/status/infolib?style=flat&label=Status)](https://pypi.org/project/infolib/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/infolib?style=flat&logo=python&logoColor=white&label=Python)](https://pypi.org/project/infolib/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat)](https://github.com/AntonelloManenti/infolib/blob/main/LICENSE)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/144r652pAFODTH_DB9AKTOWyhnaRFXjgZ?usp=sharing)

## Installation

Install from [PyPI](https://pypi.org/project/infolib/):

```sh
pip install infolib
```

For rich HTML rendering in Jupyter / Colab notebooks (already included in Jupyter environments):

```sh
pip install "infolib[notebook]"
```

## How to use

```python
from infolib import info

info(df)
```

`info(dataframe, *, sample_size=3, max_colwidth=50, display=True, return_tables=False)` expects a `pandas.DataFrame`.
In Jupyter/Colab it renders HTML tables side by side inside overflow-safe containers; in standard Python terminals it prints formatted text tables. Long cell values (such as nested lists, dicts, or long strings) are truncated to `max_colwidth` characters by default (pass `max_colwidth=None` for unlimited width). Pass `return_tables=True` to get the computed overview, feature, and sample DataFrames back as a dictionary.

## Example

```python
import numpy as np
import pandas as pd
from infolib import info

s = pd.Series(pd.date_range("2012-01-01", periods=3, freq="D"))
td = pd.Series([pd.Timedelta(days=i) for i in range(3)])
i = [1, 2, 3]
f = [0.123, 423.231, 0.002]
c = ["A", "B", "C"]
cn = [1, 2, 3]
b = [False, True, False]
n = [np.nan, np.nan, np.nan]

test = pd.DataFrame({"A": s, "B": td, "C": i, "D": f, "E": c, "F": cn, "G": b, "H": n})
test["E"] = test["E"].astype("category")
test["F"] = test["F"].astype("category")

info(test)
```

![Infolib output](https://raw.githubusercontent.com/AntonelloManenti/infolib/main/tests/output_infolib.PNG)

## Interactive Demo (Google Colab)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/drive/144r652pAFODTH_DB9AKTOWyhnaRFXjgZ?usp=sharing)

You can also open or download [demo_infolib.ipynb](demo_infolib.ipynb) directly from this repository.

## Running Tests

```sh
python -m unittest discover -s tests -v
```

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat)](https://github.com/AntonelloManenti/infolib/blob/main/LICENSE)

## Contacts

[![GitHub](https://img.shields.io/badge/GitHub-AntonelloManenti-181717?style=flat&logo=github&logoColor=white)](https://github.com/AntonelloManenti/infolib)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Antonello%20Manenti-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/antonello-manenti/)
[![Gmail](https://img.shields.io/badge/Gmail-Email-EA4335?style=flat&logo=gmail&logoColor=white)](mailto:antonellomanenti@gmail.com)
