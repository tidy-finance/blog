I build an open dataset of annual financial statements from SEC filings that uses Compustat variable names. I instructed Opus 5.6, an AI model by Anthropic, to implement the download and to research the checks against Compustat’s documentation. The final dataset covers 13,735 firms and 90,130 firm-years from fiscal year 2011 to 2025. For non-financial US firms, total assets, book equity, sales, net income, and operating cash flow are within 1% of Compustat for 97% to 99% of firm-years. Portfolio sorts on size, investment, and return on equity assign 99% of firm-years to the same quintile as Compustat. Items for which Compustat rearranges the reported numbers, such as the cost of goods sold, match less often. The totals of banks, insurers, and real estate investment trusts (REITs) agree as well, but their costs and debt often do not.

You need neither a WRDS account nor an API key to use the data because I host them on Hugging Face:

``` python
import polars as pl

financials = pl.read_parquet(
    "hf://datasets/tidy-finance/financial-statements/financial_statements.parquet"
)
```

## From SEC filings to Compustat items

Firms tag each number in their annual report (10-K) with a concept such as `Revenues` or `InventoryNet`. The SEC publishes these tagged numbers in two collections: the [Financial Statement Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets) contain the balance sheet, income statement, and cash flow statement, and the [Financial Statement and Notes Data Sets](https://www.sec.gov/data-research/sec-markets-data/financial-statement-notes-data-sets) add the notes. Ian Gow pointed me to these collections, and his [notes on cash flows](https://iangow.github.io/notes/cash-flows/) are a good introduction.

The tags are the easy part. Firms choose among many tags for the same item, and Compustat does not simply copy what firms report. I therefore instructed Opus to research how Compustat defines each item and to implement every rule that the filings allow.

Most rules come from the [Compustat North America User’s Guide](https://sites.bu.edu/qm222projectcourse/files/2014/08/compustat_users_guide-2003.pdf) by Standard & Poor’s (S&P) of August 2003. Opus found no newer public document that defines all items. Page numbers without a document refer to Chapter 5 of this guide.

**Balance sheet**

- **Debt includes leases.** `dltt` and `dlc` contain finance leases (p. 172) and operating leases ([Ma, 2020](https://voices.uchicago.edu/yueranma/files/2017/01/lease.pdf), p. 1; [Nissim, 2022](https://www.columbia.edu/~dn75/ROU%20assets.pdf), p. 7, footnote 9). Many firms disclose them only in the notes. If the notes say that a line for debt already includes the finance leases, I do not add them again.
- **Equity includes redeemable preferred stock** (pp. 205 and 291). Firms show it between liabilities and equity.
- **Shares exclude treasury stock** (p. 42). Some firms tag the shares they issued instead of the shares outstanding, so I subtract the shares they bought back.
- **Cash excludes restricted cash** (p. 35), but `che` includes it if it is a current asset (p. 37).
- **Receivables include unbilled revenue, sales-type leases, and tax refunds** (pp. 230 and 231). Firms often report unbilled revenue separately as a contract asset.

**Income statement**

- **Sales exclude other income**, such as interest, equity income, and gains (p. 264). Tobacco, oil, rubber, and liquor companies also deduct excise taxes (p. 263).
- **Costs exclude depreciation** (p. 54). If a firm does not show depreciation as a separate line, I subtract it from `cogs`.
- **Operating costs exclude special items**, such as restructuring charges (p. 282), and nonoperating items, such as currency adjustments and idle plants (p. 179). If the income statement shows no special items, I take restructuring and acquisition costs from the notes, which Compustat reads as well ([S&P and WRDS, 2026](https://wrds-www.wharton.upenn.edu/documents/2180/WRDS_SP_Webinar_Feb_002.pdf), slides 13 and 14).
- **Each cost has its place.** `xsga` includes research, advertising, and bad debt (p. 270). Other operating expenses belong to `cogs` (p. 53), or to `xsga` if a firm shows the cost of goods sold but no selling and administrative costs (p. 270). If a firm shows no breakdown, all operating costs are `cogs`, as the guide says for nonmanufacturing firms (p. 52). If a firm with sales shows neither the cost of goods sold nor its total costs, `cogs` stays empty, because Compustat has no value for items that a firm does not report ([S&P, 2007](https://community.portfolio123.com/uploads/short-url/tHKKrq3JHjUaqym1zJrNvj0egTK.pdf), p. 45). Firms without sales have no `cogs`, because it is the cost of goods sold to customers (p. 52). Utilities have neither `xsga` (p. 271) nor `xrd` (p. 235).
- **Interest expense is gross.** Compustat adds back interest that firms capitalize, for instance, while they build a factory, and interest income if a firm shows only net interest (p. 148). Interest income, `idit`, excludes dividends (p. 150).

**Missing values**

- **Combined lines have no value.** If one line combines an item with another one, Compustat leaves the item empty ([S&P, 2007](https://community.portfolio123.com/uploads/short-url/tHKKrq3JHjUaqym1zJrNvj0egTK.pdf), p. 46). For instance, `apalch` is empty if a firm reports accrued expenses together with other liabilities (p. 4).
- **A missing line is a zero.** The SEC requires firms to show inventories, receivables, debt, and other main items if they are material ([Regulation S-X, 210.5-02](https://www.law.cornell.edu/cfr/text/17/210.5-02) and [210.5-03](https://www.law.cornell.edu/cfr/text/17/210.5-03)). If the balance sheet has no line for inventory, `invt` is therefore zero. The column `zero_items` lists these cases. `xrd` and `capx` stay empty, because S&P warns against reading missing values of these items as zeros ([S&P and WRDS, 2026](https://wrds-www.wharton.upenn.edu/documents/2179/Selected_Questions_Final_-_Answered.pdf), p. 2). A missing change in receivables, inventories, payables, or income taxes is only a zero if the balance sheet shows no change (pp. 4, 6, 137, and 156).

**Financial firms**

- **Banks.** `sale` is interest income and fees (p. 262), `cogs` is interest expense and the provision for loan losses (p. 52), and `xsga` is the cost of labor, occupancy, and equipment (p. 270). `che` includes federal funds (p. 36), `rect` is net loans (p. 230), and `invt` is loans held for sale and foreclosed real estate (p. 154). `xint` excludes the interest on deposits, because it is a part of `cogs` (p. 52).
- **Brokers.** `che` includes segregated cash and deposits at clearing houses (p. 37), and `invt` is the securities they own (p. 154).
- **REITs.** `sale` includes equity income (p. 263). The guide counts interest income as sales of finance companies (p. 263). It does not mention mortgage REITs, but they also lend money, so I treat them the same way if they show no total. `capx` excludes real estate (p. 32). The depreciation of real estate is not a part of `dp` (pp. 84 and 85), so it stays in `cogs`.

These are the main rules. The top of [`prepare_sec_financials.py`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/prepare_sec_financials.py) lists the definitions and pages of all items.

Finding the right numbers takes more than definitions. Most firms reported their sales as `SalesRevenueNet` until a new accounting standard replaced the tag in 2018, and many firms invent their own tags. Opus therefore also searches the tags for words such as `receivable` or `debt` and adds up the lines it finds in the relevant part of the statement. Nine large firms have their own list of tags because of unusual statement layouts, but the definitions are the same. Firms also report changes in working capital with the wrong sign, and I correct them if operating cash flow then adds up.

### Where I deviate from the guide

The guide is more than 20 years old and not always consistent, which requires three decisions:

- **Minority interest.** The guide counts it as a liability (p. 166), but an accounting standard moved it to equity in 2009. Today, `at` equals the sum of `lt`, `seq`, and noncontrolling interests in Compustat for more than 99% of the firm-years with redeemable noncontrolling interests. I exclude it from `lt`.
- **Items that are not available.** The guide says that Compustat has no capital expenditures for banks (p. 32), but it now has them for almost all banks. I only leave items empty for this reason if Compustat still has no value for most of these firms, such as current assets of banks (p. 59).
- **Contradictions.** Equipment of rental companies is inventory on p. 154 and property on p. 223. Advances on material purchases are inventory on p. 154 and prepaid expenses on p. 209. Other noninterest income of banks is a part of sales on p. 263 and nonoperating income on p. 178. In each case, I use the version that Compustat’s data follow: property, prepaid expenses, and sales.

I cannot implement a few rules, because the filings have no tagged numbers for them or the guide leaves the details open:

- S&P estimates current assets, current liabilities, and short-term debt for firms that do not show them (p. 25).
- Special items that recur for three years are not special anymore (p. 283).
- Unbilled revenue of fixed-price contracts is inventory (p. 154).
- Research that customers pay for is a part of `cogs` and not of `xrd` (pp. 52 and 235).
- If one line combines dry holes with abandonments, the larger part decides whether it is depreciation (pp. 85 and 271).
- `csho` includes exchangeable shares and shares of benefit trusts (pp. 42 and 43).
- `oancf` includes dividends from affiliates that firms show elsewhere (p. 183).

Following the documentation costs some fit. If I replaced missing capital expenditures with zeros, `capx` would match in 90% instead of 87% of firm-years. If I used the share counts on the cover page of the filing, `csho` would match in 94% instead of 89%, but Compustat’s definition refers to the date of the balance sheet (p. 42).

### How to get the data

The SEC allows everyone to [copy and distribute](https://www.sec.gov/privacy.htm#dissemination) the information on its website, so I can share the result. The dataset contains no Compustat values, and the SEC does not endorse it.

The ticker comes from the cover page of each filing, so it is the ticker of that time. Firms only began to tag it between 2019 and 2021. For earlier filings, I use the name of the data file, which usually starts with the ticker. I only use the number of shares on the cover page to correct share counts that are off by a factor of a thousand or a million.

Two scripts create the dataset. The first one downloads 32 GB from the SEC and asks for your name and email address, which the SEC requires for automated downloads. The second one takes about two minutes on my laptop.

``` bash
bash download_sec_files.sh sec_files
python prepare_sec_financials.py --zips sec_files/statements \
  --notes-zips sec_files/notes --note-values note_values.csv \
  --tickers sec_files/company_tickers_exchange.json
```

You find both scripts, [`download_sec_files.sh`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/download_sec_files.sh) and [`prepare_sec_financials.py`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/prepare_sec_financials.py), and [`note_values.csv`](https://github.com/tidy-finance/blog/blob/main/posts/sec-financial-statements/note_values.csv) on GitHub. The last file contains 33 values that Opus looked up in the notes of Chevron, Coca-Cola, and Nike, together with the filing of each value.

## Matching the data to Compustat

The comparison requires WRDS access. I download the same items from Compustat with the [`tidyfinance`](https://www.tidy-finance.org/chapters/the-tidyfinance-package.html) package, which reads the login from the environment variables `WRDS_USER` and `WRDS_PASSWORD`. The package applies the usual filters and keeps the last annual report of each firm and calendar year. The option `only_usd` keeps reports in US dollars. I also keep only firms that are incorporated in the US (`fic`) and listed on NYSE, AMEX, or Nasdaq. Most foreign firms file a 20-F or 40-F instead of a 10-K, so the SEC data do not contain them. The filter also drops firms such as Accenture and Medtronic, which file a 10-K but are incorporated in Ireland.

``` python
import polars as pl
import tidyfinance as tf
from plotnine import *
```

``` python
items = [
    "at",
    "act",
    "lct",
    "lt",
    "seq",
    "ch",
    "ivst",
    "che",
    "rect",
    "invt",
    "dltt",
    "dlc",
    "csho",
    "sale",
    "cogs",
    "xsga",
    "xrd",
    "oiadp",
    "xint",
    "idit",
    "pi",
    "txt",
    "ni",
    "dp",
    "dpc",
    "oancf",
    "capx",
    "recch",
    "invch",
    "apalch",
    "txach",
    "aoloch",
]

compustat = (
    tf.download_data(
        "WRDS",
        "compustat_annual",
        # Fiscal years 2011 to 2025
        start_date="2011-06-01",
        end_date="2026-05-31",
        additional_columns=["cik", "fic", "fyear", "exchg", "sich", *items],
        only_usd=True,
        quiet=True,
    )
    .filter(
        pl.col("fic") == "USA",
        pl.col("exchg").is_in([11, 12, 14]),  # NYSE, AMEX, and Nasdaq
        pl.col("at") > 0,
    )
    .drop_nulls("cik")
    .with_columns(
        pl.col("cik").cast(pl.Int64),
        sic=pl.col("sich"),
        month=pl.col("datadate").dt.strftime("%Y-%m"),
    )
    .with_columns(xopr=pl.sum_horizontal("cogs", "xsga"))
    # A few firms have several records that share one SEC identifier
    .sort("at", descending=True)
    .unique(["cik", "month"], keep="first", maintain_order=True)
)
```

Both sources contain the SEC’s firm identifier (`cik`), so I join on `cik` and the month in which the fiscal year ends. I start with non-financial firms and exclude SIC codes from 6000 to 6999 and missing codes in both sources.

``` python
is_financial = pl.col("sic").is_between(6000, 6999).fill_null(True)


def match(compustat, sec):
    return compustat.join(
        sec.with_columns(month=pl.col("datadate").dt.strftime("%Y-%m")),
        on=["cik", "month"],
        suffix="_sec",
    )


non_financial = compustat.filter(~is_financial)
comparison = match(non_financial, financials.filter(~is_financial))

print(
    f"Compustat: {non_financial.height:,} firm-years, "
    f"{non_financial['gvkey'].n_unique():,} firms"
)
print(
    f"Matched:   {comparison.height:,} firm-years, "
    f"{comparison['gvkey'].n_unique():,} firms"
)
```

    Compustat: 44,633 firm-years, 4,892 firms
    Matched:   39,313 firm-years, 4,646 firms

The SEC data cover 88% of the firm-years: 85% until 2020 and 93% afterwards. Four fifths of the missing firm-years until 2020 precede the first 10-K of the firm in the SEC data, for example, because Compustat adds the years before an initial public offering.

## How often do the items agree?

For each item, I compute the share of firm-years in which the SEC value deviates by at most 1% or 5% from Compustat. A value that is missing in the SEC data counts as a disagreement.

``` python
def agrees(item, tolerance):
    difference = (pl.col(f"{item}_sec") - pl.col(item)).abs()
    # 0.01 is USD 10,000 and matters only for values close to zero
    limit = pl.max_horizontal(pl.lit(0.01), tolerance * pl.col(item).abs())
    return (difference <= limit).fill_null(False)


agreement = pl.concat(
    [
        comparison.filter(pl.col(item).is_not_null())
        .select(
            item=pl.lit(item),
            within=pl.lit(f"{tolerance:.0%}"),
            share=agrees(item, tolerance).mean(),
        )
        .head(1)
        for item in items + ["xopr"]
        for tolerance in (0.01, 0.05)
    ]
)
```

[![Dot plot with one row per item. Balance sheet totals, sales, and net income are close to 100 percent. At a tolerance of 1 percent, cogs is at 58 percent, xsga at 52 percent, and oiadp at 51 percent.](index_files/figure-html/fig-agreement-output-1.png)](index_files/figure-html/fig-agreement-output-1.png "Figure 1: Share of firm-years in which the SEC data deviate from Compustat by at most 1% or 5%. The sample contains non-financial US firms on NYSE, AMEX, and Nasdaq from fiscal year 2011 to 2025. The variable xopr is the sum of cogs and xsga in Compustat.")

Figure 1: Share of firm-years in which the SEC data deviate from Compustat by at most 1% or 5%. The sample contains non-financial US firms on NYSE, AMEX, and Nasdaq from fiscal year 2011 to 2025. The variable xopr is the sum of cogs and xsga in Compustat.

[Figure 1](#fig-agreement) shows four groups. Totals that firms must report agree almost always: total assets match in more than 99% of firm-years, and sales, net income, and book equity in 97% to 98%. Items with several plausible tags or components, such as debt, inventory, cash, shares, and capital expenditures, agree in 87% to 95%. The changes in receivables, inventories, payables, and income taxes agree in 82% to 93%. Research and development, interest expense, receivables, and depreciation do worse, at 76% to 80%.

The last group contains items that Compustat constructs. `cogs` matches in 58%, `xsga` in 52%, and operating income in 51% of firm-years. Like Compustat, I reallocate costs between `cogs` and `xsga`, but the guide describes this reallocation with lists of examples, which leave many cases open. In 19% of firm-years, only the split differs: `xopr` is within 1% of Compustat, but `cogs` is not. At a tolerance of 5%, `xopr` matches in 88% of firm-years, compared to 73% for both `cogs` and `xsga`. Interest income matches in 63%, because I leave it empty if a firm does not show it on a line of its own. The other changes in working capital, `aoloch`, match in 58%, because they are the remainder after all other changes.

The notes are worth the extra 26 GB. Without them, the share of firm-years within 1% of Compustat falls from 91% to 84% for long-term debt and from 89% to 75% for short-term debt.

| Fiscal years | `at` | `seq` | `sale` | `ni` | `oancf` | `xrd` | `rect` | `dltt` | `dlc` |
|:-------------|-----:|------:|-------:|-----:|--------:|------:|-------:|-------:|------:|
| 2011 to 2017 |  99% |   97% |    96% |  98% |     98% |   76% |    86% |    93% |   91% |
| 2018 to 2020 | 100% |   97% |    97% |  98% |     99% |   79% |    78% |    90% |   87% |
| 2021 to 2025 | 100% |   97% |    98% |  98% |     99% |   82% |    73% |    91% |   88% |

Table 1: Share of firm-years in which the SEC data deviate from Compustat by at most 1%, by fiscal year. The sample contains non-financial US firms on NYSE, AMEX, and Nasdaq.

[Table 1](#tbl-periods) shows that the totals of the older years are as reliable as those of the recent ones. Sales improve from 96% to 98%, and research and development from 76% to 82%. Receivables get worse, from 86% to 73%, a decline that starts with the new accounting standard for revenue in 2018. Debt loses two to four percentage points at the same time.

## Do firms end up in the same portfolio?

For many applications, the rank of a firm matters more than the exact value. I use `tidyfinance` to sort firms into quintiles by eight common characteristics, once with each source and separately for each fiscal year, and compare the assignments.

``` python
def characteristics(suffix=""):
    col = lambda item: pl.col(f"{item}{suffix}")
    return {
        "Size (total assets)": col("at"),
        "Book equity": col("seq"),
        "Investment": col("at") / col("at_lag") - 1,
        "Return on equity": col("ni") / col("seq"),
        "Cash flow to assets": col("oancf") / col("at"),
        "Operating profitability": (
            col("sale") - col("xopr") - col("xint").fill_null(0)
        )
        / col("seq"),
        "Gross profitability": (col("sale") - col("cogs")) / col("at"),
        "Leverage": (col("dltt") + col("dlc")) / col("at"),
    }


lagged = comparison.select(
    "gvkey", pl.col("fyear") + 1, at_lag="at", at_lag_sec="at_sec"
)
panel = comparison.join(lagged, on=["gvkey", "fyear"], how="left").filter(
    (pl.col("seq") > 0) & (pl.col("seq_sec") > 0)
)


quintiles = tf.breakpoint_options(n_portfolios=5)


def assign_quintiles(year):
    return year.with_columns(
        tf.assign_portfolio(year, source, quintiles).alias(f"{source}_quintile")
        for source in ("compustat", "sec")
    )


sorts = pl.concat(
    [
        panel.select("fyear", compustat=value, sec=characteristics("_sec")[name])
        .filter(pl.col("compustat").is_finite() & pl.col("sec").is_finite())
        .group_by("fyear")
        .map_groups(assign_quintiles)
        .with_columns(
            distance=(pl.col("compustat_quintile") - pl.col("sec_quintile")).abs()
        )
        .select(
            characteristic=pl.lit(name),
            same=(pl.col("distance") == 0).mean(),
            neighbor=(pl.col("distance") <= 1).mean(),
            correlation=pl.corr("compustat", "sec", method="spearman"),
        )
        .head(1)
        for name, value in characteristics().items()
    ]
)
```

| Characteristic          | Same quintile | Same or neighboring | Rank correlation |
|:------------------------|--------------:|--------------------:|-----------------:|
| Size (total assets)     |         99.8% |              100.0% |             1.00 |
| Book equity             |         99.3% |              100.0% |             1.00 |
| Investment              |         99.4% |               99.9% |             1.00 |
| Return on equity        |         99.1% |               99.8% |             1.00 |
| Cash flow to assets     |         99.5% |               99.9% |             1.00 |
| Operating profitability |         89.0% |               98.5% |             0.97 |
| Gross profitability     |         87.3% |               96.8% |             0.93 |
| Leverage                |         89.7% |               98.9% |             0.98 |

Table 2: Quintile assignments based on SEC data and Compustat. The sample contains firm-years of non-financial US firms with positive book equity in both sources. The columns report the share of firm-years in the same quintile, the share in the same or a neighboring quintile, and the rank correlation of the characteristic across the two sources.

[Table 2](#tbl-sorts) shows that the sorting variables of the Fama and French five-factor model that rely on accounting data hold up well. Investment and book equity assign almost all firms to the same quintile. Operating profitability agrees in 89% of firm-years, and 99% of firm-years are at most one quintile apart. Gross profitability is the weakest characteristic at 87%, because it depends on the split between `cogs` and `xsga`.

Leverage puts 90% of firm-years in the same quintile. Until 2018, 20% of the firms have no debt, so the first breakpoint is zero or just above it. A small difference between the sources then moves all firms without debt to another quintile in one of them. Since 2019, operating leases count as debt, and 93% of firm-years agree. Debt still needs some care, because my rules do not catch all borrowings. Some manufacturers with a financing arm report debt only by segment. I add up the segments, which works for General Motors and Caterpillar in most years, but not for Paccar or for Ford before 2018. I would not use the data to study capital structure without a closer look at the debt items.

## Banks, insurers, and REITs

I repeat the comparison for financial firms and split them by SIC code.

| Item    | Banks | Brokers | Insurers | REITs |
|:--------|------:|--------:|---------:|------:|
| `at`    |   99% |    100% |     100% |   99% |
| `lt`    |   99% |    100% |     100% |   98% |
| `seq`   |   98% |     97% |      99% |   93% |
| `ni`    |   98% |     98% |      99% |   92% |
| `pi`    |   98% |     99% |      99% |   88% |
| `txt`   |   97% |     99% |      99% |   94% |
| `oancf` |   98% |     99% |      98% |   98% |
| `ch`    |   88% |     88% |      95% |   97% |
| `csho`  |   87% |     71% |      86% |   91% |
| `sale`  |   80% |     76% |      84% |   61% |
| `capx`  |   90% |     79% |      69% |   82% |
| `rect`  |   86% |     49% |      14% |   36% |
| `che`   |   65% |     40% |      19% |   33% |
| `xint`  |     – |     65% |      84% |   71% |
| `dltt`  |   13% |     41% |      48% |   40% |
| `dlc`   |   26% |     21% |      41% |   30% |
| `invt`  |   48% |     14% |       2% |    4% |
| `dp`    |   63% |     71% |      55% |     – |
| `xsga`  |   77% |       – |        – |   46% |
| `cogs`  |   82% |      7% |      17% |   21% |
| `xopr`  |   67% |     27% |      29% |   24% |

Table 3: Share of firm-years in which the SEC data deviate from Compustat by at most 1%. The sample contains financial US firms on NYSE, AMEX, and Nasdaq from fiscal year 2011 to 2025. Banks have SIC codes from 6000 to 6199, brokers from 6200 to 6299, insurers from 6300 to 6499, and REITs 6798. A dash marks items for which Compustat has a value in fewer than half of the firm-years.

[Table 3](#tbl-financials) shows that total assets, liabilities, equity, and net income are as reliable as for other firms, except that equity and net income of REITs match in only 92% to 93% of firm-years. Sales are harder: they match in 76% to 84% of firm-years for banks, brokers, and insurers, but only in 61% for REITs.

Below the totals, the match depends on whether the guide covers the type of firm. It defines the costs and loans of banks, which match in 77% to 86% of firm-years. It says little about the costs of brokers and insurers, and `cogs` matches in 7% and 17%. REITs show how much a rule can matter: without real estate, their capital expenditures are zero, which matches Compustat in 82% of firm-years. Debt matches in less than half of the firm-years for all four types.

## What to keep in mind

- **Tickers change.** A firm can have different tickers over time, and 6% of the rows have none, mostly because the firm is not listed. For unlisted firms before 2021, the value can be an abbreviation of the firm name. Identify firms by `cik`.
- **The history is short.** The dataset starts in fiscal year 2011, because smaller firms only had to tag their statements from June 2011. Compustat goes back to 1950.
- **Financial firms differ.** Exclude SIC codes from 6000 to 6999 and firms without a SIC code if you need costs, debt, or receivables.
- **Filings contain errors.** Apart from share counts and a few signs, I keep the values as reported.

For teaching, prototyping, and studies of the years since 2011 that rely on size, book equity, investment, or profitability, the SEC data are a free substitute. If your results depend on debt, interest, or the split between `cogs` and `xsga`, you still need Compustat. The [dataset card](https://huggingface.co/datasets/tidy-finance/financial-statements) documents all variables.
