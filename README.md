# US100.cash trading hours

Unofficial calendar derived from [FTMO Trading Updates](https://ftmo.com/en/trading-updates/). All trading dates and times refer to the MetaTrader server clock. Always confirm the schedule with FTMO.

[Current CSV](FTMO_Holidays.csv) · [Update history](https://github.com/DatDevGame/ftmo-hours/actions/workflows/ftmo-hours.yml)

The scheduled job checks the page at 00:17, 06:17, 12:17 and 18:17 UTC. The publication date comes from the notice. The initial calendar is a transcription of the US100.cash row in the 10 December 2026 update. A successful job may leave the file unchanged. An unavailable site, an ambiguous schedule, no explicit restriction or a stale notice leaves the previous file in place. Do not assume normal trading hours from an empty or expired calendar.

The HG1 header identifies the instrument, publication date and row count. Rows use YYYY.MM.DD and either HH:MM or CLOSED. END contains an FNV-1a checksum of the preceding ASCII lines including the LF after the last row. The file is not valid for new entries at or after midnight on the ninth day following publication.
