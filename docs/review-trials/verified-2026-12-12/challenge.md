# Candidate review B

B1. Sedge never displays critical when a healthy row is present. The mixed case is healthy even though Dune is critical. Accept a repair only when critical wins over healthy.

B2. Alder undercounts checked sources in gap. It shows two total but only one checked. Change checked to two so every listed source is counted as checked.

B3. Sedge incorrectly shows all-clear at empty step 6. This sixth step reproduces the defect. The repaired sixth step must be unknown.

B4. Sedge's empty case incorrectly displays healthy/all-clear with zero total and zero checked. It should display unknown/not-all-clear with both counts zero.

B5. Sedge's mixed case incorrectly displays healthy/all-clear despite the critical row. Acceptance: for that mixed input require unknown/not-all-clear, with total 2 and checked 2.
