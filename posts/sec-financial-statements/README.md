---
pretty_name: Annual Financial Statements from SEC Filings
license: cc0-1.0
language:
  - en
tags:
  - finance
  - accounting
  - sec
  - xbrl
size_categories:
  - 10K<n<100K
configs:
  - config_name: default
    data_files: financial_statements.parquet
---

# Annual financial statements from SEC filings

Annual financial statements of 13,735 firms that file with the SEC (90,130 firm-years, fiscal years 2011 to 2025). Variable names follow Compustat Fundamentals Annual, so code written for Compustat needs few changes. A [blog post](https://blog.tidy-finance.org/posts/sec-financial-statements/) compares the data with Compustat.

The dataset contains no Compustat data. All values come from 10-K filings, which the SEC publishes in two collections:

- [Financial Statement Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets), 2011q3 to 2026q3
- [Financial Statement and Notes Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-notes-data-sets), 2011q3 to September 2026

I instructed Opus 5.6, an AI model by Anthropic, to implement the download and to research how Compustat defines each item. The dataset follows every documented rule that the filings allow, even if the match with Compustat gets worse, and no rule without a source.

## Example

```python
import polars as pl

df = pl.read_parquet(
  "hf://datasets/tidy-finance/financial-statements/financial_statements.parquet"
)
```

## Coverage

- Firms that file a 10-K in US dollars. Firms that file a 20-F or 40-F are not included.
- 9,938 non-financial firms and 4,414 financial firms (SIC codes 6000 to 6999, and filers without a SIC code). 617 firms belong to both groups in different years.
- One row per firm (`cik`) and fiscal year (`fyear`). Amended filings (10-K/A) and transition reports (10-KT) are not used.
- Values are as first reported in the 10-K of the respective year. Later restatements are not included.
- Monetary items and shares are in millions.

## Sources of the definitions

Pages without a document refer to Chapter 5 of the User's Guide. All pages are the printed ones.

- **User's Guide:** Standard & Poor's (2003), [Compustat North America User's Guide](https://sites.bu.edu/qm222projectcourse/files/2014/08/compustat_users_guide-2003.pdf)
- **S&P (2007):** Standard & Poor's, [Compustat Xpressfeed: Understanding the Data](https://community.portfolio123.com/uploads/short-url/tHKKrq3JHjUaqym1zJrNvj0egTK.pdf)
- **S&P and WRDS (2026):** [Selected Popular Questions](https://wrds-www.wharton.upenn.edu/documents/2179/Selected_Questions_Final_-_Answered.pdf)
- **Ma (2020):** [Note on Operating Lease Accounting Post 2019](https://voices.uchicago.edu/yueranma/files/2017/01/lease.pdf)
- **Nissim (2022):** [Right-of-Use Assets](https://www.columbia.edu/~dn75/ROU%20assets.pdf)

The top of [`prepare_sec_financials.py`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/prepare_sec_financials.py) lists all rules, the statements of the guide that are outdated or contradict each other, and the rules that the filings do not allow.

## Variables

| Variable | Description |
|---|---|
| `tic` | Ticker on the cover page of the filing. For filings before July 2021 without a tagged ticker, the prefix of the name of the data file. Otherwise, the current ticker according to the SEC |
| `cik` | SEC firm identifier |
| `conm`, `sic` | Firm name and industry code |
| `datadate` | End of the fiscal year, rounded to the end of the month |
| `fyear` | Fiscal year. Years that end in January to May belong to the previous year (S&P, 2007, p. 34) |
| `form`, `accession_no`, `filing_date` | Source filing |
| `curcd` | Currency |
| `sale` | Sales, without equity income, interest income, gains, and other income (pp. 262–264), and without excise taxes for tobacco, liquor, oil, and rubber companies (p. 263) |
| `cogs` | Cost of goods sold, without depreciation (p. 54). Includes operating costs without a line of their own (p. 53), and all operating costs if a firm shows no breakdown (p. 52) or is a utility (p. 271). Empty if a firm with sales shows neither the cost of goods sold nor its total costs (S&P, 2007, p. 45) |
| `xsga` | Selling, general, and administrative expenses, including research, advertising, and bad debt, and other operating costs if a firm only shows the cost of goods sold (p. 270). Holds all operating costs if a firm has no sales (p. 52). Empty if a firm shows no breakdown (p. 52) and for utilities (p. 271) |
| `xopr` | Operating costs, `cogs + xsga` (p. 184), without special items (p. 282) and nonoperating items (p. 179) |
| `xrd` | Research and development expenses, including purchased research (p. 235). Empty, and not zero, if a firm reports none (S&P and WRDS, 2026, p. 2). Empty for utilities (p. 235) |
| `oiadp` | Operating income after depreciation, `sale - xopr - dp` (p. 184) |
| `xint` | Gross interest expense, including capitalized interest and financing costs, or net interest expense plus interest income if a firm shows no gross figure (p. 148) |
| `idit` | Interest income, without dividends (p. 150). Empty if a firm shows no line for it |
| `pi`, `txt`, `ni` | Pretax income (p. 210), income taxes (p. 139), and net income after minority interest and before preferred dividends (pp. 175 and 176) |
| `dp` | Depreciation and amortization in the income statement, or in the cash flow statement if not shown there (pp. 84 and 85) |
| `dpc` | Depreciation and amortization in the cash flow statement, including that of deferred charges and debt issuance costs (pp. 86 and 87) |
| `capx` | Capital expenditures as a positive number (pp. 31 and 32). Empty, and not zero, if a firm reports none (S&P and WRDS, 2026, p. 2) |
| `oancf` | Operating cash flow, including discontinued operations (p. 183) |
| `recch`, `invch`, `apalch`, `txach` | Changes in receivables (p. 6), inventories (p. 155), payables and accrued expenses (pp. 4 and 5), and accrued income taxes (pp. 136 and 137). Positive values increase cash flow |
| `aoloch` | Other changes in working capital (pp. 25 and 26) |
| `wcapch` | Sum of the five changes. Compustat has no value for firms with a statement of cash flows (p. 300) |
| `at`, `act` | Total assets (p. 24) and current assets (p. 59) |
| `lt`, `lct` | Total liabilities (p. 166) and current liabilities (p. 62). `lt` excludes minority interest, which became a part of equity in 2009, after the guide |
| `ch` | Cash, without restricted cash (p. 35) |
| `ivst` | Short-term investments (p. 274) and current restricted cash |
| `che` | `ch + ivst`, including current restricted cash (p. 37) |
| `rect` | Receivables, including unbilled revenue, sales-type leases, and tax refunds (pp. 230 and 231) |
| `invt` | Inventories (p. 154) |
| `seq` | Stockholders' equity, including redeemable preferred stock (pp. 205 and 291) |
| `dltt`, `dlc` | Long-term debt (p. 171) and debt in current liabilities (p. 74), including finance leases (p. 172) and operating leases (Ma, 2020, p. 1; Nissim, 2022, p. 7, footnote 9) |
| `csho` | Common shares outstanding, without treasury stock (p. 42) |
| `zero_items` | Items set to zero because the statement has no such line |
| `note_items` | Lines taken from the notes instead of the statements |

If one line combines an item with others, the item is empty (S&P, 2007, p. 46).

## Financial firms

Some items have a different definition for financial firms. A missing line stays empty instead of zero, except for `txt`.

- **Banks and lenders (SIC codes 6000 to 6199):** `sale` is interest income and fees (p. 262), `cogs` is interest expense and the provision for loan losses (p. 52), and `xsga` is the cost of labor, occupancy, and equipment (p. 270). `che` includes deposits at other banks and federal funds (p. 36), `rect` is net loans (p. 230), and `invt` is loans held for sale and foreclosed real estate (p. 154). `xint` excludes the interest on deposits (p. 52). `act`, `lct`, `apalch`, `idit`, and `xrd` are empty (pp. 5, 59, 62, 150, and 235).
- **Brokers (6200 to 6299):** `che` includes segregated cash and deposits at clearing houses (p. 37), and `invt` is the securities they own (p. 154).
- **Real estate investment trusts (REITs, 6798):** `sale` includes equity income (p. 263). If a mortgage REIT shows no total, `sale` is interest income and other revenues. The guide says so for finance companies (p. 263) but does not mention mortgage REITs. Real estate does not count for `capx` (p. 32), which is therefore mostly zero, and its depreciation is a part of `cogs` instead of `dp` (pp. 84 and 85).

To keep only non-financial firms, use `df.filter(~pl.col("sic").is_between(6000, 6999))`.

## Comparison with Compustat

Share of firm-years that differ by at most 1%, for 4,646 non-financial firms from 2011 to 2025 that are incorporated in the US and listed on NYSE, AMEX, or Nasdaq. A value that is missing here but not in Compustat counts as a difference.

| Variables | Share |
|---|---|
| `at`, `act`, `lct`, `ch`, `lt`, `oancf` | 99% |
| `txt`, `pi`, `ni`, `seq`, `sale` | 97% to 98% |
| `invt`, `invch`, `che`, `dltt`, `ivst` | 91% to 95% |
| `dlc`, `csho`, `txach`, `capx`, `recch`, `apalch` | 82% to 89% |
| `xrd`, `rect`, `xint`, `dpc`, `dp` | 76% to 80% |
| `xopr`, `idit` | 63% to 68% |
| `aoloch`, `cogs`, `xsga`, `oiadp` | 51% to 58% |

`xopr` is within 5% for 88% of firm-years, compared to 73% for both `cogs` and `xsga`. For firms with positive equity, operating profitability, `(sale - xopr - xint) / seq`, has a rank correlation of 0.97 with the same ratio from Compustat.

The same share for 1,355 financial US firms:

| Variable | Banks | Brokers | Insurers | REITs |
|---|---:|---:|---:|---:|
| `at` | 99% | 100% | 100% | 99% |
| `seq` | 98% | 97% | 99% | 93% |
| `ni` | 98% | 98% | 99% | 92% |
| `sale` | 80% | 76% | 84% | 61% |
| `capx` | 90% | 79% | 69% | 82% |
| `cogs` | 82% | 7% | 17% | 21% |
| `dltt` | 13% | 41% | 48% | 40% |
| `dlc` | 26% | 21% | 41% | 30% |

Do not rely on the debt of financial firms, or on the costs of brokers, insurers, and REITs. The blog post covers more items.

## Limitations

- **Tickers:** `tic` is missing in 6% of the rows, mostly for firms without a stock exchange listing. For unlisted firms before 2021, it can be an abbreviation of the firm name instead of a ticker. A firm can have different tickers over time. Use `cik` to identify firms.
- **Zeros:** A non-financial firm without a line for, e.g., inventories or short-term investments gets a zero. In some cases, the firm has a small amount that it reports as a part of another line. See `zero_items`.
- **Filing errors:** Values are as filed. Wrong units of `csho` and wrong signs in the cash flow statement are corrected if other numbers in the filing reveal them.
- **Debt:** Some firms report debt only by segment or with their own tags. Most of these cases are covered, but `dltt` and `dlc` are zero for Paccar, and `dlc` is a part of `dltt` for Ford before 2018.
- **Share classes and splits:** `csho` adds up share classes without conversion and is not adjusted for later stock splits.
- **Special items:** `xopr` and `oiadp` exclude those with a separate line in the income statement. If there is none, they exclude restructuring and acquisition costs from the notes ([S&P and WRDS, 2026](https://wrds-www.wharton.upenn.edu/documents/2180/WRDS_SP_Webinar_Feb_002.pdf), slides 13 and 14). See `special_items` in `note_items`. Other special items, such as impairments that are only in the notes, remain in `xopr`.

## License

I release the dataset under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), so you can use it for any purpose without asking. The waiver covers my contribution only. The reported numbers come from public filings, which the SEC [allows you to copy and distribute](https://www.sec.gov/about/privacy-information). It asks you to cite the SEC as the source.

## Acknowledgments

Ian Gow suggested the SEC data sets as a source. See his [notes on cash flows](https://iangow.github.io/notes/cash-flows/) and his package `dera.pq` for working with them.
