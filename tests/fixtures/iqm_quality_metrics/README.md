# Made-up IQM quality-metric sets

**MADE-UP DATA.** Nothing in this directory comes from IQM, an IQM device, an IQM account or
an IQM service. Every value, time, ID and label is invented by
`scripts/generate_iqm_quality_metrics.py`, which writes every file here; a test checks that
the files equal its output. Each JSON file also carries the key `qivot_made_up` saying so.

The component names and couplings (`QB1` to `QB20`) are those of iqm-client 37.1.1's fake
Garnet (`iqm/qiskit_iqm/fake_backends/fake_garnet.py`, public package data, Apache-2.0; see
`../iqm/LICENSE-iqm-client.txt`), so a run on `iqm_fake_garnet` can select components of
these sets. They are not a name list received from a device.

Files (IQM-2, ADR 0014 build plan step 3):

- `<set>.short.json`: the short form IQM's server sends for a calibration set's quality
  metrics (iqm-client's `QualityMetrics`).
- `<set>.converted.json`: the same set as iqm-client 37.1.1 converts it
  (`QualityMetricSet`): each observation gets the placeholder `source`
  (`{"type": "source_not_loaded"}`), `tags` (`["tags_not_loaded"]`) and the set's
  `dut_label` from `ObservationData.from_observation_lite`, and the calibration set's metadata
  is dropped.
- `garnet_architecture.json`: the fake Garnet's qubit names and couplings, with a made-up
  label.

Sets:

- `set_a`: every metric on Qivot's list for every component, finalized; five names that are
  not on the list (an unlisted quantity and an unlisted method on footprint components, a
  system metric, a controller setting and an unparseable name).
- `set_b`: `set_a` with changed values, an invalid observation, a missing value, a value in
  another unit and a changed uncertainty.
- `set_invalid`: a set IQM marked invalid.
- `set_not_finalized`: a set with no finalized time.

All observations of a set share one created time, as the user's access check of 2026-12-31
found for real sets (ADR 0014); the times here are invented and lie in 2030.
