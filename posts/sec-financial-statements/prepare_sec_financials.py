"""Prepare annual financial statement data for all 10-K filers.

The script reads the quarterly Financial Statement Data Sets of the SEC
(https://www.sec.gov/data-research/sec-markets-data/financial-statement-data-sets),
keeps the consolidated values of each 10-K's own fiscal year (i.e., values as
first reported), and maps XBRL tags to Compustat Fundamentals Annual names.
Monetary items and shares are in millions, as in Compustat.

Usage:
  bash download_sec_files.sh sec_files
  python prepare_sec_financials.py --zips sec_files/statements \
    --notes-zips sec_files/notes --note-values note_values.csv \
    --tickers sec_files/company_tickers_exchange.json

The statements do not contain everything. The optional Financial Statement and
Notes Data Sets add leases, capitalized interest, and other disclosures.

Sources. Every definition below follows one of these documents. All pages are the
printed ones, and those of the User's Guide refer to its Chapter 5:

  Compustat User's Guide 2003: Standard & Poor's, Compustat North America User's Guide
    https://sites.bu.edu/qm222projectcourse/files/2014/08/compustat_users_guide-2003.pdf
  Understanding the Data 2007: Standard & Poor's, Compustat Xpressfeed
    https://community.portfolio123.com/uploads/short-url/tHKKrq3JHjUaqym1zJrNvj0egTK.pdf
  S&P and WRDS 2026, Q&A: Selected Popular Questions
    https://wrds-www.wharton.upenn.edu/documents/2179/Selected_Questions_Final_-_Answered.pdf
  S&P and WRDS 2026, slides: WRDS Compustat February 2026
    https://wrds-www.wharton.upenn.edu/documents/2180/WRDS_SP_Webinar_Feb_002.pdf
  Ma 2020: Note on Operating Lease Accounting Post 2019
    https://voices.uchicago.edu/yueranma/files/2017/01/lease.pdf
  Nissim 2022a: Right-of-Use Assets
    https://www.columbia.edu/~dn75/ROU%20assets.pdf
  Nissim 2022b: Special Items: Implications for Forecasting
    http://www.columbia.edu/~dn75/Special%20Items.pdf
  EY 2026: Statement of Cash Flows, which quotes the accounting standard ASC 230
    https://www.ey.com/content/dam/ey-unified-site/ey-com/en-us/technical/accountinglink/documents/ey-frd42856-07-29-2026.pdf
  Regulation S-X: 17 CFR 210, https://www.law.cornell.edu/cfr/text/17/part-210
  Financial Statement Data Sets: the field doc in tag.txt has the official definition of
    each standard tag, https://www.sec.gov/files/financial-statement-data-sets.pdf (p. 8)

Main definitions, with pages of the Compustat User's Guide 2003 unless stated otherwise:
  sale    Net sales and other operating revenue, without equity income, interest income,
          gains, and other income (pp. 262-264), and without excise taxes for tobacco,
          liquor, oil, and rubber companies (p. 263)
  cogs    Excludes depreciation, amortization, and excise taxes (p. 54). Holds all
          operating costs of firms that do not break them down (p. 52), and otherwise
          the costs without a line of their own (pp. 52-53). Empty if a firm with sales
          shows neither the cost of goods sold nor its total costs (S&P 2007, p. 45)
  xsga    Includes research and development, exploration, advertising, bad debt, legal
          expenses, etc. (p. 270), and all other operating costs if a firm only shows
          the cost of goods sold (p. 270). Holds all operating costs of firms without
          sales, because cogs only has costs of goods sold to customers (p. 52)
  xopr    cogs + xsga (p. 184), without special items (pp. 282-283) and nonoperating
          items such as currency gains, idle plant expense, and other expense (p. 179)
  oiadp   sale - xopr - dp (p. 184)
  dp      Depreciation and amortization in the income statement, if shown there. Excludes
          accretion, software, and financing costs (pp. 84-85)
  dpc     Depreciation and amortization in the cash flow statement, including that of
          deferred charges and debt issuance costs (pp. 86-87)
  xrd     Includes purchased research and development (p. 235)
  xint    Gross interest expense, i.e., including capitalized interest, or net interest
          expense plus interest income if a firm shows no gross figure, and financing
          costs (p. 148)
  idit    Interest income without dividends and other income (p. 150)
  pi, txt, ni
          Before taxes and minority interest (p. 210), all income taxes (p. 139), and
          after minority interest but before preferred dividends (pp. 175-176)
  ch      Excludes restricted cash (p. 35)
  che     Includes current restricted cash (p. 37)
  rect    Includes revenue that is not billed yet, sales-type leases, and tax refunds
          (pp. 229-231)
  invt    Includes costs in excess of billings, current film costs of motion picture
          companies, and supplies of mining companies, but not other supplies that are a
          separate line (p. 154)
  dltt    Includes debt to affiliates (p. 171), finance leases (p. 172), and operating
          leases (Ma 2020, p. 1; Nissim 2022a, p. 7, footnote 9), as does dlc
  dlc     Short-term debt and debt due in the next 12 months (p. 74), but not trade notes
          and outstanding checks (p. 75)
  seq     Includes redeemable preferred stock (pp. 205, 291), but not the preferred
          stock of subsidiaries (pp. 173, 205)
  csho    Excludes treasury stock (p. 42)
  capx    Additions to property, plant, and equipment (pp. 31-32). Missing, and not
          zero, without such a line (S&P and WRDS 2026, Q&A, item 3 on missing values)
  oancf   Includes discontinued operations (p. 183)
  recch, invch, apalch, txach, aoloch
          Changes in receivables, inventories, payables and accrued expenses, accrued
          income taxes, and all others (pp. 4-6, 25-26, 136-137, 155). Positive values
          increase cash flow. They are missing if a line combines a part of them with other
          items, which are then in aoloch (p. 26), and if there is no line although the
          balance sheet shows a change (pp. 4-6, 137, 156)
  wcapch  The sum of these five. This is not the item of Compustat, which has no value
          for firms with a statement of cash flows (p. 300)
  tic     Ticker on the cover page of the filing, or else the current ticker

A line that combines an item with others has no value, as in Compustat (Understanding the
Data 2007, p. 46).

Financial firms (Compustat User's Guide 2003):
  Banks   sale is interest income, fees, and other revenues (pp. 262-263), cogs interest
          expense and the provision for loan losses (p. 52), xsga the costs of labor,
          occupancy, and equipment (p. 270), xint interest without that on deposits
          (pp. 52, 148), che cash, deposits at other banks, and federal funds (p. 36), rect
          net loans (p. 230), and invt assets held for sale and foreclosed real estate
          (p. 154). act, lct, idit, xrd, and apalch are not available (pp. 5, 59, 62, 150,
          235)
  Brokers che includes segregated cash and deposits at clearing houses (p. 37), and invt
          is the securities they own (p. 154)
  REITs   sale includes equity income (p. 263). Real estate held as an investment does not
          count for capx, which is thus zero (p. 32), and its depreciation is a part of
          cogs instead of dp (pp. 84-85)
  Finance companies and mortgage REITs
          sale is interest income and other revenues, if they show no total. The guide
          says so for finance companies (p. 263), but does not mention mortgage REITs,
          which also lend money
Utilities have no xsga and xrd (pp. 235, 271), and cogs holds all operating costs.

The guide is from 2003, and some of its statements no longer describe Compustat:
  - It counts minority interest as a liability (p. 166). An accounting standard made it a
    part of equity in 2009, and lt excludes it in Compustat today.
  - Items it calls unavailable for a type of firm are kept if Compustat now has values for
    most of these firms, such as oancf and capx of banks (pp. 32, 183).
The guide also contradicts itself, and I use the version that Compustat's data follow:
  - Rental companies' equipment is inventory (p. 154) or property (p. 223): property.
  - Advances for materials are inventory (p. 154) or prepaid (p. 209): prepaid.
  - Other noninterest income of banks is a part of sale (p. 263) or not (p. 178): it is.
These rules need information that the filings do not have as tagged numbers, or the guide
does not say how to apply them:
  - Estimates of act, lct, and dlc for firms without these totals (p. 25)
  - Special items that recur for three years go back to the lines they came from (p. 283)
  - Dry holes and abandonments in one line belong to the larger of the two (pp. 85, 271)
  - Unbilled revenue of fixed-price contracts is inventory and not a receivable (p. 154)
  - Research that customers pay for is cogs and not xrd (pp. 52, 235)
  - Shares of exchangeable stock and of benefit trusts count for csho (pp. 42-43)
  - Dividends from affiliates in other sections of the cash flow statement belong to oancf
    (p. 183)

Firms use hundreds of tags, among them their own. For receivables, inventories, debt,
changes in working capital, and special items, the script therefore also searches for
words in the tags, see LINE_WORDS, CHANGE_WORDS, and SPECIAL_WORDS.
"""

import argparse
import json
import shutil
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import polars as pl


def concepts_of(choices):
  """Return the set of tags in a list of tags and tuples of tags."""
  return {p for c in choices for p in (c if isinstance(c, tuple) else (c,))}


# Lines of short-term debt that firms show next to the usual ones
SHORT_DEBT_LINES = [
  "LinesOfCreditCurrent", "ConvertibleDebtCurrent", "SecuredDebtCurrent",
  "UnsecuredDebtCurrent",
  "ShortTermBankLoansAndNotesPayable", "LoansPayableToBankCurrent",
  "NotesPayableToBankCurrent", "NotesPayableRelatedPartiesClassifiedCurrent",
  "NotesAndLoansPayableCurrent", "OtherLoansPayableCurrent", "SeniorNotesCurrent",
  "OtherShortTermBorrowings", "OtherLongTermDebtCurrent",
  "NonRecourseDebtCurrent", "RecourseDebtCurrent",
  "BankOverdrafts", "FloorPlanNotesPayable", "FloorplanNotesPayable",
  "NotePayableFloorPlan",
]

# Debt that only specific projects or loans secure. Firms spell the tags differently
NONRECOURSE_DEBT = [
  "NonRecourseDebtNonCurrent", "NonRecourseDebtNoncurrent",
  "RecourseDebtNonCurrent", "RecourseDebtNoncurrent",
]

# Compustat item -> XBRL tags in order of priority. The first tag with a value
# wins. Tuples are summed over all reported parts.
TAGS = {
  # Balances that show whether income taxes, payables, and accrued expenses change (pp. 4, 137)
  "taxes_payable": [("AccruedIncomeTaxesCurrent", "TaxesPayableCurrent")],
  "payables": [(
    "AccountsPayableCurrent", "AccruedLiabilitiesCurrent",
    "AccountsPayableAndAccruedLiabilitiesCurrent", "AccountsPayableTradeCurrent",
    "OtherAccruedLiabilitiesCurrent", "EmployeeRelatedLiabilitiesCurrent",
    "AccountsPayableAndOtherAccruedLiabilitiesCurrent",
  )],
  # Revenues of finance companies (p. 263) and, by analogy, mortgage REITs
  "interest_revenue": ["InterestAndDividendIncomeOperating", "InterestIncomeOperating"],
  "noninterest_revenue": ["NoninterestIncome"],
  # What REITs own (pp. 32, 84-85)
  "real_estate": [
    "RealEstateInvestmentPropertyNet", "RealEstateInvestmentPropertyAtCost",
    "RealEstateInvestments", "RealEstateInvestmentPropertyAccumulatedDepreciation",
    "RealEstateAndAccumulatedDepreciationCarryingAmountOfLandAndBuildingsAndImprovements",
  ],
  "property": [
    "PropertyPlantAndEquipmentNet",
    "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization",
  ],
  "sale": [
    "Revenues",
    # The tag before the new revenue standard of 2018
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "RegulatedAndUnregulatedOperatingRevenue",
    "RevenueNotFromContractWithCustomer",
    "RevenueFromCollaborativeArrangementExcludingRevenueFromContractWithCustomer",
    ("SalesRevenueGoodsNet", "SalesRevenueServicesNet"),
    "OilAndGasRevenue", "OilAndGasSalesRevenue", "RevenueMineralSales",
    "ContractsRevenue", "HealthCareOrganizationRevenue", "ElectricUtilityRevenue",
  ],
  "costs_and_expenses": ["CostsAndExpenses"],
  "operating_expenses": ["OperatingExpenses"],
  "cogs_reported": [
    "CostOfRevenue",
    "CostOfGoodsAndServicesSold",
    "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
    ("CostOfGoodsSold", "CostOfServices"),
    (
      "CostOfGoodsSoldExcludingDepreciationDepletionAndAmortization",
      "CostOfServicesExcludingDepreciationDepletionAndAmortization",
    ),
    "DirectOperatingCosts",
  ],
  "xsga_reported": [
    "SellingGeneralAndAdministrativeExpense",
    (
      "SellingAndMarketingExpense",
      "MarketingAndAdvertisingExpense",
      "MarketingExpense",
      "SellingExpense",
      "GeneralAndAdministrativeExpense",
      "FulfillmentExpense",
      "TechnologyAndContentExpense",
      "TechnologyAndInfrastructureExpense",
    ),
  ],
  "rd": [
    # New products, services, and software (Compustat User's Guide 2003, p. 235).
    # First, because some firms use the general tag for acquired R&D
    "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
    "ResearchAndDevelopmentExpense",
    "TechnologyandDevelopmentExpense",
    "ResearchAndDevelopmentExpenseSoftwareExcludingAcquiredInProcessCost",
    "ProductDevelopmentExpense",
    "EngineeringAndDevelopmentExpense",
  ],
  # Purchased research and development (Compustat User's Guide 2003, pp. 132, 235)
  "acquired_rd": [(
    "ResearchAndDevelopmentInProcess",
    "ResearchAndDevelopmentInProcess1",
    "ResearchAndDevelopmentAssetAcquiredOtherThanThroughBusinessCombinationWrittenOff",
  )],
  # A part of xsga (Compustat User's Guide 2003, p. 270)
  "exploration": [(
    "ExplorationExpense", "ExplorationExpenseMining", "ExplorationCosts",
    "ExplorationAbandonmentAndImpairmentExpense", "ResultsOfOperationsDryHoleCosts",
  )],
  "operating_income": ["OperatingIncomeLoss"],
  "interest": [
    "InterestExpense",
    "InterestExpenseNonoperating",
    "InterestExpenseDebt",
    "InterestAndDebtExpense",
    "InterestExpenseOther",
    "InterestExpenseOperating",
    "FinancingInterestExpense",
    "InterestExpenseBorrowings",
    "InterestExpenseLongTermDebt",
  ],
  # All interest of a period, whether it is an expense or capitalized
  "interest_incurred": [
    # Home builders add interest to their inventory
    "RealEstateInventoryCapitalizedInterestCostsIncurred",
    "InterestCostsIncurred",
  ],
  # Interest income minus interest expense, if a firm shows no gross figures
  # (Compustat User's Guide 2003, pp. 148-149)
  "net_interest": ["InterestIncomeExpenseNet", "InterestIncomeExpenseNonoperatingNet"],
  "lease_interest": ["FinanceLeaseAndFinancingObligationInterestExpense"],
  # Added back (Compustat User's Guide 2003, p. 148; Nissim 2022a, p. 9, footnote 14)
  "capitalized_interest": [
    "InterestCostsCapitalized", "InterestPaidCapitalized",
    "InterestCostsCapitalizedAdjustment", "InterestCostsIncurredCapitalized",
    # Utilities
    "PublicUtilitiesAllowanceForFundsUsedDuringConstructionCapitalizedInterest",
  ],
  # Without dividends and other income (Compustat User's Guide 2003, p. 150)
  "idit": [
    "InvestmentIncomeInterest", "InterestIncomeOther", "InterestIncome",
    "NonoperatingInterestIncome",
  ],
  # Tags that can include dividends or other income. They only count in the statements
  # and if the label names nothing but interest, see COMBINED_LABELS
  "idit_other": [
    "InvestmentIncomeInterestAndDividend", "InterestAndDividendIncomeOperating",
    "OtherInterestAndDividendIncome", "InterestAndDividendIncomeSecuritiesOther",
    "InvestmentIncomeNet", "InterestAndOtherIncome", "InvestmentIncomeNonoperating",
    "InterestIncomeOperating", "InterestIncomeDepositsWithFinancialInstitutions",
  ],
  "pi": [
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
  ],
  # This pretax income does not include the income from equity-method investments, which
  # is a part of nonoperating income and thus of pi (Compustat User's Guide 2003,
  # pp. 178, 210)
  "pi_without_equity_income": [
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"
  ],
  "equity_income": [
    "IncomeLossFromEquityMethodInvestments",
    "IncomeLossFromEquityMethodInvestmentsNetOfTax",
  ],
  "discontinued": [
    "IncomeLossFromDiscontinuedOperationsNetOfTax",
    "IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity",
  ],
  "txt": ["IncomeTaxExpenseBenefit", "IncomeTaxExpenseBenefitContinuingOperations"],
  "ni": [
    "NetIncomeLoss",
    "IncomeLossAttributableToParent",
  ],
  # After dividends to preferred shareholders, which ni includes
  # (Compustat User's Guide 2003, p. 176)
  "ni_common": ["NetIncomeLossAvailableToCommonStockholdersBasic"],
  "preferred_dividends": [
    "PreferredStockDividendsIncomeStatementImpact",
    "PreferredStockDividendsAndOtherAdjustments",
    "DividendsPreferredStock",
  ],
  # Including the share of minority shareholders, which ni excludes
  # (Compustat User's Guide 2003, p. 175)
  "profit": ["ProfitLoss"],
  "profit_nci": ["NetIncomeLossAttributableToNoncontrollingInterest"],
  # Further amortization in the cash flow statement (Compustat User's Guide 2003,
  # p. 86). Write-offs do not count (p. 87)
  "amortization": [(
    "AmortizationOfFinancingCosts", "AmortizationOfFinancingCostsAndDiscounts",
    "CapitalizedContractCostAmortization",
    "OperatingLeaseRightOfUseAssetAmortizationExpense",
    "FinanceLeaseRightOfUseAssetAmortization",
    "AmortizationOfDeferredCharges", "OtherAmortizationOfDeferredCharges",
    "AmortizationOfDeferredSalesCommissions",
    "OperatingLeaseRightOfUseAssetAmortization", "AmortizationOfRightOfUseAssets",
    "AmortizationOfLeasedAsset",
  )],
  "depreciation": ["Depreciation"],
  "intangibles_amortization": ["AmortizationOfIntangibleAssets"],
  "adjusted_amortization": ["AdjustmentForAmortization"],
  "dpc": [
    "DepreciationDepletionAndAmortization",
    "DepreciationAmortizationAndAccretionNet",
    "DepreciationAndAmortization",
    "DepreciationAmortizationAndOther",
    "DepreciationDepletionAndAmortizationIncludingDiscontinuedOperationDepreciationandAmortization",
    (
      "Depreciation", "AmortizationOfIntangibleAssets", "OtherDepreciationAndAmortization",
      "AdjustmentForAmortization",
    ),
    "UtilitiesOperatingExpenseDepreciationAndAmortization",
    "CostOfGoodsAndServicesSoldDepreciationAndAmortization",
  ],
  # Compustat User's Guide 2003, pp. 31-32
  "capx": [
    "PaymentsToAcquirePropertyPlantAndEquipment",
    "PaymentsToAcquireProductiveAssets",
    "PurchasesOfPropertyAndEquipmentAndIntangibleAssets",
    (
      "PaymentsForCapitalImprovements",
      "PaymentsToAcquireOtherPropertyPlantAndEquipment",
      "PaymentsToAcquireMachineryAndEquipment",
    ),
    "PaymentsToAcquireWaterAndWasteWaterSystems",
    "PaymentsToAcquireOtherProductiveAssets",
    "PaymentsForCapitalExpenditures",
  ],
  # Purchases minus sales, which only count if purchases are larger
  # (Compustat User's Guide 2003, p. 32)
  "capx_net": ["PaymentsForProceedsFromProductiveAssets"],
  # Lines that firms show in addition to other property
  "capx_other": [(
    "PaymentsToAcquireEquipmentOnLease",
    "PaymentsToExploreAndDevelopOilAndGasProperties",
    "PaymentsToAcquireOilAndGasPropertyAndEquipment",
    "PaymentsToAcquireOilAndGasProperty",
    "PaymentsForConstructionInProcess", "PaymentsForFlightEquipment",
    "PaymentsForNuclearFuel",
    # Property of forest and paper companies (Compustat User's Guide 2003, pp. 24, 31)
    "PaymentsToAcquireTimberlands",
  )],
  "oancf": [
    "NetCashProvidedByUsedInOperatingActivities",
    (
      "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
      "CashProvidedByUsedInOperatingActivitiesDiscontinuedOperations",
    ),
  ],
  "at": ["Assets", "LiabilitiesAndStockholdersEquity"],
  "act": ["AssetsCurrent"],
  "lct": ["LiabilitiesCurrent"],
  "liabilities": ["Liabilities"],
  "ch": [
    "CashAndCashEquivalentsAtCarryingValue",
    "CashAndCashEquivalentsExcludingTimeDeposits",
    "CashandCashEquivalentsExcludingTimeDepositsatCarryingValue",
    "CashAndCashEquivalentsAtCarryingValueIncludingDiscontinuedOperations",
    "Cash",
  ],
  # Restricted cash is not a part of ch (Compustat User's Guide 2003, p. 35)
  "cash_total": [
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations",
  ],
  "all_restricted": [
    ("RestrictedCashCurrent", "RestrictedCashNoncurrent"),
    ("RestrictedCashAndCashEquivalentsAtCarryingValue", "RestrictedCashAndCashEquivalentsNoncurrent"),
    "RestrictedCashAndCashEquivalents", "RestrictedCash",
  ],
  # Compustat User's Guide 2003, pp. 37, 274-275
  "investments": [
    "ShortTermInvestments",
    "MarketableSecuritiesCurrent",
    (
      "AvailableForSaleSecuritiesCurrent", "TradingSecuritiesCurrent",
      "HeldToMaturitySecuritiesCurrent",
    ),
    ("AvailableForSaleSecuritiesDebtSecuritiesCurrent", "TradingSecurities"),
    "DebtSecuritiesAvailableForSaleExcludingAccruedInterestCurrent",
    "MarketableSecuritiesAndEquitySecuritiesFVNI",
    ("OtherShortTermInvestments", "MarketableSecurities"),
  ],
  "restricted_cash": [
    "RestrictedCashCurrent",
    "RestrictedCashAndCashEquivalentsAtCarryingValue",
  ],
  "cash_and_investments": ["CashCashEquivalentsAndShortTermInvestments"],
  # Compustat User's Guide 2003, pp. 229-231
  "receivables": [
    "AccountsReceivableNetCurrent",
    "ReceivablesNetCurrent",
    "AccountsNotesAndLoansReceivableNetCurrent",
    "AccountsAndOtherReceivablesNetCurrent",
    "AccountsReceivableNet",
    "AccountsReceivableGrossCurrent",
    "AccountsAndNotesReceivableNet",
  ],
  "other_receivables": [(
    "NontradeReceivablesCurrent",
    "NotesAndLoansReceivableNetCurrent",
    "IncomeTaxesReceivable",
    "OtherReceivablesNetCurrent",
    "IncomeTaxReceivable",
    "DueFromRelatedPartiesCurrent",
    "AccountsReceivableRelatedPartiesCurrent",
    "DueFromAffiliateCurrent",
    "OilAndGasJointInterestBillingReceivablesCurrent",
    # Revenue that is not billed yet
    "UnbilledReceivablesCurrent",
    "UnbilledContractsReceivable",
    "ReceivablesLongTermContractsOrPrograms",
  )],
  "contract_asset": ["ContractWithCustomerAssetNetCurrent"],
  "interest_receivable": ["InterestReceivableCurrent"],
  "other_current_assets": ["OtherAssetsCurrent", "PrepaidExpenseAndOtherAssetsCurrent"],
  # Compustat User's Guide 2003, pp. 153-154
  "invt": [
    "InventoryNet",
    "InventoryFinishedGoodsNetOfReserves",
    ("EnergyRelatedInventory", "InventoryPartsAndComponentsNetOfReserves"),
    "InventoryGross",
    "InventoryNetOfAllowancesCustomerAdvancesAndProgressBillings",
    "AirlineRelatedInventoryNet",
    "FIFOInventoryAmount",
    "PublicUtilitiesInventory",
    "RetailRelatedInventoryMerchandise",
    "InventoryRawMaterialsAndSupplies",
    "InventoryFinishedGoods", "InventoryRealEstate", "InventoryOperativeBuilders",
    ("MaterialsSuppliesAndOther", "EnergyRelatedInventoryNaturalGasInStorage"),
    "OtherInventorySupplies",
  ],
  # Prepaid expenses if they are a separate line, except for mining firms
  # (Compustat User's Guide 2003, pp. 154, 209)
  "supplies": ["Supplies"],
  # Work on contracts that exceeds the bills sent to customers
  # (Compustat User's Guide 2003, p. 154)
  "contract_costs": [
    "CostsInExcessOfBillingsOnUncompletedContractsOrProgramsExpectedToBeCollectedWithinOneYear",
    "CostsInExcessOfBillingsOnUncompletedContractsOrPrograms",
  ],
  "equity": [
    "StockholdersEquity", "PartnersCapital", "MembersEquity", "MembersCapital",
    "PartnersCapitalAttributableToParent",
  ],
  "equity_nci": [
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    "PartnersCapitalIncludingPortionAttributableToNoncontrollingInterest",
  ],
  "minority_interest": [
    "MinorityInterest", "PartnersCapitalAttributableToNoncontrollingInterest",
  ],
  # Redeemable preferred stock (Compustat User's Guide 2003, pp. 205, 207-208, 291)
  "temporary_equity": [
    "TemporaryEquityCarryingAmountAttributableToParent",
    "TemporaryEquityValueExcludingAdditionalPaidInCapital",
    "TemporaryEquityCarryingAmount",
  ],
  # Redeemable stock of subsidiaries is minority interest and not equity
  # (Compustat User's Guide 2003, pp. 173, 205)
  "redeemable_interest": [
    "RedeemableNoncontrollingInterestEquityCarryingAmount",
    "RedeemableNoncontrollingInterestEquityPreferredCarryingAmount",
  ],
  # Compustat User's Guide 2003, pp. 171-172
  "debt_long": [
    "LongTermDebtNoncurrent",
    "LongTermDebtAndCapitalLeaseObligations",
    "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
    "LongTermDebtAndFinanceLeasesNoncurrent",
    "LongTermDebtAndFinanceLease",
    (
      "LongTermNotesPayable", "LongTermLineOfCredit", "LongTermLoansPayable",
      "LongTermNotesAndLoans", "LongTermLoansFromBank", "OtherLoansPayableLongTerm",
      "ConvertibleDebtNoncurrent", "ConvertibleLongTermNotesPayable",
      "SecuredLongTermDebt", "UnsecuredLongTermDebt", "SeniorLongTermNotes",
      "NotesPayableToBankNoncurrent", "NotesPayableRelatedPartiesNoncurrent",
      "OtherLongTermDebtNoncurrent", *NONRECOURSE_DEBT,
      "SubordinatedLongTermDebt", "ConvertibleSubordinatedDebtNoncurrent",
    ),
    "LongTermDebt",
  ],
  # Compustat User's Guide 2003, pp. 74-75
  "debt_short": [
    "DebtCurrent",
    (
      "LongTermDebtCurrent",
      "LongTermDebtAndCapitalLeaseObligationsCurrent",
      "LongTermDebtAndFinanceLeasesCurrent", "LongTermDebtAndFinanceLeaseCurrent",
      "ShortTermBorrowings", "NotesAndLoansPayable", "CommercialPaper",
      "NotesPayableCurrent", "LoansPayableCurrent", "ConvertibleNotesPayableCurrent",
      *SHORT_DEBT_LINES,
    ),
    "LineOfCredit",
  ],
  "debt_maturities": ["LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"],
  # Total debt of firms that do not separate current liabilities
  "debt_total": ["DebtAndCapitalLeaseObligations"],
  # Lines that firms show next to these totals
  "debt_long_total": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"],
  "debt_long_other": [(
    "LongTermNotesPayable", "LongTermLineOfCredit", "NotesPayableRelatedPartiesNoncurrent",
    "ConvertibleDebtNoncurrent", "ConvertibleLongTermNotesPayable",
    "SubordinatedLongTermDebt", "ConvertibleSubordinatedDebtNoncurrent",
    *NONRECOURSE_DEBT,
  )],
  # Finance leases (Compustat User's Guide 2003, p. 172) and operating leases
  # (Ma 2020, p. 1; Nissim 2022a, p. 7, footnote 9)
  "leases_long": ["OperatingAndFinanceLeaseLiabilityNoncurrent", "LeaseLiabilityNoncurrent"],
  "leases_short": ["OperatingAndFinanceLeaseLiabilityCurrent", "LeaseLiabilityCurrent"],
  "operating_leases_long": [
    "OperatingLeaseLiabilityNoncurrent",
    "OperatingLeaseLiability[OtherNoncurrentLiabilities]",
  ],
  "operating_leases_short": [
    "OperatingLeaseLiabilityCurrent",
    "OperatingLeaseLiability[AccruedLiabilities]",
    "OperatingLeaseLiability[OtherCurrentLiabilities]",
  ],
  "finance_leases_long": [
    "FinanceLeaseLiabilityNoncurrent",
    "CapitalLeaseObligationsNoncurrent",
    "FinanceLeaseLiability[OtherNoncurrentLiabilities]",
  ],
  "finance_leases_short": [
    "FinanceLeaseLiabilityCurrent",
    "CapitalLeaseObligationsCurrent",
    "FinanceLeaseLiability[OtherCurrentLiabilities]",
  ],
  # Accrued income taxes are not a part of aoloch, but the change in income taxes
  # receivable or a net figure is (Compustat User's Guide 2003, pp. 26, 136)
  "txach": ["IncreaseDecreaseInAccruedIncomeTaxesPayable"],
  # Compustat User's Guide 2003, pp. 5-6
  "recch": [
    "IncreaseDecreaseInAccountsReceivable",
    "IncreaseDecreaseInReceivables",
    "IncreaseDecreaseInAccountsAndNotesReceivable",
    "IncreaseDecreaseInAccountsAndOtherReceivables",
    "IncreaseDecreaseInAccountsReceivableAndContractWithCustomerAsset",
    "IncreaseDecreaseInAccountsReceivableAndOtherOperatingAssets",
  ],
  "recch_other": [(
    "IncreaseDecreaseInOtherReceivables", "IncreaseDecreaseInFinanceReceivables",
    "IncreaseDecreaseInContractWithCustomerAsset", "IncreaseDecreaseInUnbilledReceivable",
    "IncreaseDecreaseInUnbilledReceivables", "IncreaseDecreaseInContractReceivablesNet",
    "IncreaseDecreaseInNotesReceivableCurrent", "IncreaseDecreaseInLeasingReceivables",
    "IncreaseDecreaseDueFromAffiliates",
    "IncreaseDecreaseInAccountsReceivableRelatedParties",
    "IncreaseDecreaseInDueFromRelatedParties",
    "IncreaseDecreaseInDueFromRelatedPartiesCurrent",
    "IncreaseDecreaseInDueFromAffiliatesCurrent",
    "IncreaseDecreaseInAccruedInterestReceivableNet",
    "IncreaseDecreaseInInsuranceSettlementsReceivable",
    "IncreaseDecreaseInCollaborationReceivable",
  )],
  # Compustat User's Guide 2003, p. 155
  "invch": [
    "IncreaseDecreaseInInventories",
    "IncreaseDecreaseInRetailRelatedInventories",
    "IncreaseDecreaseInInventoryForLongTermContractsOrPrograms",
    (
      "IncreaseDecreaseInFuelInventories", "IncreaseDecreaseInMaterialsAndSupplies",
      "IncreaseDecreaseInFinishedGoodsAndWorkInProcessInventories",
      "IncreaseDecreaseInRawMaterialsPackagingMaterialsAndSuppliesInventories",
    ),
  ],
  # Compustat User's Guide 2003, pp. 4-7
  "apalch": [
    "IncreaseDecreaseInAccountsPayable",
    "IncreaseDecreaseInAccountsPayableTrade",
    "IncreaseDecreaseInAccountsPayableAndAccruedLiabilities",
    "IncreaseDecreaseInOtherAccountsPayableAndAccruedLiabilities",
    "IncreaseDecreaseInAccountsPayableAndOtherOperatingLiabilities",
  ],
  "apalch_other": [(
    "IncreaseDecreaseInAccruedLiabilities",
    "IncreaseDecreaseInEmployeeRelatedLiabilities",
    "IncreaseDecreaseInOtherAccruedLiabilities",
    "IncreaseDecreaseInAccruedLiabilitiesAndOtherOperatingLiabilities",
    "IncreaseDecreaseInAccruedSalaries",
    "IncreaseDecreaseInOtherEmployeeRelatedLiabilities",
    "IncreaseDecreaseInInterestPayableNet",
    "IncreaseDecreaseInOtherAccountsPayable",
    "IncreaseDecreaseInAccountsPayableRelatedParties",
    "IncreaseDecreaseInRoyaltiesPayable",
  )],
}

# Tags that do not say whether an asset is current. They only count if their line
# is above total current assets.
CURRENT_LINES = {
  "current_restricted": [
    "RestrictedCash", "RestrictedCashAndCashEquivalents",
    "RestrictedInvestmentsCurrent", "RestrictedCashAndInvestmentsCurrent",
  ],
  "current_investments": [
    "AvailableForSaleSecuritiesDebtSecurities", "EquitySecuritiesFvNi", "Investments",
    "AvailableForSaleSecurities", "AvailableForSaleSecuritiesEquitySecuritiesCurrent",
    "CertificatesOfDepositAtCarryingValue", "TimeDepositsAtCarryingValue",
    "DebtSecuritiesCurrent", "DebtSecuritiesAvailableForSaleExcludingAccruedInterest",
    "DebtSecuritiesHeldToMaturityAmortizedCostAfterAllowanceForCreditLossCurrent",
  ],
  "current_contracts": ["ContractWithCustomerAssetNet"],
  "current_other_receivables": [
    "OtherReceivables", "InsuranceSettlementsReceivableCurrent",
  ],
}

DEBT_WORDS = (
  "debt|borrowing|notespayable|notepayable|loan|lineofcredit|linesofcredit|creditfacility|"
  "revolv|seniornote|convertiblenote|mortgage|bondspayable|debenture|commercialpaper|"
  "financingobligation|capitallease|financelease|leaseliabilit|leaseobligation|floorplan|"
  "saleoffutureroyalt|overdraft|termnote|obligationsunder|leasefinancing|marginaccount|^notes"
)
NO_DEBT_WORDS = (
  # Notes with accrued interest are debt, but not trade notes and outstanding checks
  # (Compustat User's Guide 2003, pp. 74-75)
  "^accrued|accruedliab|accruedexp|accruedcomp|^interest|compromise|notespayabletrade|"
  "tradenotes|bookoverdraft|checks|"
  "deferredtax|issuancecost|unamortized|heldforsale|discontinued|receivable|accountspayable|"
  "derivative|warrant|discount|premium|allowance|assetretire|"
  "servicing|deposits|taxe|otherthanlongtermdebt|capitalization|equity"
)
# Lines of the balance sheet by the words in their tags. Each entry has the words to
# search for, words that rule out a line, and the part of the balance sheet
LINE_WORDS = {
  "receivable_lines": (
    "receivable|unbilled|contractwithcustomerasset|contractasset|duefrom|retainage|"
    "netinvestmentin.{0,30}lease|taxrefund|refundable.{0,6}tax|recoverable.{0,6}tax",
    "operatinglease|allowance|writeoff|heldforsale|noncurrent|longterm|payable|investmentin|deferred|"
    "prepaid|inventor|cash|commodity|derivative",
    "current assets",
  ),
  "inventory_lines": (
    "inventor|materials.{0,5}supplies|spareparts|leachpad|stockpile|merchandise|"
    "rentalitemsinservice",
    "noncurrent|longterm|heldforsale|prepaid|receivable|deferred|payable|advance|deposit|"
    "accrued|reserve$",
    "current assets",
  ),
  # Motion picture companies' film costs, unless they are noncurrent and thus property
  # (pp. 154, 223)
  "film_lines": (
    "film|motionpicture|televisionprogram|distributionrights|licensedcontent|contentasset",
    "noncurrent|liabilit|payable|obligation|accrued|receivable|participation",
    "classified current assets",
  ),
  "debt_short_lines": (DEBT_WORDS, NO_DEBT_WORDS + "|noncurrent$", "current liabilities"),
  "debt_long_lines": (
    # Including debt to affiliates and officers (Compustat User's Guide 2003, pp. 171-172)
    DEBT_WORDS + "|dueto(related|affiliate|officer|other)|productionpayment|timbercontract",
    NO_DEBT_WORDS, "noncurrent liabilities",
  ),
}
# Changes in working capital in the cash flow statement, by the words in their tags. They
# add to the tags above, and include long-term receivables, inventories, and payables
# (Compustat User's Guide 2003, pp. 4-5, 155). Lines that also hold prepaid expenses or other
# items are a part of aoloch (p. 26)
CHANGE_WORDS = {
  "recch": (
    "receivable|unbilled|contractwithcustomerasset|duefrom",
    "payable|tax|inventor|prepaid|other.{0,9}assets|liabilit|deferred|fromto|toandfrom|"
    "reserve|allowance|provision",
  ),
  "invch": (
    "inventor|materialsandsupplies",
    "receivable|payable|prepaid|deferred|equipment|other.{0,9}assets|andother$|reserve",
  ),
  "apalch": (
    "payable|accrued|accrual|(sales|property|payroll|franchise|valueadded).{0,12}tax",
    # Notes payable are debt unless they are trade notes (p. 3)
    "receivable|incometax|accruedtaxes|inventor|prepaid|deferred|unearned|deposits|"
    "other.{0,18}liabilit|assets|notes?payable(current)?$|fundspayable|dividend|property.{0,4}plant",
  ),
  # Including those due after more than one year (p. 136)
  "txach": ("incometaxe?s?payable|accruedincometax", "receivable|net|accountspayable|other"),
}
# Income taxes, unless a firm shows accrued income taxes separately (pp. 4, 136)
ACCRUED_TAXES = "IncreaseDecreaseInAccruedTaxesPayable"

# Research and development that is only disclosed in the notes is a part of the
# reported costs. It counts for xrd, but must not be added to xsga.
TAGS["rd_in_costs"] = TAGS["rd"]

# Lines that are taken from the notes if the statements do not show them. All
# other tags only count if they are in the statements, because notes often
# repeat items with rounding or a different scope.
NOTE_ITEMS = [
  "receivables", "debt_short", "interest", "capitalized_interest", "idit",
  "restricted_cash", "rd_in_costs", "invt", "txt", "net_interest", "interest_incurred",
  "depreciation", "intangibles_amortization", "contract_asset", "interest_receivable",
  "debt_maturities",
  "leases_long", "leases_short", "operating_leases_long",
  "operating_leases_short", "finance_leases_long", "finance_leases_short",
]
# These items only replace others under certain conditions, see derive_items
CONDITIONAL_NOTES = [
  "net_interest", "interest_incurred", "depreciation", "intangibles_amortization",
  "debt_maturities",
]
NOTE_TAGS = ["IncomeTaxesReceivable"]
# In the notes, these tags often are a part of the debt or the whole credit facility
NOT_IN_NOTES = [
  "LineOfCredit", "AccountsReceivableGrossCurrent", "AccountsAndNotesReceivableNet",
  *SHORT_DEBT_LINES,
  # Parts of inventory
  *(concepts_of(TAGS["invt"]) - {"InventoryNet"}),
]
# Tags that name the line of the balance sheet that includes finance leases, see their
# definitions in the Financial Statement Data Sets
LEASE_LOCATIONS = {
  "FinanceLeaseLiabilityCurrentStatementOfFinancialPositionExtensibleList": "short_lease_in_debt",
  "FinanceLeaseLiabilityNoncurrentStatementOfFinancialPositionExtensibleList": "long_lease_in_debt",
}
# Upper limits for values from the notes, which sometimes have wrong units
NOTE_LIMITS = {
  "receivables": "act", "restricted_cash": "act", "invt": "act",
  # Firms include them in other current assets if the balance sheet has no line
  "contract_asset": "other_current_assets", "interest_receivable": "other_current_assets",
  "debt_short": "lct", "leases_short": "lct", "operating_leases_short": "lct",
  "finance_leases_short": "lct", "leases_long": "liabilities",
  "operating_leases_long": "liabilities", "finance_leases_long": "liabilities",
}

COSTS_WITHOUT_DEPRECIATION = [
  "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
  "CostOfGoodsSoldExcludingDepreciationDepletionAndAmortization",
  "CostOfServicesExcludingDepreciationDepletionAndAmortization",
]

# Interest that the income statement shows next to interest expense
# (Compustat User's Guide 2003, p. 148)
OTHER_INTEREST = [
  "InterestExpenseRelatedParty", "AmortizationOfDebtDiscountPremium",
  "AmortizationOfFinancingCosts", "AmortizationOfFinancingCostsAndDiscounts",
  "DebtRelatedCommitmentFeesAndDebtIssuanceCosts", "AmortizationOfDebtDiscount",
  "FinancingCosts", "FinancingCostsNet", "FinancingCost", "FinancingFees",
  "FinanceCosts", "FinanceCost",
]

# Totals and parts of depreciation and amortization in the income statement
DEPRECIATION_TOTALS = [
  "DepreciationDepletionAndAmortization",
  "DepreciationAndAmortization",
  "DepreciationAmortizationAndAccretionNet",
  "UtilitiesOperatingExpenseDepreciationAndAmortization",
]
DEPRECIATION_PARTS = [
  "Depreciation",
  "AmortizationOfIntangibleAssets",
  "AmortizationOfIntangibleAssetsNotAssociatedWithSingleFunction",
  "AmortizationOfAcquisitionRelatedIntangibles",  # AMD, below cost of sales
  "AmortizationOfAcquisitionRelatedIntangibles_Opex",
  # Assets that the firm leases to others, and depletion
  "OperatingLeasesIncomeStatementDepreciationExpenseOnPropertySubjectToOrHeldForLease",
  "Depletion", "DepletionOfOilAndGasProperties",
]
# Income statement lines that Compustat reports as special items (Compustat User's Guide 2003,
# pp. 282-283): acquisitions (p. 9), goodwill (p. 131), purchased research (p. 132),
# restructuring (p. 239), settlements (p. 273), and other write-downs (p. 302). See also
# Nissim 2022b, pp. 29-30. Write-downs of oil and gas properties are cogs (p. 53)
SPECIAL_COSTS = [
  "RestructuringCharges",
  "RestructuringSettlementAndImpairmentProvisions",
  "RestructuringCostsAndAssetImpairmentCharges",
  "RestructuringChargesAndAcquisitionRelatedCosts",
  "SeveranceCosts1",
  "GoodwillImpairmentLoss",
  "AssetImpairmentCharges",
  "ImpairmentOfLongLivedAssetsHeldForUse",
  "GoodwillAndIntangibleAssetImpairment",
  "ImpairmentOfIntangibleAssetsExcludingGoodwill",
  "ImpairmentOfIntangibleAssetsFinitelived",
  "OperatingLeaseImpairmentLoss",
  "TangibleAssetImpairmentCharges",
  "BusinessCombinationAcquisitionRelatedCosts",
  "LitigationSettlementExpense",
  "BusinessCombinationContingentConsiderationArrangementsChangeInAmountOfContingentConsiderationLiability1",
  "ResearchAndDevelopmentInProcess",
  "ResearchAndDevelopmentAssetAcquiredOtherThanThroughBusinessCombinationWrittenOff",
  "RestructuringCosts",
  "RestructuringAndRelatedCostIncurredCost",
  "RestructuringAndOtherCharges",
  "OtherRestructuringCosts",
  "BusinessExitCosts1",
  "BusinessCombinationIntegrationRelatedCosts",
  "BusinessCombinationAcquisitionAndIntegrationRelatedCosts",
  "AcquisitionCosts",
  "ImpairmentOfIntangibleAssetsIndefinitelivedExcludingGoodwill",
  "ImpairmentOfLongLivedAssetsToBeDisposedOf",
  "OtherAssetImpairmentCharges",
  "SpecialCharges",
  "OtherNonrecurringExpense",
  "InventoryWriteDown",
  # Nonoperating expenses (p. 179)
  "OtherExpenses", "OtherExpense", "OtherNonoperatingExpense",
]
# Gains and losses (Compustat User's Guide 2003, pp. 125, 264, 282), and lines that Compustat
# reports as nonoperating income (pp. 178-179)
SPECIAL_GAINS = [
  "GainLossOnDispositionOfAssets1",
  "GainLossOnDispositionOfAssets",
  "GainLossOnSaleOfPropertyPlantEquipment",
  "GainLossOnSaleOfBusiness",
  "GainLossRelatedToLitigationSettlement",
  "GainLossOnSalesOfAssetsAndAssetImpairmentCharges",
  "GainLossOnDispositionOfProperty",
  "GainLossOnSaleOfProperties",
  "InsuranceRecoveries",
  "GainLossOnDispositionOfIntangibleAssets",
  "GainLossOnTerminationOfLease",
  "OtherOperatingIncomeExpenseNet",
  "OtherOperatingIncome",
  "OtherIncome", "OtherNonoperatingIncome", "OtherNonoperatingIncomeExpense",
  "OtherNonrecurringIncomeExpense", "OtherNonrecurringIncome",
  "IncomeLossFromEquityMethodInvestments",
]
# Firms also use their own tags for special items. The closing costs of stores and
# restaurants are a part of xsga (Compustat User's Guide 2003, pp. 239, 270)
SPECIAL_WORDS = (
  "impair|restruct|severance|acquisitionrelated|integration|merger|transactioncost|"
  "litigation|settlement|exitcost|closure|specialcharge|unusual|reorganization|"
  "gainon|gainloss|gainsloss|lossgain|losson|lossesgain|divest|contingentconsideration|"
  "separationcost|"
  "spinoff|casualty|terminationfee|writeoff|writedown|relocation|movingexpense|nonrecurring|"
  "disaster|hurricane|storm|flood|wildfire|extinguish|"
  # Nonoperating income and expenses
  "idleplant|idlefacilit|idled|miscellaneous|foreigncurrency|foreignexchange|exchangegain|"
  "exchangeloss"
)
NO_SPECIAL_WORDS = (
  "amortiz|depreciat|total|expensesand|before|excluding|loanloss|doubtful|"
  "derivative|revenue|commodity|hedg|comprehensive|"
  "oilandgas|oilgas|(store|restaurant).{0,9}clos|clos.{0,9}(store|restaurant)"
)
# Lines of the income statement that are a part of xsga (Compustat User's Guide 2003, p. 270)
XSGA_WORDS = (
  "advertis|marketing|doubtful|baddebt|creditloss|commission|legal|professional|"
  "preopening|storeopening|openingcost|(store|restaurant).{0,9}clos|"
  "clos.{0,9}(store|restaurant)|engineering|dryhole|geolog|directors|strike|"
  "corporateexp|corporategeneral|corporateoverhead|delivery|freightout"
)
NO_XSGA_WORDS = "revenue|income|costof|amortiz|depreciat|research|total|gain|impair|expensesand"
# Only if they are below gross profit (pp. 53, 270)
LABOR_WORDS = "^(labor|salar|wages|compensation|employee|sharebased|stockbased|allocatedshare)"
# Only for retail companies (pp. 54, 270)
RENT_WORDS = "^(rent|lease|operatinglease|occupancy).{0,24}(expense|costs?|net)$"
OPERATING_LABELS = (
  "revenue|sales|selling|administrative|operating expenses|operating costs|cost of"
)
# Total costs, for firms without a line for operating income
COST_TOTALS = ["CostsAndExpenses", "BenefitsLossesAndExpenses"]
# Lines within total revenues that are not a part of sale (Compustat User's Guide 2003, p. 264)
NOT_SALES = (
  "^(IncomeLossFromEquityMethodInvestments|InvestmentIncome|InterestAndOtherIncome|"
  "InterestIncomeOther|InterestIncome$|OtherIncome|OtherNonoperatingIncome|"
  "NonoperatingIncomeExpense|MiscellaneousIncome|Gains?(Loss)?(es)?On.*(Sale|Dispos))"
)
# Excise taxes are not a part of sale and cogs for tobacco, liquor, oil, and rubber
# companies (Compustat User's Guide 2003, pp. 54, 263)
EXCISE_TAXES = [
  "ExciseAndSalesTaxes", "ExciseTaxes", "ExciseTax", "ExciseTaxExpense", "FederalExciseTax",
]
EXCISE_SIC = [
  (1311, 1311), (2080, 2085), (2100, 2199), (2900, 2999), (3000, 3099), (5170, 5172),
  (5180, 5182), (5500, 5500),
]

# If the income statement has no line for special items, other costs include those that
# firms disclose in the notes, which the analysts of Compustat also read (S&P and WRDS
# 2026, slide 13; Nissim 2022b, p. 8, footnote 5). The largest value of each group counts.
# Severance that is a part of xsga stays there (Compustat User's Guide 2003, p. 270)
HIDDEN_COSTS = {
  "restructuring": [
    "RestructuringCharges", "RestructuringCosts",
    "RestructuringAndRelatedCostIncurredCost",
    "RestructuringCostsAndAssetImpairmentCharges",
    "RestructuringSettlementAndImpairmentProvisions",
  ],
  "acquisitions": [
    "BusinessCombinationAcquisitionRelatedCosts",
    "BusinessAcquisitionCostOfAcquiredEntityTransactionCosts",
    "BusinessCombinationIntegrationRelatedCosts",
  ],
}
SPECIAL_LINES = (
  "(?i)impair|restruct|severance|acquisitionrelated|integration|mergerrelated|"
  "litigationsettle|businessexit|specialcharge|unusual"
)

# Working capital: totals, and lines with an IncreaseDecrease tag that are none
CHANGE_TOTALS = [
  "IncreaseDecreaseInOperatingCapital",
  "IncreaseDecreaseInOperatingWorkingCapital",
  "IncreaseDecreaseinOperatingWorkingCapital",
]
NOT_WORKING_CAPITAL = [
  "IncreaseDecreaseInEquitySecuritiesFvNi",
  "IncreaseDecreaseInDeferredIncomeTaxes",
]

# Firms with a layout of the statements that the general tags do not capture
FIRM_TAGS = {
  93410: {  # CVX: sales without equity income, all operating costs
    "sale": ["RevenueFromContractWithCustomerExcludingAssessedTax"],
    "cogs_reported": [
      ("CostOfGoodsAndServicesSold", "OperatingCostsAndExpenses", "TaxesOther"),
    ],
  },
  34088: {  # XOM: as CVX
    "sale": [
      "Revenues[ProductOrService=SalesAndOtherOperatingRevenue;]",
      "RevenueFromContractWithCustomerExcludingAssessedTax",
    ],
    "cogs_reported": [
      ("CrudeOilAndProductPurchases", "ProductionAndManufacturingExpenses", "TaxesOther"),
    ],
  },
  1543151: {  # UBER: costs of operations are a separate line
    "cogs_reported": [(
      "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
      "OperationsAndSupportExpense",
    )],
  },
  829224: {  # SBUX: costs of stores are a separate line
    "cogs_reported": [(
      "ProductionAndDistributionCosts", "StoreOperatingExpenses",
      "OtherCostAndExpenseOperating",
    )],
  },
  1744489: {  # DIS: products and services without a total; film costs
    "cogs_reported": [(
      "CostOfGoodsAndServicesSold[ProductOrService=Product;]",
      "CostOfGoodsAndServicesSold[ProductOrService=Service;]",
    )],
    "invt": [("InventoryNet", "LicensedContentCostsAndAdvances")],
    "invch": [("IncreaseDecreaseInInventories", "IncreaseDecreaseInFilmCosts1")],
  },
  18230: {  # CAT: debt of the industrial and the financing business
    "debt_long": [
      (
        "LongTermDebtDueAfterOneYearMachineryEnergyTransNoncurrent",
        "LongTermDebtDueAfterOneYearFinancialProducts",
      ),
      "LongTermDebtAndCapitalLeaseObligations",
    ],
    "debt_short": [
      (
        "ShorttermBorrowingsMachineryEnergyandTransportation",
        "ShortTermBorrowingsFinancialProducts",
        "LongtermDebtDuewithinOneYearMachineryEnergyandTransportation",
        "LongTermDebtDueWithinOneYearFinancialProducts",
      ),
      ("ShortTermBorrowings", "LongTermDebtAndCapitalLeaseObligationsCurrent"),
    ],
  },
  723612: {  # CAR: debt that finances the vehicles
    "debt_long": [(
      "LongTermDebtNoncurrent", "Debt", "DebtDueToRelatedParty",
      "DebtDueToAvisBudgetRentalCarFundingAesopLlcRelatedParty",
    )],
  },
  1403161: {  # V: current investment securities; interest is a net expense
    "investments": ["Investments"],
    "interest": ["InterestExpense", "InterestExpenseNonoperating", "InterestIncomeExpenseNet"],
  },
  1065280: {  # NFLX: trade receivables are only in the notes, with this tag
    "receivables": ["TradeReceivablesHeldForSaleAmount"],
  },
}
# "All other items - net", which XOM shows below the working capital changes
FIRM_NOT_WORKING_CAPITAL = {34088: ["IncreaseDecreaseInOtherOperatingCapitalNet"]}
# Filings that report all changes in assets with the wrong sign, although the
# cash flow statement does not reveal it: TSLA's 10-K for 2021
WRONG_ASSET_SIGNS = ["0000950170-22-000796"]

# The SEC assigns the ticker to the holding company that succeeded XOM in 2026
FORMER_TICKERS = {34088: "XOM"}

KEYS = [
  "tic", "cik", "conm", "sic", "datadate", "fyear", "form", "accession_no",
  "filing_date", "curcd",
]
ITEMS = [
  "sale", "cogs", "xsga", "xopr", "xrd", "oiadp", "xint", "idit", "pi", "txt",
  "ni", "dp", "dpc", "capx", "oancf", "recch", "invch", "apalch", "aoloch",
  "wcapch", "txach", "at", "act", "lct", "lt", "ch", "ivst", "che", "rect", "invt",
  "seq", "dltt", "dlc", "csho",
]
# Items that the guide does not define for some types of firms, as far as Compustat still
# has no value for most of them (Compustat User's Guide 2003, pp. 5, 59, 62, 150, 235)
NOT_AVAILABLE = {"bank": ["act", "lct", "apalch", "idit", "xrd"]}
# Tags for financial firms (Compustat User's Guide 2003)
FINANCIAL_TAGS = {
  # Interest income, fees, and other revenues before interest expense (pp. 262-263)
  "bank_income": ["InterestAndDividendIncomeOperating", "InterestIncomeOperating"],
  "bank_other_income": ["NoninterestIncome"],
  "bank_net_revenues": ["RevenuesNetOfInterestExpense"],
  # Interest expense and the provision for loan losses are cogs (p. 52)
  "bank_interest": ["InterestExpense", "InterestExpenseOperating"],
  "bank_deposit_interest": ["InterestExpenseDeposits"],
  "bank_provision": [
    "ProvisionForLoanAndLeaseLosses", "ProvisionForLoanLossesExpensed",
    "ProvisionForLoanLeaseAndOtherLosses",
    "FinancingReceivableExcludingAccruedInterestCreditLossExpenseReversal",
    "FinancingReceivableCreditLossExpenseReversal", "ProvisionForCreditLosses",
    "CreditLossExpenseReversal", "ProvisionForOtherCreditLosses",
  ],
  # Labor, occupancy and equipment, and related expenses are xsga (p. 270)
  "bank_xsga": [(
    "LaborAndRelatedExpense", "OccupancyNet", "EquipmentExpense",
    "OccupancyAndEquipmentExpense",
  )],
  "bank_ch": ["CashAndDueFromBanks", "CashAndCashEquivalentsAtCarryingValue"],
  # che also has deposits at other banks and federal funds (p. 36)
  "bank_deposits": [
    "InterestBearingDepositsInBanks", "InterestBearingDepositsInBanksAndOtherFinancialInstitutions",
    "OtherInterestEarningAssets",
  ],
  "bank_funds": [
    "FederalFundsSoldAndSecuritiesPurchasedUnderAgreementsToResell", "FederalFundsSold",
  ],
  # Loans after the allowance for losses (p. 230)
  "bank_rect": [
    "LoansAndLeasesReceivableNetReportedAmount",
    "FinancingReceivableExcludingAccruedInterestAfterAllowanceForCreditLoss",
    "NotesReceivableNet", "LoansReceivableNet",
    "LoansAndLeasesReceivableNetReportedAmountCoveredAndNotCovered",
  ],
  # Assets held for sale and other real estate owned (p. 154)
  "bank_held_for_sale": [
    "LoansReceivableHeldForSaleNet", "LoansReceivableHeldForSaleNetNotPartOfDisposalGroup",
    "LoansReceivableHeldForSaleAmount", "LoansHeldForSaleMortgages",
    "MortgagesHeldForSaleFairValueDisclosure", "LoansHeldForSaleFairValueDisclosure",
  ],
  "bank_real_estate": [
    "OtherRealEstateAndForeclosedAssets", "RealEstateAcquiredThroughForeclosure",
    "OtherRealEstate", "ForeclosedAssets",
  ],
  "bank_debt_long": [(
    "FederalHomeLoanBankAdvancesLongTerm", "LongtermFederalHomeLoanBankAdvancesNoncurrent",
    "SubordinatedDebt", "SubordinatedLongTermDebt", "JuniorSubordinatedNotes",
    "JuniorSubordinatedDebentureOwedToUnconsolidatedSubsidiaryTrust",
    "JuniorSubordinatedDebentureOwedToUnconsolidatedSubsidiaryTrustNoncurrent",
  )],
  "bank_debt_short": [(
    "ShortTermBorrowings", "FederalHomeLoanBankAdvancesShortTerm", "OtherShortTermBorrowings",
    "FederalFundsPurchasedAndSecuritiesSoldUnderAgreementsToRepurchase",
    "SecuritiesSoldUnderAgreementsToRepurchase", "FederalFundsPurchased", "CommercialPaper",
  )],
  # Cash segregated under federal regulations and deposits at clearing houses (p. 37)
  "broker_segregated": [(
    "CashAndSecuritiesSegregatedUnderFederalAndOtherRegulations",
    "CashSegregatedUnderFederalAndOtherRegulations",
    "CashSegregatedUnderCommodityExchangeActRegulation", "CashSegregatedUnderOtherRegulations",
    "DepositsWithClearingOrganizationsAndOthersSecurities",
    "GoodFaithAndMarginDepositsWithBrokerDealers", "MarginDepositAssets",
  )],
  # Securities and commodities of brokerage firms (p. 154)
  "broker_securities": [
    "FinancialInstrumentsOwnedAtFairValue", "TradingSecurities",
    "FinancialInstrumentsOwnedPrincipalInvestmentsAtFairValue", "SecuritiesOwned",
  ],
}
SHARE_TAGS = ["CommonStockSharesOutstanding", "SharesOutstanding"]

# Lines that combine an item with others, by the words in the label. Compustat has no
# value in this case (Understanding the Data 2007, p. 46; Compustat User's Guide 2003,
# pp. 5, 32, 85, 150). Changes in working capital are then a part of aoloch (p. 26)
COMBINED_LABELS = [
  (
    [*TAGS["idit"], *TAGS["idit_other"]],
    r"dividend|other|investment income|income from invest|\bnet\b|gain|expense|miscell",
  ),
  (["DepreciationAmortizationAndAccretionNet"], "accretion"),
  (
    [
      "PaymentsToAcquireProductiveAssets",
      "PurchasesOfPropertyAndEquipmentAndIntangibleAssets",
    ],
    "intangible|software",
  ),
]
# The changes in receivables and payables are missing if a line combines a part of them with
# others (Compustat User's Guide 2003, pp. 4-5, 137, 156). By the label: words, and words for others
COMBINED_CHANGES = {
  "recch": ("receivable", "other (current )?assets|prepaid|inventor|payable|liabilit"),
  "apalch": (
    "accrued (expense|liabilit|and other)|accruals|accounts payable|payables",
    r"other ((current|noncurrent|non-current|long-term|operating) )*liabilit|deferred|"
    r"unearned|income tax|and other$|receivable",
  ),
  # p. 156
  "invch": ("inventor", "receivable|prepaid|other (current |operating )?assets|payable"),
  # p. 137
  "txach": (
    "^[^d]*income tax", "accounts payable|accrued (expense|liabilit)|other|prepaid|receivable"
  ),
}


# Debt that a firm only reports by line of business, such as cars and financing, or
# separately for related parties and others
DEBT_ITEMS = ["debt_long", "debt_short", "debt_total"]
DEBT_PARTS = (
  r"^(Business(?:Segments|Sectors|Group)|ProductOrService|"
  r"RelatedPartyTransactionsByRelatedParty)=([^;]+);"
  r"(?:ConsolidationItems=OperatingSegments;)?$"
)


def concepts(tags):
  """Return the set of all tags used in a dictionary such as TAGS."""
  return set().union(*map(concepts_of, tags.values()))


def scan(path):
  return pl.scan_csv(
    path, separator="\t", quote_char=None, infer_schema=False,
    # Some investment funds use tabs inside text fields
    truncate_ragged_lines=True,
  )


def unpack(path, names, folder):
  """Unpack tables of an archive, because they do not fit well into memory."""
  with zipfile.ZipFile(path) as archive:
    for name in names:
      with archive.open(name) as source, open(Path(folder) / name, "wb") as target:
        shutil.copyfileobj(source, target, 1 << 22)


def for_each(extract, folder, pattern):
  """Process three archives at a time, with up to 15 GB of temporary files."""
  with ThreadPoolExecutor(3) as pool:
    list(pool.map(extract, sorted(Path(folder).glob(pattern))))


def read_statements(folder, cache):
  """Extract the current-year facts of all 10-Ks from the quarterly archives."""
  segment_tags = {
    c.split("[")[0]
    for tags in FIRM_TAGS.values() for c in concepts(tags) if "[" in c
  }
  debt_tags = list(concepts({k: TAGS[k] for k in DEBT_ITEMS}))
  names = ["sub", "num", "pre", "tag"]

  def extract(path):
    if (cache / f"{path.stem}_tag.parquet").exists():
      return
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
      unpack(path, [f"{n}.txt" for n in names], tmp)
      table = {n: scan(f"{tmp}/{n}.txt") for n in names}
      sub = table["sub"].filter(pl.col("form") == "10-K").collect()
      num = (
        table["num"]
        .join(sub.lazy().select("adsh", "cik", "period"), on="adsh")
        .filter(
          (pl.col("ddate") == pl.col("period"))
          & pl.col("qtrs").is_in(["0", "4"])
          & pl.col("coreg").is_null()
          & (
            pl.col("segments").is_null()
            | pl.col("tag").is_in(SHARE_TAGS)
            | (
              pl.col("tag").is_in(debt_tags)
              & pl.col("segments").str.contains(DEBT_PARTS)
            )
            | (
              pl.col("tag").is_in(list(segment_tags))
              & pl.col("cik").is_in([str(c) for c in FIRM_TAGS])
            )
          )
        )
        .select(
          "adsh", "tag", "version", "qtrs", "uom", "segments",
          pl.col("value").cast(pl.Float64, strict=False),
        )
        .drop_nulls("value")
        .collect(engine="streaming")
      )
      pre = (
        table["pre"]
        .join(sub.lazy(), on="adsh", how="semi")
        .filter(pl.col("stmt").is_in(["IS", "BS", "CF", "CI"]) & (pl.col("inpth") == "0"))
        .select("adsh", "stmt", pl.col("line").cast(pl.Int64), "tag", "version", "plabel")
        .collect(engine="streaming")
      )
      tag = (
        table["tag"].select("tag", "version", "crdr")
        .join(num.lazy(), on=["tag", "version"], how="semi").collect()
      )
    for name, df in zip(names, (sub, num, pre, tag)):
      df.write_parquet(cache / f"{path.stem}_{name}.parquet")

  for_each(extract, folder, "*.zip")
  return {
    n: pl.concat(
      [pl.read_parquet(p) for p in sorted(cache.glob(f"20??q?_{n}.parquet"))],
      how="diagonal",
    )
    for n in names
  }


def read_notes(folder, cache, sub):
  """Extract the tags in NOTE_ITEMS and NOTE_TAGS from the notes archives."""
  tags = concepts({k: TAGS[k] for k in NOTE_ITEMS}) | set(NOTE_TAGS) | concepts(
    {k: [tuple(v)] for k, v in HIDDEN_COSTS.items()}
  )
  for firm in FIRM_TAGS.values():
    tags |= concepts({k: v for k, v in firm.items() if k in NOTE_ITEMS})
  tags = {t.split("[")[0] for t in tags}
  filings = sub.lazy().select("adsh", "period")

  def extract(path):
    if (cache / f"{path.stem}.parquet").exists():
      return
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
      unpack(path, ["num.tsv", "dim.tsv"], tmp)
      num = (
        scan(f"{tmp}/num.tsv")
        .filter(
          pl.col("tag").is_in(list(tags))
          & pl.col("qtrs").is_in(["0", "4"])
          & pl.col("coreg").is_null()
        )
        .join(filings, on="adsh")
        .filter(pl.col("ddate") == pl.col("period"))
        .join(scan(f"{tmp}/dim.tsv").select(dimh="dimhash", segments="segments"), on="dimh", how="left")
        .select(
          "adsh", "tag", "uom", "segments",
          pl.col("value").cast(pl.Float64, strict=False),
        )
        .drop_nulls("value")
        .collect(engine="streaming")
      )
    num.write_parquet(cache / f"{path.stem}.parquet")

  for_each(extract, folder, "*_notes.zip")
  return pl.concat([pl.read_parquet(p) for p in sorted(cache.glob("*_notes.parquet"))])


def read_cover_pages(folder, cache, sub):
  """Extract trading symbols, share counts, and the location of finance leases."""
  texts = ["TradingSymbol", "Security12bTitle"]
  filings = sub.lazy().select("adsh", "period")

  def extract(path):
    target = cache / f"{path.stem.removesuffix('_notes')}_cover.parquet"
    if target.exists():
      return
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
      unpack(path, ["num.tsv", "txt.tsv"], tmp)
      parts = [
        scan(f"{tmp}/{name}.tsv").filter(pl.col("tag").is_in(tags + list(LEASE_LOCATIONS)))
        .join(filings, on="adsh")
        .filter(~pl.col("tag").is_in(list(LEASE_LOCATIONS)) | (pl.col("ddate") == pl.col("period")))
        .select("adsh", "tag", "dimh", "value").collect(engine="streaming")
        for name, tags in (("num", ["EntityCommonStockSharesOutstanding"]), ("txt", texts))
      ]
    pl.concat(parts).unique().write_parquet(target)

  for_each(extract, folder, "*_notes.zip")
  return pl.concat([pl.read_parquet(p) for p in sorted(cache.glob("*_cover.parquet"))]).unique()


def lease_locations(cover):
  """Finance leases that are a part of a line for debt, according to the notes."""
  line = pl.col("value").str.extract(r"(\w+)\W*$")
  return (
    cover.filter(pl.col("tag").is_in(list(LEASE_LOCATIONS)))
    .with_columns(
      name=pl.col("tag").replace_strict(LEASE_LOCATIONS),
      in_debt=line.str.contains("(?i)debt|borrow|notespayable|loan"),
    )
    .group_by("adsh").agg(
      pl.when((pl.col("name") == name).any())
      .then(pl.col("in_debt").filter(pl.col("name") == name).any()).alias(name)
      for name in LEASE_LOCATIONS.values()
    )
  )


def cover_tickers(cover):
  """Ticker of the common stock on the cover page of each filing."""
  symbol = (
    pl.col("symbol").str.strip_chars().str.to_uppercase()
    .str.replace(r"^.*:\s*", "").str.replace_all(r"[./ ]+", "-")
  )
  title = pl.col("title").fill_null("").str.to_lowercase()
  securities = (
    cover.filter(pl.col("tag") == "TradingSymbol").select("adsh", "dimh", symbol="value")
    .join(
      cover.filter(pl.col("tag") == "Security12bTitle").select("adsh", "dimh", title="value")
      .sort("title").unique(["adsh", "dimh"], keep="first"),
      on=["adsh", "dimh"], how="left",
    )
    .with_columns(symbol=symbol)
    .filter(
      pl.col("symbol").str.contains(r"^[A-Z]{1,5}(-[A-Z]{1,2})?$")
      & ~pl.col("symbol").is_in(["NONE", "NA", "N-A", "NULL"])
    )
    .with_columns(
      other=title.str.contains(r"warrant|right|preferred|notes|debenture|bond|\bunits?, each|% "),
      common=title.str.contains("common|ordinary|class a|units|shares"),
    )
  )
  return (
    securities.sort(
      "adsh", "other", "common", pl.col("symbol").str.len_chars(), "symbol",
      descending=[False, False, True, False, False],
    )
    .unique("adsh", keep="first", maintain_order=True)
    .select("adsh", cover_ticker="symbol")
  )


def cover_shares(cover):
  """Shares outstanding on the cover page, summed over share classes."""
  counts = (
    cover.filter(pl.col("tag") == "EntityCommonStockSharesOutstanding")
    .with_columns(pl.col("value").cast(pl.Float64, strict=False))
    .filter(pl.col("value") > 0)
    .with_columns(is_total=pl.col("dimh") == "0x00000000")
  )
  return counts.group_by("adsh").agg(
    total=pl.col("value").filter(pl.col("is_total")).max(),
    classes=pl.col("value").filter(~pl.col("is_total")).sum(),
  ).select("adsh", cover_shares=pl.coalesce("total", "classes"))


def correct_shares(df):
  """Subtract treasury stock, and correct units of thousands or millions.

  Compustat excludes treasury stock (Compustat User's Guide 2003, p. 42). The number of
  shares on the cover page is from a later date, so it only helps to find errors.
  """
  distance = lambda c: (pl.col(c) / pl.col("cover_shares")).log().abs()
  is_issued = (pl.col("csho") / pl.col("issued") - 1).abs() < 0.001
  same = ((pl.col("reported_shares") / pl.col("issued") - 1).abs() < 0.001).fill_null(False)
  # The statement of equity often shows the shares issued, which include treasury stock
  use_net = is_issued & (pl.col("net_shares") > 0) & (
    ~same | (distance("net_shares") < distance("issued"))
  )
  df = df.with_columns(
    csho=pl.when(use_net.fill_null(False)).then(pl.col("net_shares")).otherwise(pl.col("csho"))
  )
  df = df.with_columns(
    csho=pl.when((distance("reported_shares") + 0.02 < distance("csho")).fill_null(False))
    .then(pl.col("reported_shares")).otherwise(pl.col("csho"))
  )
  thousands = (pl.col("csho") / pl.col("cover_shares")).log(1000)
  power = thousands.round()
  wrong_unit = (power != 0) & ((thousands - power).abs() < 0.1)
  return df.with_columns(
    csho=pl.when(wrong_unit).then(pl.col("csho") / pl.lit(1000.0).pow(power))
    .otherwise(pl.col("csho"))
  )


def select_filings(tables):
  """Keep one 10-K per firm and fiscal year."""
  assets = tables["num"].filter(
    pl.col("tag").is_in(TAGS["at"]) & pl.col("segments").is_null() & (pl.col("value") > 0)
  )
  currency = assets.group_by("adsh").agg(curcd=pl.col("uom").sort().last())
  period = pl.col("datadate")
  return (
    tables["sub"]
    .unique("adsh")
    .join(currency, on="adsh")
    .filter(pl.col("curcd") == "USD")
    .with_columns(
      pl.col("cik", "sic").cast(pl.Int64),
      datadate=pl.col("period").str.to_date("%Y%m%d"),
      filing_date=pl.col("filed").str.to_date("%Y%m%d"),
    )
    # Years ending January to May belong to the prior year (Understanding the Data 2007,
    # p. 34)
    .with_columns(fyear=period.dt.year() - (period.dt.month() < 6).cast(pl.Int32))
    # The first filing has the values as first reported
    .sort(
      "cik", "fyear", "datadate", "filing_date", "adsh",
      descending=[False, False, True, False, False],
    )
    .unique(["cik", "fyear"], keep="first", maintain_order=True)
    .select(
      "adsh", "cik", "sic", "datadate", "fyear", "form", "filing_date", "curcd",
      conm="name", accession_no="adsh",
      # Firms usually name their files after the ticker
      file_ticker=pl.col("instance").str.extract(r"^([A-Za-z]{1,5})-\d{8}").str.to_uppercase(),
    )
  )


def add_debt_parts(num, facts):
  """Add up the parts of debt if a firm shows no total.

  A total that is smaller than one of its parts only covers other activities.
  """
  debt_tags = list(concepts({k: TAGS[k] for k in DEBT_ITEMS}))
  parts = (
    num.filter(pl.col("tag").is_in(debt_tags))
    .with_columns(
      axis=pl.col("segments").str.extract(DEBT_PARTS, 1),
      part=pl.col("segments").str.extract(DEBT_PARTS, 2),
    )
    .filter(
      pl.col("part").is_not_null()
      & ~pl.col("part").str.contains("(?i)intersector|eliminat")
    )
    # Some filings use two names for the same part
    .unique(["adsh", "tag", "axis", "part"], keep="first", maintain_order=True)
    .unique(["adsh", "tag", "axis", "value"], keep="first", maintain_order=True)
  )
  totals = facts.unique(["adsh", "tag"], keep="first", maintain_order=True)
  return (
    parts.group_by("adsh", "tag", "axis")
    .agg(
      pl.col("value").sum(), lines=pl.len(), largest=pl.col("value").max(),
      others=(pl.col("part") == "NonrelatedParty").any(),
    )
    .join(totals.select("adsh", "tag", total="value"), on=["adsh", "tag"], how="left")
    .filter(
      ((pl.col("lines") > 1) | pl.col("others"))
      & (pl.col("total").is_null() | (pl.col("total") < pl.col("largest")))
    )
    .sort("adsh", "tag", "lines", "axis", descending=[False, False, True, False])
    .unique(["adsh", "tag"], keep="first", maintain_order=True)
    .select("adsh", "tag", "value").with_columns(version=pl.lit("us-gaap"))
  )


def collect_facts(tables, notes, filings):
  """Return one value per filing and tag, and the filings and tags from notes."""
  units = filings.select("adsh", "cik", "curcd")
  num = (
    tables["num"].join(units, on="adsh")
    .filter(pl.col("uom") == pl.col("curcd"))
    # Prefer standard tags, and values for the full year to adjustments at a
    # single date. The other columns only make the result reproducible.
    .sort(
      pl.col("version").str.starts_with("us-gaap"), "adsh", "tag", "qtrs", "version", "value",
      descending=[True, False, False, True, False, True], nulls_last=True,
    )
  )
  facts = num.filter(pl.col("segments").is_null())
  by_segment = num.filter(
    pl.col("segments").is_not_null() & pl.col("cik").is_in(list(FIRM_TAGS))
  ).with_columns(tag=pl.format("{}[{}]", "tag", "segments"))
  by_part = add_debt_parts(num, facts)
  facts = pl.concat([by_part, facts, by_segment], how="diagonal").unique(
    ["adsh", "tag"], keep="first", maintain_order=True
  ).select("adsh", "tag", "value")
  if notes is None:
    return facts, None
  location = pl.col("segments").str.extract(r"^BalanceSheetLocation=(\w+);?$")
  notes = (
    notes.join(units, on="adsh")
    .filter(pl.col("uom") == pl.col("curcd"))
    .with_columns(
      tag=pl.when(pl.col("segments").is_null()).then(pl.col("tag"))
      .otherwise(pl.format("{}[{}]", "tag", location))
    )
    .drop_nulls("tag")
    # The most precise value if the notes repeat an amount with rounding
    .with_columns(precision=pl.col("value").cast(pl.Int64, strict=False).cast(pl.String).str.strip_chars_end("0").str.len_chars())
    .sort("adsh", "tag", "precision", "value", descending=[False, False, True, True])
    .unique(["adsh", "tag"], keep="first", maintain_order=True)
    .select("adsh", "tag", "value")
    .join(facts, on=["adsh", "tag"], how="anti")
  )
  return facts, notes


def mark_combined(facts, pre):
  """Mark values whose label in the statement says that they include other items."""
  label = pl.col("plabel").str.to_lowercase()
  combined = pre.filter(
    pl.col("stmt").is_in(["IS", "CF"])
    & pl.any_horizontal(
      pl.col("tag").is_in(tags) & label.str.contains(words) for tags, words in COMBINED_LABELS
    )
  ).select("adsh", "tag").unique().with_columns(combined=pl.lit("[combined]"))
  return facts.join(combined, on=["adsh", "tag"], how="left").select(
    "adsh", tag=pl.concat_str("tag", "combined", ignore_nulls=True), value="value"
  )


def widen(facts, tags):
  return facts.filter(pl.col("tag").is_in(list(tags))).pivot(
    on="tag", index="adsh", values="value"
  )


def pick(columns, choices):
  """Return the first available tag (or the sum of available parts of a tuple)."""
  options = []
  for choice in choices:
    parts = [
      p for p in (choice if isinstance(choice, tuple) else (choice,)) if p in columns
    ]
    if parts:
      options.append(
        pl.when(pl.any_horizontal(pl.col(parts).is_not_null()))
        .then(pl.sum_horizontal(parts))
      )
  return pl.coalesce(options) if options else pl.lit(None, pl.Float64)


def choose(columns, item):
  """Apply the tags of an item, or those of the firm in FIRM_TAGS."""
  column = pick(columns, TAGS[item])
  for cik, tags in FIRM_TAGS.items():
    if item in tags:
      column = pl.when(pl.col("cik") == cik).then(pick(columns, tags[item])).otherwise(column)
  return column


def map_items(facts, notes, filings):
  """Apply TAGS to the statements, then fill lines in NOTE_ITEMS from the notes."""
  wide = widen(facts, concepts(TAGS).union(*(concepts(t) for t in FIRM_TAGS.values())))
  if notes is not None:
    extra = widen(notes, NOTE_TAGS)
    wide = wide.join(extra, on="adsh", how="left", suffix="_notes")
    # They must fit into other current assets
    other = pick(wide.columns, TAGS["other_current_assets"]).fill_null(0)
    wide = wide.with_columns(
      pl.when(pl.col(f"{tag}_notes") <= other).then(pl.col(f"{tag}_notes")).alias(f"{tag}_notes")
      for tag in NOTE_TAGS if f"{tag}_notes" in wide.columns
    )
    for tag in NOTE_TAGS:
      if f"{tag}_notes" in wide.columns:
        wide = wide.with_columns(pl.coalesce(tag, f"{tag}_notes").alias(tag))
  wide = filings.select("adsh", "cik").join(wide, on="adsh", how="left")
  columns = {item: choose(wide.columns, item) for item in TAGS}
  # Tags of debt that already include finance leases
  includes = r"CapitalLeaseObligations|FinanceLease"
  for item in ("debt_long", "debt_short"):
    lease_tags = [
      t for t in concepts({item: TAGS[item]})
      if t in wide.columns and pl.Series([t]).str.contains(includes)[0]
    ]
    columns[f"{item}_has_leases"] = pl.any_horizontal(pl.col(lease_tags).is_not_null())
  columns["shows_debt_current"] = pl.col("DebtCurrent").is_not_null()
  items = wide.select("adsh", **columns).with_columns(
    pl.col("other_current_assets").fill_null(0)
  )
  if notes is None:
    return items.with_columns(note_lines=pl.lit(None, pl.String))
  both = pl.concat([facts, notes.filter(~pl.col("tag").is_in(NOT_IN_NOTES))])
  wide = widen(both, concepts(TAGS).union(*(concepts(t) for t in FIRM_TAGS.values())))
  wide = filings.select("adsh", "cik").join(wide, on="adsh", how="left")
  filled = wide.select("adsh", **{k: choose(wide.columns, k) for k in NOTE_ITEMS})
  items = items.join(filled, on="adsh", how="left", suffix="_notes").with_columns(
    pl.when(pl.col(f"{k}_notes") <= pl.coalesce(limit, "at")).then(pl.col(f"{k}_notes"))
    .alias(f"{k}_notes")
    for k, limit in NOTE_LIMITS.items()
  )
  from_notes = [
    pl.when(pl.col(k).is_null() & pl.col(f"{k}_notes").is_not_null()).then(pl.lit(k))
    for k in NOTE_ITEMS if k not in CONDITIONAL_NOTES
  ]
  return (
    items.with_columns(note_lines=pl.concat_str(from_notes, separator=",", ignore_nulls=True))
    .with_columns(pl.coalesce(k, f"{k}_notes").alias(k) for k in NOTE_ITEMS)
    .drop(f"{k}_notes" for k in NOTE_ITEMS)
  )


def excludes_depreciation(facts):
  """Filings with costs whose tag says that they exclude depreciation."""
  including = ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold", "CostOfServices"]
  return facts.group_by("adsh").agg(
    cogs_without_dp=pl.col("tag").is_in(COSTS_WITHOUT_DEPRECIATION).any()
    & ~pl.col("tag").is_in(including).any()
  )


def income_statement_lines(facts, pre):
  """Lines of the income statement that belong to a certain item by their position or tag."""
  order = (
    pre.filter(pl.col("stmt") == "IS").sort("adsh", "line")
    .group_by("adsh", "tag", maintain_order=True).agg(pl.col("line", "plabel").first())
    .with_columns(pl.col("plabel").fill_null("").str.to_lowercase())
  )
  lines = order.join(facts, on=["adsh", "tag"])
  tag, line, value = pl.col("tag"), pl.col("line"), pl.col("value")
  has = lambda words: tag.str.contains(f"(?i){words}")
  first = lambda tags: line.filter(tag.is_in(tags)).min()
  marks = order.group_by("adsh").agg(
    income=first(["OperatingIncomeLoss"]), costs=first(COST_TOTALS), gross=first(["GrossProfit"]),
    has_total=tag.eq("SellingGeneralAndAdministrativeExpense").any(),
  )
  # Lines below operating income, or below total costs, are not a part of operating costs
  end = pl.coalesce("income", "costs")
  operating = lines.join(marks, on="adsh").filter((line < end).fill_null(True))
  # Firms also use the tags for other income and expenses for revenues and operating costs
  operations = tag.str.contains("^Other.*(Income|Expense|Expenses|Net)$") & pl.col(
    "plabel"
  ).str.contains(OPERATING_LABELS)
  cost = tag.is_in(SPECIAL_COSTS) & ~operations
  gain = tag.is_in(SPECIAL_GAINS) & ~operations
  # Without a line for operating income or total costs, only the lists count
  other = has(SPECIAL_WORDS) & ~has(NO_SPECIAL_WORDS) & ~cost & ~gain & end.is_not_null()
  other_gain = other & has("gain|recover|income") & ~has("^loss|charge|expense|cost")
  parts = concepts({"xsga": TAGS["xsga_reported"][1:]})
  known = concepts({k: TAGS[k] for k in ("cogs_reported", "xsga_reported", "rd", "exploration")})
  xsga = ~cost & ~gain & ~other & (
    # Lines next to the total of selling, general, and administrative expenses
    (pl.col("has_total") & tag.is_in(parts) & pl.col("income").is_not_null())
    | (has(XSGA_WORDS) & ~has(NO_XSGA_WORDS) & ~tag.is_in(known))
    | (has(LABOR_WORDS) & (line > pl.col("gross")).fill_null(False))
  )
  out = operating.group_by("adsh").agg(
    special_costs=value.filter(cost | (other & ~other_gain)).sum(),
    special_gains=value.filter(gain | other_gain).sum(),
    xsga_lines=value.filter(xsga).sum(),
    rent_lines=value.filter(has(RENT_WORDS) & ~tag.is_in(known)).sum(),
    interest_in_costs=value.filter(
      tag.is_in([*concepts({"i": TAGS["interest"]}), *OTHER_INTEREST])
    ).sum(),
  )
  total = lambda tags, name: (
    lines.filter(tag.is_in(tags)).group_by("adsh").agg(value.sum().alias(name))
  )
  wide = widen(lines, DEPRECIATION_TOTALS + COST_TOTALS)
  return (
    wide.select(
      "adsh", depreciation_total=pick(wide.columns, DEPRECIATION_TOTALS),
      cost_total=pick(wide.columns, COST_TOTALS),
    )
    .join(total(DEPRECIATION_PARTS, "depreciation_parts"), on="adsh", how="full", coalesce=True)
    .join(out, on="adsh", how="full", coalesce=True)
    .join(total(OTHER_INTEREST, "other_interest"), on="adsh", how="full", coalesce=True)
    .join(sales_lines(lines), on="adsh", how="full", coalesce=True)
  )


def sales_lines(lines):
  """Income within total revenues that is not a part of sales, and excise taxes."""
  tag, value = pl.col("tag"), pl.col("value")
  near = lambda a, b: ((a - b).abs() <= 0.001 * b.abs()).fill_null(False)
  total = lines.filter(tag.is_in(["Revenues", "SalesRevenueNet"])).sort("adsh", "tag").unique(
    "adsh", keep="first", maintain_order=True
  ).select("adsh", total_line="line", revenue_total="value")
  above = (
    lines.join(total, on="adsh").filter(pl.col("line") < pl.col("total_line"))
    .sort("adsh", "line", "tag")
    .with_columns(before=value.cum_sum().over("adsh") - value)
    .with_columns(subtotal=near(pl.col("before"), value))
    .group_by("adsh", "revenue_total").agg(
      all=value.sum(), subtotals=value.filter("subtotal").sum(),
      not_sales=value.filter(
        tag.str.contains(NOT_SALES) & ~tag.str.contains("Derivative|Hedg|Commodity")
        & ~pl.col("plabel").str.contains("revenue|sales|derivative|hedg")
      ).sum(),
    )
    # The lines above the total have to add up to it
    .filter(
      near(pl.col("all"), pl.col("revenue_total"))
      | near(pl.col("all") - pl.col("subtotals"), pl.col("revenue_total"))
    ).select("adsh", "revenue_total", "not_sales")
  )
  other = lines.group_by("adsh").agg(
    excise=value.filter(tag.is_in(EXCISE_TAXES)).abs().max(),
    gross_revenue=value.filter(
      tag.str.contains("(?i)revenue|sales") & ~tag.is_in(EXCISE_TAXES)
      & ~tag.str.contains("(?i)cost|expense|gain|deferred|marketing")
    ).max(),
  )
  return other.join(above, on="adsh", how="left")


def hidden_costs(facts, notes, pre):
  """Restructuring and acquisition costs that are not in the income statement."""
  shown = (
    pre.filter(pl.col("stmt") == "IS").select("adsh", "tag").unique()
    .join(facts, on=["adsh", "tag"])
    .filter(
      pl.col("tag").is_in(SPECIAL_COSTS) | pl.col("tag").str.contains(SPECIAL_LINES)
    )
  )
  largest = [
    pl.col("value").filter(pl.col("tag").is_in(tags)).max().fill_null(0)
    .clip(lower_bound=0)
    for tags in HIDDEN_COSTS.values()
  ]
  return (
    notes.join(shown, on="adsh", how="anti")
    .group_by("adsh").agg(hidden_costs=pl.sum_horizontal(largest))
    .filter(pl.col("hidden_costs") > 0)
  )


def correct_signs(facts, tables):
  """Correct changes in working capital if operating cash flow then adds up.

  Firms often report the change in an asset or liability with the wrong sign.
  The sum of all lines then misses operating cash flow by twice the change.
  """
  cash_flow = tables["pre"].filter(pl.col("stmt") == "CF")
  oancf = pl.col("tag").str.starts_with("NetCashProvidedByUsedInOperatingActivities")
  lines = (
    cash_flow.join(
      cash_flow.filter(oancf).group_by("adsh").agg(end=pl.col("line").min()), on="adsh"
    )
    .filter(pl.col("line") <= pl.col("end"))
    .sort("adsh", "line", "tag").unique(["adsh", "tag"], keep="first", maintain_order=True)
    .join(facts, on=["adsh", "tag"])
    .join(tables["tag"].unique(["tag", "version"]), on=["tag", "version"], how="left")
    .filter(~pl.col("tag").is_in(CHANGE_TOTALS) & ~pl.col("tag").str.starts_with("AdjustmentsToReconcile"))
    .with_columns(
      is_income=pl.col("tag").is_in(["NetIncomeLoss", "ProfitLoss"]),
      is_change=pl.col("tag").str.starts_with("IncreaseDecrease"),
      is_end=pl.col("line") == pl.col("end"),
      effect=pl.when(pl.col("crdr") == "C").then(-pl.col("value")).otherwise(pl.col("value")),
    )
  )
  gap = lines.group_by("adsh").agg(
    gap=pl.col("value").filter(pl.col("is_end")).first()
    - pl.col("value").filter(pl.col("is_income")).first()
    - pl.col("effect").filter(~pl.col("is_end") & ~pl.col("is_income")).sum(),
  ).drop_nulls()
  changes = lines.filter(pl.col("is_change") & (pl.col("value") != 0)).join(gap, on="adsh")
  closes = lambda effect: (pl.col("gap") + 2 * effect).abs() <= 0.002 * pl.col("gap").abs()
  assets = pl.col("crdr") == "C"
  wrong = changes.with_columns(
    all_changes=closes(pl.col("effect").sum().over("adsh")),
    all_assets=closes(pl.col("effect").filter(assets).sum().over("adsh")) & assets,
    all_liabilities=closes(pl.col("effect").filter(~assets).sum().over("adsh")) & ~assets,
    single=closes(pl.col("effect")),
  ).filter(
    (pl.col("gap") != 0)
    & pl.any_horizontal("all_changes", "all_assets", "all_liabilities", "single")
    | (pl.col("adsh").is_in(WRONG_ASSET_SIGNS) & assets)
  ).select("adsh", "tag").with_columns(sign=pl.lit(-1.0))
  return facts.join(wrong, on=["adsh", "tag"], how="left").select(
    "adsh", "tag", value=pl.col("value") * pl.col("sign").fill_null(1.0)
  )


def cash_flow_lines(facts, pre):
  """Amortization that the cash flow statement shows next to depreciation."""
  lines = (
    pre.filter(pl.col("stmt") == "CF").select("adsh", "tag").unique()
    .join(facts, on=["adsh", "tag"])
  )
  parts = {
    "cf_depreciation": [
      "DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
      "DepreciationAmortizationAndAccretionNet",
    ],
    "cf_amortization": ["AmortizationOfIntangibleAssets"],
    "cf_software": ["CapitalizedComputerSoftwareAmortization1"],
  }
  return lines.group_by("adsh").agg(
    *(
      pl.col("value").filter(pl.col("tag").is_in(tags)).max().alias(name)
      for name, tags in parts.items()
    ),
    cf_only_total=~pl.col("tag").eq("Depreciation").any(),
  )


def balance_sheet_lines(facts, pre):
  """Sum the lines of the balance sheet whose tags contain the words in LINE_WORDS."""
  lines = (
    pre.filter(pl.col("stmt") == "BS")
    .sort("adsh", "line", "tag").unique(["adsh", "tag"], keep="first", maintain_order=True)
    .join(facts.filter(pl.col("value") != 0), on=["adsh", "tag"])
  )
  first = lambda *tags: pl.col("line").filter(pl.col("tag").is_in(tags)).min()
  totals = lines.group_by("adsh").agg(
    # All assets if a firm does not separate current assets
    current_assets=pl.coalesce(first("AssetsCurrent"), first("Assets")),
    current_end=first("AssetsCurrent"),
    assets=first("Assets"), current_liabilities=first("LiabilitiesCurrent"),
    end=pl.coalesce(
      first("Liabilities"),
      first(
        "StockholdersEquity", "CommonStockValue", "PreferredStockValue",
        "AdditionalPaidInCapital", "CommitmentsAndContingencies",
        "LiabilitiesAndStockholdersEquity",
      ),
    ),
  )
  line = pl.col("line")
  # Without a total for current liabilities, the tag has to say which debt is current
  unclassified = pl.col("current_liabilities").is_null()
  short = pl.col("tag").str.contains("(?i)^shortterm|current") & ~pl.col("tag").str.contains(
    "(?i)noncurrent"
  )
  parts = {
    "current assets": line < pl.col("current_assets"),
    "classified current assets": line < pl.col("current_end"),
    "current liabilities": line.is_between("assets", "current_liabilities", closed="none")
    | (unclassified & short & line.is_between("assets", "end", closed="none")),
    "noncurrent liabilities": line.is_between("current_liabilities", "end", closed="none")
    | (unclassified & ~short & line.is_between("assets", "end", closed="none")),
    "assets": line < pl.col("assets"),
  }
  lines = lines.join(totals, on="adsh")
  out = totals.select("adsh")
  for name, (words, excluded, part) in LINE_WORDS.items():
    total = pl.col("value").sum().over("adsh")
    found = (
      lines.filter(
        parts[part]
        & pl.col("tag").str.contains(f"(?i){words}")
        & ~pl.col("tag").str.contains(f"(?i){excluded}")
      )
      # Subtotals equal the sum of the other lines
      .filter(
        (pl.len().over("adsh") <= 2)
        | ((2 * pl.col("value") - total).abs() > 0.002 * pl.col("value").abs())
      )
      .group_by("adsh").agg(pl.col("value").sum().alias(name))
    )
    out = out.join(found, on="adsh", how="left")
  return out


def change_lines(facts, pre):
  """Sum the changes in working capital by the tags in TAGS and the words in CHANGE_WORDS."""
  tag, value = pl.col("tag"), pl.col("value")
  cash_flow = pre.filter(pl.col("stmt") == "CF")
  end = cash_flow.filter(
    tag.str.starts_with("NetCashProvidedByUsedInOperatingActivities")
  ).group_by("adsh").agg(end=pl.col("line").min())
  label = pl.col("plabel").fill_null("").str.to_lowercase().str.strip_chars()
  combined = lambda name: (
    label.str.contains(COMBINED_CHANGES[name][0]) & label.str.contains(COMBINED_CHANGES[name][1])
    if name in COMBINED_CHANGES else pl.lit(False)
  )
  lines = (
    cash_flow.filter(tag.str.contains("(?i)^increasedecrease"))
    # Only the operating section counts (pp. 4-6, 136, 155)
    .join(end, on="adsh", how="left")
    .filter((pl.col("line") < pl.col("end")).fill_null(True))
    .sort("adsh", "line", "tag").unique(["adsh", "tag"], keep="first", maintain_order=True)
    .join(facts, on=["adsh", "tag"])
  )
  income_taxes = tag.eq("IncreaseDecreaseInAccruedIncomeTaxesPayable").any().over("adsh")
  taxes = {"apalch": income_taxes, "txach": ~income_taxes}
  out = lines.select("adsh").unique()
  for name, (words, excluded) in CHANGE_WORDS.items():
    listed = concepts({k: v for k, v in TAGS.items() if k in (name, f"{name}_other")})
    found = tag.is_in(listed) | (
      tag.str.contains(f"(?i){words}") & ~tag.str.contains(f"(?i){excluded}")
    ) | (tag.eq(ACCRUED_TAXES) & taxes.get(name, pl.lit(False)))
    out = out.join(
      lines.group_by("adsh").agg(
        pl.when((found & ~combined(name)).any())
        .then(value.filter(found & ~combined(name)).sum()).alias(f"{name}_lines"),
        combined(name).any().alias(f"{name}_combined"),
      ),
      on="adsh", how="left",
    )
  return out


def revenue_lines(facts, pre):
  """Largest line with revenues in the income statement, for firms with an unusual tag."""
  return (
    pre.filter(
      (pl.col("stmt") == "IS")
      & pl.col("tag").str.contains("(?i)revenue|sales")
      & ~pl.col("tag").str.contains(
        "(?i)cost|expense|gain|proceeds|deferred|marketing|tax|securities"
      )
    )
    .select("adsh", "tag").unique().join(facts, on=["adsh", "tag"])
    .group_by("adsh").agg(revenue_line=pl.col("value").max())
  )


def current_asset_lines(facts, pre):
  """Sum the tags in CURRENT_LINES that are above total current assets."""
  lines = pre.filter(pl.col("stmt") == "BS").sort("adsh", "line").unique(
    ["adsh", "tag"], keep="first"
  )
  total = lines.filter(pl.col("tag") == "AssetsCurrent").select("adsh", total="line")
  values = (
    lines.join(total, on="adsh").filter(pl.col("line") < pl.col("total"))
    .join(facts, on=["adsh", "tag"])
  )
  return values.group_by("adsh").agg(
    pl.when(pl.col("tag").is_in(tags).any())
    .then(pl.col("value").filter(pl.col("tag").is_in(tags)).sum()).alias(name)
    for name, tags in CURRENT_LINES.items()
  )


def working_capital(facts, tables, filings):
  """Total change in working capital in cash flow sign (decrease (increase))."""
  cash_flow = tables["pre"].filter(pl.col("stmt") == "CF")
  end = cash_flow.filter(
    pl.col("tag").str.starts_with("NetCashProvidedByUsedInOperatingActivities")
  ).group_by("adsh").agg(end=pl.col("line").min())
  excluded = pl.DataFrame(
    [(c, t) for c, tags in FIRM_NOT_WORKING_CAPITAL.items() for t in tags],
    schema={"cik": pl.Int64, "tag": pl.String}, orient="row",
  )
  changes = (
    cash_flow.filter(
      pl.col("tag").str.starts_with("IncreaseDecrease")
      & ~pl.col("tag").is_in(NOT_WORKING_CAPITAL)
    )
    .join(end, on="adsh").filter(pl.col("line") < pl.col("end"))
    .unique(["adsh", "tag"])
    .join(filings.select("adsh", "cik"), on="adsh")
    .join(excluded, on=["cik", "tag"], how="anti")
    .join(facts, on=["adsh", "tag"])
    .join(tables["tag"].unique(["tag", "version"]), on=["tag", "version"], how="left")
    .with_columns(
      # Increases in assets carry a credit balance and reduce cash
      value=pl.when(pl.col("crdr") == "C").then(-pl.col("value"))
      .otherwise(pl.col("value")),
      is_total=pl.col("tag").is_in(CHANGE_TOTALS),
    )
  )
  return changes.group_by("adsh").agg(
    change_total=pl.col("value").filter(pl.col("is_total")).first(),
    change_sum=pl.col("value").filter(~pl.col("is_total")).sum(),
  ).select(
    "adsh",
    wcapch=pl.coalesce("change_total", "change_sum"),
    only_total=pl.col("change_total").is_not_null(),
  )


def shares_outstanding(num):
  """Common shares outstanding, summed over share classes if necessary."""
  shares = num.filter((pl.col("uom") == "shares") & (pl.col("value") > 0)).sort(
    "adsh", "tag", "segments", "value", descending=[False, False, False, True]
  )
  outstanding = shares.filter(pl.col("tag").is_in(SHARE_TAGS))
  balance_sheet = pl.col("tag") == "CommonStockSharesOutstanding"
  segment = pl.col("segments")
  # Total common stock in the statement of equity comes first: DIS rounds the
  # balance sheet figure to 0.1 billion, and V reports overlapping share classes
  parts = {
    "total": (segment.str.contains("^EquityComponents=CommonStock[^;]*;$"), pl.col("value").max()),
    "reported": (segment.is_null() & balance_sheet, pl.col("value").max()),
    "classes": (segment.str.contains("^ClassOfStock=[^;]*;$") & balance_sheet, pl.col("value").sum()),
  }
  out = shares.select("adsh").unique()
  for name, (rows, value) in parts.items():
    out = out.join(
      outstanding.filter(rows)
      .unique(["adsh", "tag", "segments"], keep="first", maintain_order=True)
      .group_by("adsh").agg(value.alias(name)),
      on="adsh", how="left",
    )
  stock = widen(
    shares.filter(segment.is_null())
    .unique(["adsh", "tag"], keep="first", maintain_order=True),
    ["CommonStockSharesIssued", "TreasuryStockCommonShares", "TreasuryStockShares"],
  )
  issued = pl.col("CommonStockSharesIssued")
  treasury = pl.coalesce("TreasuryStockCommonShares", "TreasuryStockShares")
  return out.join(stock, on="adsh", how="left").select(
    "adsh", issued=issued, reported_shares="reported", net_shares=issued - treasury,
    csho=pl.coalesce("total", "reported", "classes", issued - treasury),
  )


def derive_items(df):
  """Combine the mapped lines into Compustat items."""
  zero = lambda c: pl.col(c).fill_null(0)
  sum_if_any = lambda *c: pl.when(
    pl.any_horizontal(pl.col(c).is_not_null())
  ).then(pl.sum_horizontal(c))
  # Lines of the income statement that only show a part of the total
  full = pl.col("depreciation_total") >= 0.8 * zero("dpc")
  # Other lines of debt must fit into noncurrent liabilities, or they are included
  fits = (
    pl.col("debt_long_total") + pl.col("debt_long_other")
    <= pl.coalesce("liabilities", "at") - zero("lct")
  )
  # The total in the cash flow statement excludes amortization with its own line
  separate = pl.when(pl.col("dpc").abs() == pl.col("cf_depreciation").abs()).then(
    zero("cf_amortization").abs()
  ).otherwise(0.0)
  total_debt = pl.col("debt_total") - zero("debt_short")
  from_notes = lambda c: pl.col("note_lines").fill_null("").str.split(",").list.contains(c)
  # The words in LINE_WORDS only find receivables that the balance sheet shows
  shown_receivables = sum(
    pl.when(~from_notes(c)).then(zero(c)).otherwise(0.0)
    for c in ("contract_asset", "interest_receivable")
  )
  near = lambda a, b: ((a - b).abs() <= 0.0015 * b.abs()).fill_null(False)
  # Depreciation and amortization, if a firm shows no total
  parts = pl.col("depreciation").abs() + pl.coalesce(
    "intangibles_amortization", "adjusted_amortization", pl.lit(0.0)
  ).abs()
  no_total = pl.col("cf_depreciation").is_null() & pl.col("depreciation_total").is_null()
  # The total of the cash flow statement can include some amortization of financing costs
  only_cash_flow = (
    pl.col("depreciation_total").is_null() & pl.col("intangibles_amortization").is_not_null()
    & pl.col("cf_only_total").fill_null(False)
    & (parts / pl.col("cf_depreciation").abs()).is_between(0.9, 0.998)
  )
  # Without a line for sales: costs plus operating income, or the largest revenues
  implied_sale = pl.col("costs_and_expenses") + pl.col("operating_income")
  financial = pl.col("sic").is_between(6000, 6999).fill_null(True)
  interest_revenue = pl.when(financial).then(
    pl.col("interest_revenue") + zero("noninterest_revenue")
  )
  no_sale = zero("sale") == 0
  # Equity income is already a part of pretax income if income after taxes adds up without it
  after_tax = pl.coalesce("profit", "ni") + zero("txt") - zero("discontinued")
  pretax = pl.col("pi_without_equity_income")
  included = near(pretax, after_tax) & ~near(pretax + zero("equity_income"), after_tax)
  # Finance leases from the notes that are already a part of debt
  in_short_debt = pl.coalesce(
    "short_lease_in_debt", pl.when(pl.col("shows_debt_current")).then(pl.lit(True))
  ).fill_null(False) & from_notes("finance_leases_short")
  in_long_debt = (
    pl.col("long_lease_in_debt").fill_null(False) & from_notes("finance_leases_long")
  )
  has_split = pl.col("cogs_reported").is_not_null() | pl.col("xopr").is_null()
  # Firms without sales have no cost of goods sold. Operating costs without a breakdown
  # are cogs (Compustat User's Guide 2003, p. 52)
  all_xsga = ~has_split & ~financial & (pl.col("sale") == 0) & pl.any_horizontal(
    pl.col("xsga_reported", "rd", "exploration").is_not_null()
  )
  no_short_debt = pl.all_horizontal(
    pl.col(
      "debt_short", "debt_short_lines", "leases_short", "operating_leases_short",
      "finance_leases_short",
    ).is_null()
  )
  # Excise taxes, unless sales already exclude them
  excise = pl.when(
    pl.any_horizontal(pl.col("sic").is_between(*sic) for sic in EXCISE_SIC)
    & ~near(pl.col("gross_revenue"), pl.col("sale") + pl.col("excise"))
  ).then(zero("excise")).otherwise(0.0)
  df = df.with_columns(
    sale=pl.when(~no_sale).then(pl.col("sale"))
    .when(implied_sale > 0.001 * pl.col("costs_and_expenses").abs()).then(implied_sale)
    .when(interest_revenue > 0).then(interest_revenue)
    .otherwise(pl.coalesce("revenue_line", "sale")),
    # Investment income is a part of the sales of banks, brokers, and insurers (p. 263)
    not_sales=pl.when(
      near(pl.col("sale"), pl.col("revenue_total"))
      & ~pl.col("sic").is_between(6000, 6499).fill_null(True)
    ).then(zero("not_sales")).otherwise(0.0),
    excise=excise,
    equity_income=pl.when(~included).then(pl.col("equity_income")),
    finance_leases_short=pl.when(~in_short_debt).then(pl.col("finance_leases_short")),
    finance_leases_long=pl.when(~in_long_debt).then(pl.col("finance_leases_long")),
    debt_short=pl.when(no_short_debt).then(pl.col("debt_maturities")).otherwise(pl.col("debt_short")),
    dp_parts=pl.when((no_total & pl.col("depreciation").is_not_null()) | only_cash_flow)
    .then(parts),
    ch=pl.coalesce("ch", pl.max_horizontal(
      pl.col("cash_total")
      - pl.coalesce("all_restricted", "restricted_cash", pl.lit(0.0)),
      pl.lit(0.0),
    )),
    # Firms without a total for current liabilities show debt that is due soon in one line
    due_soon=pl.when(no_short_debt & pl.col("lct").is_null()).then(pl.col("debt_maturities")),
    note_lines=pl.concat_str(
      "note_lines",
      pl.when(no_short_debt & pl.col("debt_maturities").is_not_null())
      .then(pl.lit("debt_maturities")),
      separator=",", ignore_nulls=True,
    ),
  ).with_columns(
    ni=pl.coalesce(
      "ni", pl.col("ni_common") + zero("preferred_dividends"),
      pl.col("profit") - zero("profit_nci"),
    ),
    debt_long=pl.coalesce("debt_long", pl.when(total_debt > 0).then(total_debt))
    + pl.when(fits).then(zero("debt_long_other")).otherwise(0.0),
    # Some firms report depreciation and payments with a minus sign
    dpc=pl.col("dpc").abs() + separate,
    depreciation_total=pl.col("depreciation_total").abs(),
    capx=pl.col("capx").abs(),
    capx_other=pl.col("capx_other").abs(),
  )
  has_income = pl.col("ni").is_not_null()
  no_costs = pl.col("operating_income").is_null() & pl.col("cost_total").is_null()
  split_costs = pl.all_horizontal(pl.col("cogs_reported", "xsga_reported").is_not_null())
  # REITs without a line for real estate own towers, data centers, etc.
  invests_in_real_estate = (pl.col("sic") == 6798).fill_null(False) & (
    pl.col("real_estate").is_not_null() | pl.col("property").is_null()
  )
  utility = pl.col("sic").is_between(4900, 4949).fill_null(False)
  has_cash_flow = pl.col("oancf").is_not_null()
  # Components are unknown, and not zero, if a firm only shows the total change
  has_changes = has_cash_flow & ~pl.col("only_total").fill_null(False)

  # Firms have to show sales, income taxes, interest, cash, marketable securities,
  # receivables, inventories, and debt if they are material (Regulation S-X, 210.4-02,
  # 210.5-02, and 210.5-03), and the changes in receivables, inventory, and payables (ASC
  # 230-10-45-29, quoted in EY 2026, p. 7). A missing line is therefore a zero, but not
  # for xrd and capx (S&P and WRDS 2026, Q&A, item 3 on missing values)
  df = df.with_columns(
    zero_items=pl.concat_str(
      [
        pl.when(pl.col(statement).is_not_null() & pl.col(line).is_null() & rest)
        .then(pl.lit(item))
        for statement, item, line, rest in [
          ("ni", "sale", "sale", pl.lit(True)),
          ("ni", "txt", "txt", pl.lit(True)),
          ("net_interest", "xint", "interest", pl.col("net_interest") >= 0),
          ("ch", "ivst", "investments", pl.all_horizontal(pl.col("current_investments", "current_restricted", "restricted_cash").is_null())),
          ("at", "rect", "receivables", pl.all_horizontal(pl.col("other_receivables", "current_other_receivables", "contract_asset", "interest_receivable", "receivable_lines").is_null())),
          ("at", "invt", "invt", pl.all_horizontal(pl.col("contract_costs", "inventory_lines").is_null())),
          ("at", "dltt", "debt_long", pl.all_horizontal(pl.col("leases_long", "operating_leases_long", "finance_leases_long", "debt_long_lines").is_null())),
          ("at", "dlc", "debt_short", pl.all_horizontal(pl.col("leases_short", "operating_leases_short", "finance_leases_short", "debt_short_lines").is_null())),
        ]
      ],
      separator=",", ignore_nulls=True,
    ),
    dp=pl.when(pl.col("dp_parts").is_not_null()).then(pl.col("dp_parts")).when(full).then(
      pl.col("depreciation_total")
      + pl.when(pl.col("depreciation_total") == pl.col("cf_depreciation").abs())
      .then(zero("cf_amortization").abs()).otherwise(0.0)
    ).otherwise(pl.col("dpc")),
    dpc=pl.col("dpc") + zero("amortization") + zero("cf_software"),
    depreciation_shown=pl.when(full).then(pl.col("depreciation_total"))
    .otherwise(zero("depreciation_total") + zero("depreciation_parts")),
    sale=pl.when(has_income).then(zero("sale")).otherwise(pl.col("sale"))
    - pl.col("not_sales") - pl.col("excise"),
    txt=pl.when(has_income).then(zero("txt")).otherwise(pl.col("txt")),
    special=zero("special_costs") - zero("special_gains") + zero("hidden_costs"),
    note_lines=pl.concat_str(
      "note_lines",
      pl.when(pl.col("hidden_costs").is_not_null()).then(pl.lit("special_items")),
      separator=",", ignore_nulls=True,
    ),
    capx=pl.coalesce(
      "capx", pl.when(pl.col("capx_net") > 0).then(pl.col("capx_net"))
    ),
    xrd=pl.coalesce("rd", "rd_in_costs") + zero("acquired_rd"),
  ).with_columns(
    # The depreciation of real estate that a REIT holds as an investment does not count for
    # dp and is thus an operating cost (Compustat User's Guide 2003, pp. 84-85)
    pl.when(~invests_in_real_estate).then(pl.col("dp")).alias("dp"),
    pl.when(invests_in_real_estate).then(0.0).otherwise(pl.col("depreciation_shown"))
    .alias("depreciation_shown"),
  ).with_columns(
    pi=pl.coalesce(
      "pi",
      pl.col("pi_without_equity_income") + zero("equity_income"),
      pl.coalesce("profit", "ni") + pl.col("txt") - zero("discontinued"),
    ),
    xsga=pl.coalesce(
      sum_if_any("xsga_reported", "rd", "exploration"),
      pl.when(no_costs & (pl.col("cogs_reported") > 0))
      .then(pl.col("operating_expenses") - pl.col("depreciation_shown") - pl.col("special")),
    ),
    # Costs plus operating income are total revenues, which can include other income.
    # Without operating income: total costs, less interest
    xopr=pl.coalesce(
      pl.col("sale") + pl.col("not_sales") - pl.col("operating_income"),
      pl.when(~split_costs).then(pl.col("cost_total") - zero("interest_in_costs") - pl.col("excise")),
      pl.when(no_costs & pl.col("cogs_reported").is_null()).then(pl.col("operating_expenses")),
    ) - zero("dp") - pl.col("special"),
    # Depreciation that is not a separate line is a part of other costs
    # (Compustat User's Guide 2003, p. 54)
    hidden=pl.when(~pl.col("cogs_without_dp").fill_null(False))
    .then(pl.max_horizontal(zero("dp") - pl.col("depreciation_shown"), pl.lit(0.0)))
    .otherwise(0.0),
  ).with_columns(
    # Compustat first subtracts it from the cost of goods sold, even if a part belongs to
    # xsga (Compustat User's Guide 2003, p. 54, footnote code BD)
    cogs=pl.when(pl.col("cogs_reported").is_not_null()).then(
      pl.max_horizontal(pl.col("cogs_reported") - pl.col("hidden"), pl.lit(0.0))
    ),
    xsga=pl.when((pl.col("cogs_reported") > 0) & pl.col("xsga").is_not_null()).then(
      pl.max_horizontal(
        pl.col("xsga")
        - pl.max_horizontal(pl.col("hidden") - pl.col("cogs_reported"), pl.lit(0.0)),
        pl.min_horizontal(pl.col("xsga"), pl.lit(0.0)),
      )
    ).otherwise(pl.col("xsga")),
    # Negative costs reflect gains within operating income
    xopr=pl.when(pl.col("xopr") >= 0).then(pl.col("xopr")),
  ).with_columns(
    # Further lines of xsga, if they are not a part of the others
    more_xsga=zero("xsga_lines") + pl.when(pl.col("sic").is_between(5200, 5999))
    .then(zero("rent_lines")).otherwise(0.0),
    rest=pl.col("xopr") - zero("cogs") - zero("xsga"),
  ).with_columns(
    xsga=pl.when(
      (pl.col("more_xsga") > 0)
      & (pl.col("more_xsga") <= 1.001 * pl.col("rest")).fill_null(no_costs | split_costs)
      & pl.any_horizontal(pl.col("xsga_reported").is_not_null(), pl.col("cogs").is_null())
    ).then(zero("xsga") + pl.col("more_xsga")).otherwise(pl.col("xsga")),
  ).with_columns(
    # Costs without a line of their own (Compustat User's Guide 2003, pp. 52-54, 270):
    # they are cogs if a firm shows xsga, and xsga if it only shows the cost of sales
    xsga=pl.when(all_xsga).then(pl.col("xopr"))
    .when(pl.col("xsga_reported").is_null() & (pl.col("cogs") > 0) & (pl.col("rest") > 0))
    .then(pl.col("xopr") - pl.col("cogs"))
    .when(pl.col("cogs").is_null() & pl.col("xsga").is_not_null())
    .then(pl.min_horizontal("xsga", "xopr"))
    .otherwise(pl.col("xsga")),
    cogs=pl.when(all_xsga).then(0.0).otherwise(pl.col("cogs")),
  ).with_columns(
    # Clipping keeps missing values: without total costs, cogs is unknown if a firm has sales
    cogs=pl.when(pl.col("cogs").is_null() | (pl.col("xopr") > pl.col("cogs") + zero("xsga")))
    .then(pl.coalesce(
      (pl.col("xopr") - zero("xsga")).clip(lower_bound=0.0),
      pl.when(~financial & (pl.col("sale") == 0)).then(0.0),
    )).otherwise(pl.col("cogs")),
    xsga=pl.when(pl.col("cogs").is_not_null() & (pl.col("xopr") >= pl.col("cogs"))
    & (pl.col("xopr") < pl.col("cogs") + zero("xsga"))).then(pl.col("xopr") - pl.col("cogs")).otherwise(pl.col("xsga")),
  ).with_columns(
    xopr=pl.coalesce("xopr", pl.col("cogs") + pl.col("xsga")),
  ).with_columns(
    # Not available for utilities (Compustat User's Guide 2003, pp. 235, 271)
    cogs=pl.when(utility).then(pl.col("xopr")).otherwise(pl.col("cogs")),
    xsga=pl.when(~utility).then(pl.col("xsga")),
    xrd=pl.when(~utility).then(pl.col("xrd")),
    oiadp=pl.col("sale") - pl.col("xopr") - zero("dp"),
    xint=pl.max_horizontal(
      pl.coalesce(
        pl.col("interest").abs(),
        # Net interest expense plus interest income, if the notes disclose the latter
        pl.max_horizontal(
          pl.when(pl.col("net_interest") < 0).then(zero("idit").clip(lower_bound=0))
          .otherwise(0.0) - pl.col("net_interest"),
          pl.lit(0.0),
        ),
        pl.when(pl.col("other_interest").is_not_null()).then(0.0),
      ) + zero("other_interest") + zero("lease_interest") + zero("capitalized_interest").abs(),
      "interest_incurred",
    ),
    idit=pl.coalesce("idit", "idit_other"),
    # Without the real estate of REITs (Compustat User's Guide 2003, p. 32)
    capx=pl.when(invests_in_real_estate & has_cash_flow).then(0.0)
    .otherwise(sum_if_any("capx", "capx_other")),
    recch=-pl.when(~pl.col("recch_combined").fill_null(False))
    .then(pl.coalesce("recch_lines", "recch")),
    invch=-pl.when(~pl.col("invch_combined").fill_null(False))
    .then(pl.coalesce("invch_lines", "invch")),
    apalch=pl.when(~pl.col("apalch_combined").fill_null(False))
    .then(pl.coalesce("apalch_lines", "apalch")),
    txach=pl.when(~pl.col("txach_combined").fill_null(False))
    .then(pl.coalesce("txach_lines", "txach")),
    restricted_cash=pl.coalesce("current_restricted", "restricted_cash"),
    # The list of tags or the words in the tags, whichever finds more
    rect=pl.max_horizontal(
      zero("receivables") + zero("other_receivables") + zero("current_contracts")
      + zero("current_other_receivables") + shown_receivables,
      zero("receivable_lines"),
    ) + zero("contract_asset") + zero("interest_receivable") - shown_receivables,
    invt=pl.max_horizontal(zero("invt") + zero("contract_costs"), zero("inventory_lines"))
    + pl.when(pl.col("sic").is_between(1000, 1499)).then(zero("supplies"))
    .when(pl.col("sic").is_between(7810, 7829)).then(zero("film_lines")).otherwise(0.0),
    seq=pl.coalesce("equity", pl.col("equity_nci") - zero("minority_interest"))
    + zero("temporary_equity"),
    **{
      item: zero(debt) + pl.coalesce(
        leases,
        zero(operating)
        + pl.when(pl.col(f"{debt}_has_leases")).then(0.0).otherwise(zero(finance)),
      )
      for item, debt, leases, operating, finance in [
        ("dltt", "debt_long", "leases_long", "operating_leases_long", "finance_leases_long"),
        ("dlc", "debt_short", "leases_short", "operating_leases_short", "finance_leases_short"),
      ]
    },
  ).with_columns(
    # Lines with debt in their tags, if the list of tags misses some of them
    dltt=pl.max_horizontal(
      "dltt",
      pl.when(
        (pl.col("debt_long_lines") <= 1.0001 * (pl.col("liabilities") - zero("lct")))
        .fill_null(True)
      ).then(pl.col("debt_long_lines") - zero("due_soon")),
    ),
    dlc=pl.max_horizontal(
      "dlc",
      pl.when((pl.col("debt_short_lines") <= 1.0001 * pl.col("lct")).fill_null(True))
      .then(pl.col("debt_short_lines")),
    ),
  ).with_columns(
    ivst=sum_if_any("investments", "current_investments", "restricted_cash"),
  ).with_columns(
    che=pl.coalesce(pl.col("ch") + zero("ivst"), "cash_and_investments"),
    # Firms with cash but without a line for investments have none
    ivst=pl.when(pl.col("ch").is_not_null()).then(zero("ivst")).otherwise(pl.col("ivst")),
    lt=pl.coalesce(
      "liabilities",
      # Clipping keeps missing values, and liabilities include current liabilities
      (
        pl.col("at") - pl.coalesce(pl.col("equity_nci") + zero("temporary_equity"), "seq")
        - zero("redeemable_interest")
      ).clip(lower_bound=zero("lct")),
    ),
    aoloch=pl.col("wcapch") - zero("recch") - zero("invch") - zero("apalch")
    - zero("txach"),
  )
  # Without a line, a change is only zero if the balance sheet shows no change (Compustat
  # User's Guide 2003, pp. 4, 6, 137, 156)
  balances = {
    "recch": "rect", "invch": "invt", "apalch": "payables", "txach": "taxes_payable",
  }
  before = lambda c: zero(c).shift(1).over("cik", order_by=["fyear", "datadate"])
  no_change = {
    change: pl.col(change).is_null() & ~pl.col(f"{change}_combined").fill_null(False)
    & has_changes & (zero(balance) == before(balance).fill_null(0))
    for change, balance in balances.items()
  }
  return df.with_columns(
    **{c: pl.when(rule).then(0.0).otherwise(pl.col(c)) for c, rule in no_change.items()},
    zero_items=pl.concat_str(
      "zero_items", *(pl.when(rule).then(pl.lit(c)) for c, rule in no_change.items()),
      separator=",", ignore_nulls=True,
    ).str.strip_chars(","),
  )


def adapt_financial_firms(df, facts):
  """Apply the definitions for financial firms, which assume no zeros for missing lines."""
  sic = pl.col("sic")
  # Filers without a SIC code are mostly investment vehicles
  kinds = {
    "bank": sic.is_between(6000, 6199),
    "broker": sic.is_between(6200, 6299),
    "insurer": sic.is_between(6300, 6499),
    "reit": sic == 6798,
    "other": sic.is_null() | sic.is_between(6000, 6999),
  }
  zero = lambda c: pl.col(c).fill_null(0)
  has = lambda c, item: pl.col(c).fill_null("").str.split(",").list.contains(item)
  wide = widen(facts, concepts(FINANCIAL_TAGS))
  own = {name: pick(wide.columns, choices) for name, choices in FINANCIAL_TAGS.items()}
  df = df.with_columns(
    kind=pl.coalesce(pl.when(rule).then(pl.lit(k)) for k, rule in kinds.items())
  ).join(wide.select("adsh", **own), on="adsh", how="left")
  financial = pl.col("kind").is_not_null()
  # The rules on material lines are for other firms
  df = df.with_columns(
    pl.when(~(financial & has("zero_items", i))).then(pl.col(i)).alias(i)
    for i in (
      "sale", "recch", "invch", "apalch", "txach", "xint", "ivst", "rect", "invt", "dltt",
      "dlc",
    )
  )
  bank = {
    "sale": pl.coalesce(
      pl.col("bank_income") + pl.col("bank_other_income"),
      pl.col("bank_interest") + pl.col("bank_net_revenues"),
    ),
    "cogs": pl.col("bank_interest") + zero("bank_provision"),
    "xsga": pl.col("bank_xsga"),
    "xint": pl.col("bank_interest") - pl.col("bank_deposit_interest"),
    "ch": pl.col("bank_ch"),
    "che": pl.col("bank_ch") + zero("bank_deposits") + zero("bank_funds"),
    "ivst": pl.when(pl.col("bank_ch").is_not_null())
    .then(zero("bank_deposits") + zero("bank_funds")),
    "rect": pl.col("bank_rect"),
    "invt": pl.when(
      pl.any_horizontal(pl.col("bank_held_for_sale", "bank_real_estate").is_not_null())
    ).then(zero("bank_held_for_sale") + zero("bank_real_estate")),
    "dltt": pl.when(pl.any_horizontal(pl.col("dltt", "bank_debt_long").is_not_null()))
    .then(zero("dltt") + zero("bank_debt_long")),
    "dlc": pl.max_horizontal("dlc", "bank_debt_short"),
  }
  rules = {
    "bank": {**bank, "xopr": bank["cogs"] + bank["xsga"]},
    "broker": {
      "che": pl.col("che") + zero("broker_segregated"),
      "ivst": pl.when(pl.col("broker_segregated").is_not_null())
      .then(zero("ivst") + pl.col("broker_segregated")).otherwise(pl.col("ivst")),
      "invt": pl.coalesce("broker_securities", "invt"),
    },
    # Equity income is a part of the sales of REITs (Compustat User's Guide 2003, p. 263)
    "reit": {"sale": pl.col("sale") + zero("equity_income")},
  }
  for kind, items in rules.items():
    df = df.with_columns(
      pl.when(pl.col("kind") == kind).then(value).otherwise(pl.col(item)).alias(item)
      for item, value in items.items()
    )
  df = df.with_columns(
    pl.when(financial).then(pl.col("sale") - pl.col("xopr") - zero("dp"))
    .otherwise(pl.col("oiadp")).alias("oiadp")
  )
  for kind, items in NOT_AVAILABLE.items():
    df = df.with_columns(
      pl.when((pl.col("kind") == kind).fill_null(False).not_()).then(pl.col(i)).alias(i)
      for i in items
    )
  return df.with_columns(
    zero_items=pl.when(~financial).then(pl.col("zero_items"))
    .when(has("zero_items", "txt")).then(pl.lit("txt")),
  ).drop("kind", *own)


def add_note_values(df, values):
  """Fill items of single filings that were looked up in the notes."""
  assumed = pl.col("zero_items").fill_null("").str.split(",")
  found = values.join(df, on="accession_no", how="semi")
  if found.is_empty():
    return df
  wide = found.pivot(on="item", index="accession_no", values="value")
  items = [c for c in wide.columns if c != "accession_no"]
  names = found.group_by("accession_no").agg(looked_up=pl.col("item").sort())
  joined = lambda c: pl.col(c).list.join(",")
  return (
    df.join(wide, on="accession_no", how="left", suffix="_notes")
    # Looked-up values replace assumed zeros and net interest
    .with_columns(pl.coalesce(f"{i}_notes", i).alias(i) for i in items)
    .drop(f"{i}_notes" for i in items)
    .join(names, on="accession_no", how="left")
    .with_columns(
      zero_items=assumed.list.set_difference(pl.col("looked_up").fill_null([])).list.join(","),
      note_lines=pl.concat_str("note_lines", joined("looked_up"), separator=",", ignore_nulls=True),
      # The residual changes with its components
      aoloch=pl.col("wcapch") - pl.sum_horizontal("recch", "invch", "apalch", "txach"),
    )
    .drop("looked_up")
  )


def main():
  parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  parser.add_argument("--zips", required=True, help="Folder with the statement archives")
  parser.add_argument("--notes-zips", help="Folder with the notes archives")
  parser.add_argument("--tickers", help="File company_tickers_exchange.json of the SEC")
  parser.add_argument("--note-values", help="CSV file with values looked up in the notes")
  parser.add_argument("--cache", default="sec_cache", help="Folder for extracted tables")
  parser.add_argument("--output", default="financial_statements.parquet")
  parser.add_argument("--years", type=int, nargs=2, default=[2011, 2025])
  args = parser.parse_args()

  cache = Path(args.cache)
  cache.mkdir(parents=True, exist_ok=True)
  tables = read_statements(args.zips, cache)
  filings = select_filings(tables).filter(pl.col("fyear").is_between(*args.years))
  notes = read_notes(args.notes_zips, cache, tables["sub"]) if args.notes_zips else None
  facts, note_facts = collect_facts(tables, notes, filings)
  facts = correct_signs(facts, tables)

  # Without the lines that combine several items
  single = mark_combined(facts, tables["pre"])

  df = filings
  for part in (
    map_items(single, note_facts, filings),
    excludes_depreciation(facts),
    income_statement_lines(single, tables["pre"]),
    hidden_costs(facts, facts if note_facts is None else note_facts, tables["pre"]),
    cash_flow_lines(single, tables["pre"]),
    current_asset_lines(facts, tables["pre"]),
    balance_sheet_lines(facts, tables["pre"]),
    revenue_lines(facts, tables["pre"]),
    change_lines(facts, tables["pre"]),
    working_capital(facts, tables, filings),
    shares_outstanding(tables["num"]),
  ):
    df = df.join(part, on="adsh", how="left")

  if args.notes_zips:
    cover = read_cover_pages(args.notes_zips, cache, tables["sub"])
    df = correct_shares(df.join(cover_shares(cover), on="adsh", how="left"))
    df = df.join(cover_tickers(cover), on="adsh", how="left")
    df = df.join(lease_locations(cover), on="adsh", how="left")
  else:
    df = df.with_columns(
      cover_ticker=pl.lit(None, pl.String),
      **{name: pl.lit(None, pl.Boolean) for name in LEASE_LOCATIONS.values()},
    )

  tickers = pl.DataFrame(schema={"cik": pl.Int64, "tic": pl.String})
  if args.tickers:
    content = json.loads(Path(args.tickers).read_text())
    tickers = (
      pl.DataFrame(content["data"], schema=content["fields"], orient="row")
      # The first ticker is the main one if a firm has several
      .unique("cik", keep="first", maintain_order=True)
      .select("cik", tic="ticker")
    )
  df = (
    adapt_financial_firms(derive_items(df), facts)
    .join(tickers, on="cik", how="left")
    .with_columns(tic=pl.coalesce(
      "cover_ticker",
      # Between 2019 and 2021, firms began to tag the ticker on the cover page
      pl.when(pl.col("filing_date") < pl.date(2021, 7, 1)).then(pl.col("file_ticker")),
      "tic", pl.col("cik").replace_strict(FORMER_TICKERS, default=None),
    ))
    # Whole shares, because the order of a sum changes the last digit
    .with_columns(pl.col("csho").round())
    .with_columns(pl.col(ITEMS).cast(pl.Float64) / 1e6)
    # Turn negative zeros into zeros
    .with_columns(pl.when(pl.col(ITEMS) != 0).then(pl.col(ITEMS)).when(pl.col(ITEMS) == 0).then(0.0).name.keep())
  )
  if args.note_values:
    df = add_note_values(df, pl.read_csv(args.note_values))
  df = df.select(
    KEYS + ITEMS + ["zero_items", pl.col("note_lines").alias("note_items")]
  ).with_columns(
    pl.col("zero_items", "note_items").str.strip_chars(",").replace("", None)
  ).sort("cik", "fyear")
  df.write_parquet(args.output)
  print(f"Wrote {len(df)} rows of {df['cik'].n_unique()} firms to {args.output}")


if __name__ == "__main__":
  main()
