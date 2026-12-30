# When averaging daily click-through rates reverses the answer

[한국어](search-periods.ko.md) · [Offline comparison](../examples/search-periods.html) · [Python example](../examples/search_periods.py)

A small shop's weekly review says its search click-through rate (CTR) fell from 14.29% to 1.00%. The search report says it rose from 0.10% to 1.00%. The shop used exactly the same daily numbers for both. Which calculation answers “What share of impressions led to a click?”

## Try the three weeks

On the [HTML file page](../examples/search-periods.html), use **Download raw file**. Open the saved file in a modern browser with JavaScript enabled. The first table uses invented data. No account or plugin is needed. Choose **English** if needed.

| Simulated dates | Clicks | Impressions | Period CTR | Mean of daily rates |
| --- | ---: | ---: | ---: | ---: |
| March 2–8 | 70 | 7,000 | 1.00% | 1.00% |
| March 9–15 | 1 | 1,000 | 0.10% | 14.29% |
| March 16–22 | 7 | 700 | 1.00% | 1.00% |

1. Expand **Check the daily numbers**. On March 9 one impression led to one click. The remaining six days brought 999 impressions and no clicks.
2. Giving each day one vote gives 100% divided by seven, or 14.29%. The whole week had **one click in 1,000 impressions**, or **0.10%**. Use the ratio of totals for the period.
3. The latest week had six more clicks than the previous one. Select **Two periods back**. The latest week was still 63 clicks below the first, at the same period CTR.
4. Set **Include through** to March 15. Only two complete weeks fit. March 16–22 is excluded. The end date is inclusive.

The optional constant-rate calculation applies the earlier unrounded CTR to the latest number of impressions. It estimates how the arithmetic changes at fixed CTR. It cannot tell you why rankings changed, how many people visited or whether sales grew.

## Check your own daily report

Use one consistent property, time zone, search type, aggregation level and filter set. For Google Search Console, export daily performance as CSV, extract it and open **Chart.csv**. Only the daily chart is needed. Avoid pages, queries, hourly data and the entire archive. [Google defines CTR as clicks divided by impressions](https://support.google.com/webmasters/answer/7042828?hl=en). [Aggregation, preliminary data and unavailable values in exports](https://support.google.com/webmasters/answer/17011364?hl=en) can affect comparisons. Check exported zeros against the source.

Choose **Open a daily file**, or paste the header and daily rows. Use UTF-8 CSV or TSV without embedded separators. A single pair of quotes around a field is fine. These headers work in either file or paste mode.

```csv
Date,Clicks,Impressions
```

```csv
Date,Clicks,Impressions,CTR,Position
```

The Korean equivalents are in the [Korean guide](search-periods.ko.md#입력-형식). Dates must be valid YYYY-MM-DD values from 1900–2099. Counts are plain integers from 0 to 999999999 with no grouping or leading zeros. This example excludes clicks above impressions. If present, the last two columns accept blank cells or a percentage and numeric position using a decimal point. The tool recalculates rates from counts.

| Check | Expected behavior |
| --- | --- |
| 14–730 consecutive days, up to 128 KiB | Sort by date. Use the longest of 7, 14, 28 days that fits at least twice. |
| More than three periods | Keep the most recent three up to the chosen end date. Show exclusions. |
| Missing day, duplicate date or blank count | Stop. Correct the source before comparing. |
| Explicit zero impressions | Keep the day in the period. Omit it from the daily mean. |
| Entire period with no impressions | Show a dash and skip the rate comparison. |
| Earlier period with zero clicks | Report absolute changes. Omit the constant-rate estimate. |

The HTML file works locally and makes no network requests. Use only aggregate data you can process on the device. **Clear** resets the view. Keep your source files, clipboard, printouts and terminal output private.

## Reproduce the calculation

From the repository root, run the invented example with Python 3.9 or later. The second command compares the first two weeks.

```sh
python3 examples/search_periods.py
python3 examples/search_periods.py --days 7 --through 2026-03-15
```

To use your own input, add the path to a trusted regular file. The JSON lists periods from earliest to latest. Each `to_latest` entry compares the corresponding earlier period with the last one. The `ctr_bp` and `mean_day_bp` fields use hundredths of a percentage point. For example, 10 means 0.10%. The reversal flag compares the displayed rates. The fixed-rate estimate is in tenths of a click. Unavailable values are `null`. Invalid input returns status 2.

For a separate exercise with fictional ad spend and first orders, try [the shop practice page in Korean](https://lazyest.com/ad-clicks).
