Installation
============

Create an environment and install the package in editable mode:

.. code-block:: bash

   conda create -n vcelltcm python=3.12 -y
   conda activate vcelltcm
   pip install -e .

Optional extras:

.. code-block:: bash

   pip install -e .[singlecell]
   pip install -e .[chem]
   pip install -e .[perturb]
   pip install -e .[dev]
