I build an open dataset of annual financial statements from SEC filings that uses Compustat variable names. It covers 13,735 firms and 90,130 firm-years from fiscal year 2011 to 2025. For non-financial firms, total assets, book equity, sales, net income, and operating cash flow are within 1% of Compustat for at least 95% of firm-years. Portfolio sorts on size, investment, and return on equity assign 99% of firm-years to the same quintile as Compustat. Items for which Compustat rearranges the reported numbers, such as the cost of goods sold, match less often. Banks, insurers, and real estate investment trusts (REITs) have fewer items, but their totals agree as well.

You need neither a WRDS account nor an API key to use the data:

``` python
import polars as pl

financials = pl.read_parquet(
  "hf://datasets/tidy-finance/financial-statements/financial_statements.parquet"
)
```

## From SEC filings to Compustat items

Firms tag each number in their annual report (10-K) with a concept such as `Revenues` or `InventoryNet`. The SEC publishes these tagged numbers in two collections: the [Financial Statement Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) contain the balance sheet, income statement, and cash flow statement, and the [Financial Statement and Notes Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-notes-data-sets) add the notes. Ian Gow pointed me to these collections, and his [notes on cash flows](https://iangow.github.io/notes/cash-flows/) are a good introduction.

The tags are the easy part. Firms choose among many tags for the same item, and Compustat does not simply copy what firms report. I therefore map tags to Compustat items with rules that have an accounting reason and apply to all firms:

- **Debt includes leases.** Compustat adds operating and finance leases to `dltt` and `dlc`. Many firms disclose them only in the notes.
- **Interest expense is gross.** Compustat adds back interest that firms capitalize, for instance, while they build a factory. If a firm shows only net interest, I use the net figure, as Compustat does.
- **Equity includes redeemable preferred stock.** Firms show it between liabilities and equity.
- **Receivables include unbilled revenue.** Firms often report it separately as a contract asset.
- **Costs exclude depreciation.** If a firm does not show depreciation as a separate line, I subtract it from `cogs`.
- **Operating costs exclude special items.** I compute `xopr` as sales minus operating income, depreciation, and special items such as restructuring charges. If the income statement shows no special items, I take restructuring and acquisition costs from the notes, because firms then include them in other costs.
- **A missing line is a zero.** If the balance sheet has no line for inventory, `invt` is zero. The column `zero_items` lists these cases. Research and development is an exception: `xrd` stays empty, because Compustat has no value either in three quarters of these cases.
- **Tags change.** Most firms reported their sales as `SalesRevenueNet` until a new accounting standard replaced the tag in 2018. The rules include the old tags.

These rules do not fit financial firms: a bank has neither inventory nor current liabilities. For banks, `sale` is interest plus noninterest income, `ch` is cash and due from banks, and `rect` is net loans. I leave items empty if I found no rule that works, such as the debt of financial firms.

Nine large firms need their own rules because of unusual statement layouts. Firms also report changes in working capital with the wrong sign, and I correct them if operating cash flow then adds up. The SEC allows everyone to [copy and distribute](https://www.sec.gov/privacy.htm#dissemination) the information on its website, so I can share the result. The dataset contains no Compustat values, and the SEC does not endorse it.

The ticker comes from the cover page of each filing, so it is the ticker of that time. Firms only began to tag it between 2019 and 2021. For earlier filings, I use the name of the data file, which usually starts with the ticker. I also use the number of shares on the cover page to correct share counts that are off by a factor of a thousand or a million. The values are as first reported, so later restatements do not leak into earlier years.

Two scripts create the dataset. The first one downloads 32 GB from the SEC and asks for your name and email address, which the SEC requires for automated downloads. The second one takes about two minutes on my laptop.

``` bash
bash download_sec_files.sh sec_files
python prepare_sec_financials.py --zips sec_files/statements \
  --notes-zips sec_files/notes --note-values note_values.csv \
  --tickers sec_files/company_tickers_exchange.json
```

You find [`download_sec_files.sh`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/download_sec_files.sh), [`prepare_sec_financials.py`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/prepare_sec_financials.py), and [`note_values.csv`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/note_values.csv) next to this post. The last file contains 33 values that I looked up in the notes of Chevron, Coca-Cola, and Nike, together with the filing of each value.

## Matching the data to Compustat

The comparison requires WRDS access. I download the same items from Compustat with the usual filters.

``` python
import os
import polars as pl
from dotenv import load_dotenv
from plotnine import *
from sqlalchemy import create_engine, URL

load_dotenv()

wrds = create_engine(URL.create(
  drivername="postgresql+psycopg2",
  username=os.getenv("WRDS_USER"),
  password=os.getenv("WRDS_PASSWORD"),
  host="wrds-pgdata.wharton.upenn.edu",
  port=9737,
  database="wrds",
))
```

``` python
items = [
  "at", "act", "lct", "lt", "seq", "ch", "che", "rect", "invt", "dltt", "dlc",
  "sale", "cogs", "xsga", "xrd", "xint", "pi", "txt", "ni", "dp", "oancf",
  "capx", "csho",
]

compustat_query = f"""
  SELECT f.gvkey, f.cik, f.datadate, f.fyear, f.fic, c.sic, {", ".join("f." + i for i in items)}
  FROM comp.funda AS f
  LEFT JOIN comp.company AS c ON f.gvkey = c.gvkey
  WHERE f.indfmt = 'INDL' AND f.datafmt = 'STD' AND f.consol = 'C'
    AND f.curcd = 'USD' AND f.fyear BETWEEN 2011 AND 2025
    AND f.exchg IN (11, 12, 14)
    AND f.at > 0 AND f.cik IS NOT NULL
"""

compustat = (
  pl.read_database(
    compustat_query, wrds, infer_schema_length=None,
    schema_overrides={"gvkey": pl.String, "cik": pl.String},
  )
  .with_columns(
    pl.col("cik").cast(pl.Int64),
    pl.col("fyear", "sic").cast(pl.Int32),
    pl.col(items).cast(pl.Float64),
    month=pl.col("datadate").dt.strftime("%Y-%m"),
  )
  .with_columns(xopr=pl.sum_horizontal("cogs", "xsga"))
  # A few firms have several records that share one SEC identifier
  .sort("at", descending=True)
  .unique(["cik", "month"], keep="first", maintain_order=True)
)
```

Both sources contain the SEC’s firm identifier (`cik`), so I join on `cik` and the month in which the fiscal year ends. I start with non-financial firms and exclude SIC codes from 6000 to 6999 in both sources.

``` python
is_financial = pl.col("sic").is_between(6000, 6999).fill_null(True)

def match(compustat, sec):
  return compustat.join(
    sec.with_columns(month=pl.col("datadate").dt.strftime("%Y-%m")),
    on=["cik", "month"], suffix="_sec",
  )

non_financial = compustat.filter(~is_financial)
comparison = match(non_financial, financials.filter(~is_financial))

print(f"Compustat: {non_financial.height:,} firm-years, "
      f"{non_financial['gvkey'].n_unique():,} firms")
print(f"Matched:   {comparison.height:,} firm-years, "
      f"{comparison['gvkey'].n_unique():,} firms")
```

    Compustat: 57,582 firm-years, 6,642 firms
    Matched:   41,390 firm-years, 4,941 firms

The SEC data cover 72% of the firm-years. Two thirds of the missing firm-years belong to foreign firms, most of which file a 20-F or 40-F instead of a 10-K. If your sample contains only firms incorporated in the US, the coverage is 85% until 2020 and 93% afterwards. Three quarters of the missing US firm-years until 2020 precede the first 10-K of the firm in the SEC data, for example, because Compustat adds the years before an initial public offering.

## How often do the items agree?

For each item, I compute the share of firm-years in which the SEC value deviates by at most 1% or 5% from Compustat. A value that is missing in the SEC data counts as a disagreement.

``` python
def agrees(item, tolerance):
  difference = (pl.col(f"{item}_sec") - pl.col(item)).abs()
  # 0.01 is USD 10,000 and matters only for values close to zero
  limit = pl.max_horizontal(pl.lit(0.01), tolerance * pl.col(item).abs())
  return (difference <= limit).fill_null(False)

agreement = pl.concat([
  comparison.filter(pl.col(item).is_not_null()).select(
    item=pl.lit(item),
    within=pl.lit(f"{tolerance:.0%}"),
    share=agrees(item, tolerance).mean(),
  ).head(1)
  for item in items + ["xopr"] for tolerance in (0.01, 0.05)
])
```

[![Dot plot with one row per item. Balance sheet totals, sales, and net income are close to 100 percent. Interest expense, cogs, and xsga are around 50 percent at a tolerance of 1 percent.](index_files/figure-html/fig-agreement-output-1.png)](index_files/figure-html/fig-agreement-output-1.png "Figure 1: Share of firm-years in which the SEC data deviate from Compustat by at most 1% or 5%. The sample contains non-financial firms on NYSE, AMEX, and Nasdaq from fiscal year 2011 to 2025. The variable xopr is the sum of cogs and xsga in Compustat.")

Figure 1: Share of firm-years in which the SEC data deviate from Compustat by at most 1% or 5%. The sample contains non-financial firms on NYSE, AMEX, and Nasdaq from fiscal year 2011 to 2025. The variable xopr is the sum of cogs and xsga in Compustat.

[Figure 1](#fig-agreement) shows three groups. Totals that firms must report agree almost always: total assets match in more than 99% of firm-years, and sales, net income, and book equity in 95% to 98%. Items with several plausible tags or components, such as debt, inventory, and cash, agree in 85% to 93%. Research and development, interest expense, receivables, and depreciation do worse, at 71% to 79%.

The third group contains items that Compustat constructs. `cogs` and `xsga` match in about half of the firm-years because Compustat reallocates costs between them. Their sum hides much of this reallocation: `xopr` is within 5% of Compustat in 83% of firm-years, compared to 69% for each of its parts.

The notes are worth the extra 26 GB. Without them, the share of firm-years within 1% of Compustat falls from 87% to 80% for long-term debt and from 85% to 72% for short-term debt.

| Fiscal years | `at` | `seq` | `sale` | `ni` | `oancf` | `xrd` | `rect` | `dltt` | `dlc` |
|:-------------|-----:|------:|-------:|-----:|--------:|------:|-------:|-------:|------:|
| 2011 to 2017 |  99% |   97% |    93% |  98% |     98% |   76% |    79% |    89% |   87% |
| 2018 to 2020 |  99% |   97% |    96% |  98% |     99% |   79% |    72% |    85% |   83% |
| 2021 to 2025 | 100% |   97% |    97% |  98% |     99% |   82% |    66% |    86% |   83% |

Table 1: Share of firm-years in which the SEC data deviate from Compustat by at most 1%, by fiscal year. The sample contains non-financial firms on NYSE, AMEX, and Nasdaq.

[Table 1](#tbl-periods) shows that the older years are as reliable as the recent ones. Sales improve from 93% to 97%. Receivables get worse, from 79% to 66%, a decline that starts with the new standard in 2018.

## Do firms end up in the same portfolio?

For many applications, the rank of a firm matters more than the exact value. I sort firms into quintiles by eight common characteristics, once with each source and separately for each fiscal year, and compare the assignments.

``` python
def characteristics(suffix=""):
  col = lambda item: pl.col(f"{item}{suffix}")
  return {
    "Size (total assets)": col("at"),
    "Book equity": col("seq"),
    "Investment": col("at") / col("at_lag") - 1,
    "Return on equity": col("ni") / col("seq"),
    "Cash flow to assets": col("oancf") / col("at"),
    "Operating profitability":
      (col("sale") - col("xopr") - col("xint").fill_null(0)) / col("seq"),
    "Gross profitability": (col("sale") - col("cogs")) / col("at"),
    "Leverage": (col("dltt") + col("dlc")) / col("at"),
  }

lagged = comparison.select(
  "gvkey", pl.col("fyear") + 1, at_lag="at", at_lag_sec="at_sec"
)
panel = (
  comparison.join(lagged, on=["gvkey", "fyear"], how="left")
  .filter((pl.col("seq") > 0) & (pl.col("seq_sec") > 0))
)

def quintile(column):
  rank = pl.col(column).rank("ordinal").over("fyear")
  return ((rank - 1) * 5 // pl.len().over("fyear")).cast(pl.Int64)

sorts = pl.concat([
  panel.select("fyear", compustat=value, sec=characteristics("_sec")[name])
  .filter(pl.col("compustat").is_finite() & pl.col("sec").is_finite())
  .with_columns(distance=(quintile("compustat") - quintile("sec")).abs())
  .select(
    characteristic=pl.lit(name),
    same=(pl.col("distance") == 0).mean(),
    neighbor=(pl.col("distance") <= 1).mean(),
    correlation=pl.corr("compustat", "sec", method="spearman"),
  ).head(1)
  for name, value in characteristics().items()
])
```

| Characteristic          | Same quintile | Same or neighboring | Rank correlation |
|:------------------------|--------------:|--------------------:|-----------------:|
| Size (total assets)     |         99.8% |              100.0% |             1.00 |
| Book equity             |         99.2% |               99.9% |             1.00 |
| Investment              |         99.4% |               99.8% |             1.00 |
| Return on equity        |         98.9% |               99.8% |             1.00 |
| Cash flow to assets     |         99.5% |               99.9% |             1.00 |
| Operating profitability |         85.1% |               97.1% |             0.94 |
| Gross profitability     |         82.0% |               95.7% |             0.90 |
| Leverage                |         83.9% |               97.1% |             0.93 |

Table 2: Quintile assignments based on SEC data and Compustat. The sample contains firm-years with positive book equity in both sources. The columns report the share of firm-years in the same quintile, the share in the same or a neighboring quintile, and the rank correlation of the characteristic across the two sources.

[Table 2](#tbl-sorts) shows that the sorting variables of the Fama and French five-factor model that rely on accounting data hold up well. Investment and book equity assign almost all firms to the same quintile. Operating profitability agrees in 85% of firm-years, and 97% of firm-years are at most one quintile apart.

Leverage is a weak spot, although 84% of firm-years stay in the same quintile. Firms use dozens of tags for their borrowings, and my rules do not catch all of them. Some manufacturers with a financing arm report debt only by segment. I add up the segments, which works for General Motors and Caterpillar in most years, but not for Paccar or for Ford before 2018. I would not use the data to study capital structure without a closer look at the debt items.

## Banks, insurers, and REITs

I repeat the comparison for financial firms and split them by SIC code.

| Item    | Banks | Brokers | Insurers | REITs |
|:--------|------:|--------:|---------:|------:|
| `at`    |   99% |     99% |     100% |   99% |
| `lt`    |   99% |     99% |     100% |   98% |
| `seq`   |   98% |     96% |      98% |   93% |
| `ni`    |   98% |     97% |      99% |   92% |
| `pi`    |   97% |     96% |      97% |   88% |
| `txt`   |   96% |     98% |      98% |   94% |
| `oancf` |   98% |     99% |      98% |   98% |
| `ch`    |   88% |     87% |      95% |   97% |
| `csho`  |   85% |     72% |      86% |   92% |
| `sale`  |   80% |     69% |      79% |   40% |
| `capx`  |   94% |     85% |      91% |     – |
| `rect`  |   86% |       – |        – |     – |
| `che`   |     – |       – |        – |   73% |
| `xint`  |     – |       – |      82% |   65% |

Table 3: Share of firm-years in which the SEC data deviate from Compustat by at most 1%. The sample contains financial firms on NYSE, AMEX, and Nasdaq from fiscal year 2011 to 2025. Banks have SIC codes from 6000 to 6199, brokers from 6200 to 6299, insurers from 6300 to 6499, and REITs 6798. A dash marks items without a rule for this type of firm.

[Table 3](#tbl-financials) shows that total assets, liabilities, equity, and net income are as reliable as for other firms. Revenues are harder: they match in about 80% of firm-years for banks and insurers, but only in 40% for REITs. A third of the REIT observations have no tag for total revenues. The dataset has no debt, depreciation, or operating costs for financial firms, because the rules above matched Compustat too rarely.

## What to keep in mind

- **Tickers change.** A firm can have different tickers over time, and 6% of the rows have none, mostly because the firm is not listed. For unlisted firms before 2021, the value can be an abbreviation of the firm name. Identify firms by `cik`.
- **The history is short.** The dataset starts in fiscal year 2011, because smaller firms only had to tag their statements from June 2011. Compustat goes back to 1950.
- **Financial firms have fewer items.** Exclude SIC codes from 6000 to 6999 and firms without a SIC code if you need the full set.
- **Filings contain errors.** Apart from share counts and a few signs, I keep the values as reported.

For teaching, prototyping, and studies of the years since 2011 that rely on size, book equity, investment, or profitability, the SEC data are a free substitute. If your results depend on debt, interest, or the split between `cogs` and `xsga`, you still need Compustat. The [dataset card](https://huggingface.co/datasets/tidy-finance/financial-statements) documents all variables.
