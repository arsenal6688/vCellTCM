Workflow
========

Export the bundled configuration:

.. code-block:: bash

   vcelltcm config write-default --output config/mvp_hfref.yaml

Run one pipeline step:

.. code-block:: bash

   vcelltcm pipeline run --step 01 --config config/mvp_hfref.yaml --workdir .

Run the full pipeline:

.. code-block:: bash

   vcelltcm pipeline run --all --config config/mvp_hfref.yaml --workdir .
