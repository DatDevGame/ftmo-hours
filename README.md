# US100.cash trading hours

Unofficial public calendar derived from [FTMO Trading Updates](https://ftmo.com/en/trading-updates/). Confirm times with FTMO. Trading dates and closing times use the MetaTrader server clock.

[Verified CSV](FTMO_Verified.csv) · [Legacy CSV](FTMO_Holidays.csv) · [Workflow history](https://github.com/DatDevGame/ftmo-hours/actions/workflows/ftmo-hours.yml)

The workflow checks at 00:17, 06:17, 12:17 and 18:17 UTC. Only a complete, dated notice with a MetaTrader timezone and interpretable US100 hours or an explicit normal-hours statement qualifies. Rechecking an unchanged notice updates the UTC verification date once per day. A failed check leaves the previous calendar intact. Check the run history for the exact time and outcome of each attempt.

The HG2 header contains the symbol, original publication date, record count and last successful verification date in UTC. Validity ends at server midnight nine calendar days after the verification date. Downloading this file again does not extend validity. Retain future restrictions from earlier notices and apply the earliest known closing time per day. The legacy HG1 file uses the publication date alone.

Rows use YYYY.MM.DD and HH:MM or CLOSED. END contains an FNV-1a checksum over preceding ASCII lines including the final LF. This checksum detects corruption and provides no publisher authentication.
