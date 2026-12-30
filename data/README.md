# Dataset provenance and license

The three derived `timestamp,value` series are licensed under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/),
as recorded on their UCI Machine Learning Repository pages.

| File | Attribution and source | Transformation |
|---|---|---|
| energy.csv | Candanedo, L. (2017). [Appliances Energy Prediction](https://doi.org/10.24432/C5VC8G). UCI. | Keep timestamp and appliance energy Wh |
| beijing.csv | Chen, S. (2017). [Beijing Multi-Site Air Quality](https://doi.org/10.24432/C5RK5G). UCI. | Aotizhongxin station; timestamp and PM2.5 μg/m³; NA becomes blank |
| bike.csv | Fanaee-T, H. (2013). [Bike Sharing](https://doi.org/10.24432/C5W894). UCI. | Hourly timestamps and cnt; absent hours become blanks |

`manifest.json` records the original archive URLs, SHA-256 digests, derived
file digests, dates and missing counts. The data are recorded measurements or
observations; additional noise in the benchmark is simulated. The license
above applies to the dataset extracts; it does not purport to license code.
