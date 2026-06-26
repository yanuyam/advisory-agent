from datetime import date

from dateutil.relativedelta import relativedelta

# ===== DYNAMIC DATE ANCHORS =====
TODAY = date.today()
LAST_MONTH = TODAY - relativedelta(months=1)
TWO_MONTHS_AGO = TODAY - relativedelta(months=2)

LAST_MONTH_20TH = str(LAST_MONTH.replace(day=20))
LAST_MONTH_11TH = str(LAST_MONTH.replace(day=11))
LAST_MONTH_7TH = str(LAST_MONTH.replace(day=7))
LAST_MONTH_25TH = str(LAST_MONTH.replace(day=25))
LAST_MONTH_15TH = str(LAST_MONTH.replace(day=15))
LAST_MONTH_12TH = str(LAST_MONTH.replace(day=12))
LAST_MONTH_10TH = str(LAST_MONTH.replace(day=10))
LAST_MONTH_28TH = str(LAST_MONTH.replace(day=28))

TWO_MONTHS_AGO_20TH = str(TWO_MONTHS_AGO.replace(day=20))
TWO_MONTHS_AGO_7TH = str(TWO_MONTHS_AGO.replace(day=7))

PENDING_SINCE = LAST_MONTH_20TH

NEXT_TDS_DUE = (
    str(date(TODAY.year + 1, 1, 31))
    if TODAY.month >= 4
    else str(date(TODAY.year, 1, 31))
)

REPORT_DATE = str(TODAY)

# ===== QUARTERLY TDS DUE DATES FY 2025-26 =====
# Form 26Q (non-salary): due Jul 15, Oct 15, Jan 15, May 15
# Form 24Q (salary):     due Jul 31, Oct 31, Jan 31, May 31
# quarterly_tds_26q and quarterly_tds_24q = approximate per-quarter TDS
# In production these come from transaction-level data in Tally/Xero
# Here approximated as total_ytd / 4 and stored explicitly for penalty calculation

SCENARIOS = {
    # ── Scenario 1: Healthy ─────────────────────────────────────────
    "TC001": {
        "client_id": "TC001",
        "financial_year": "2025-26",
        "months_elapsed": 7,
        "report_date": REPORT_DATE,
        "revenue": {
            "ytd_revenue": 40_00_000,
            "revenue_by_type": {
                "intrastate_karnataka": 18_00_000,
                "interstate_other_states": 14_00_000,
                "export_lut": 8_00_000,
            },
            "gst_threshold": 20_00_000,
            "business_category": "services",
            "threshold_status": "registered",
        },
        "expense_breakdown": {
            "salaries": 14_70_000,
            "contractor_payments": 2_10_000,
            "cloud_services": 1_40_000,
            "software_subscriptions": 52_500,
            "office_rent": 2_03_000,
            "professional_fees": 98_000,
            "marketing": 44_500,
            "miscellaneous": 32_000,
        },
        "financials": {
            "cash_balance": 8_00_000,
            "accounts_receivable": 5_20_000,
            "accounts_payable": 95_000,
        },
        "gst": {
            "gstin_status": "active",
            "filing_frequency": "monthly",
            "lut_registered": True,
            "output_tax": {
                "cgst_collected": 1_62_000,
                "sgst_collected": 1_62_000,
                "igst_collected": 2_52_000,
                "export_revenue": 8_00_000,
                "export_gst": 0,
            },
            "input_tax_credit": {
                "cgst_available": 42_300,
                "sgst_available": 42_300,
                "igst_available": 63_000,
            },
            "pending_deposit": 0,
            "pending_since": None,
            "filings": {
                "gstr1_status": "filed",
                "gstr3b_status": "filed",
                "last_gstr1_date": LAST_MONTH_11TH,
                "last_gstr3b_date": LAST_MONTH_20TH,
            },
        },
        "tds_summary": {
            "total_tds_deducted_ytd": 1_22_350,
            "total_tds_deposited_ytd": 1_22_350,
            "total_tds_pending": 0,
            "sections_with_pending": [],
            "any_overdue": False,
        },
        "tds_deductor": {
            "194C": {
                "description": "Individual contractor payments",
                "tds_pending": 0,
                "tds_rate": 0.01,
                "total_paid_ytd": 2_10_000,
                "tds_deducted": 2_100,
                "tds_deposited": 2_100,
                "last_deduction_date": LAST_MONTH_15TH,
                "last_deposit_date": LAST_MONTH_7TH,
            },
            "194J_professional": {
                "description": "Professional fees (CA, legal)",
                "tds_pending": 0,
                "tds_rate": 0.10,
                "total_paid_ytd": 98_000,
                "tds_deducted": 9_800,
                "tds_deposited": 9_800,
                "last_deduction_date": LAST_MONTH_15TH,
                "last_deposit_date": LAST_MONTH_7TH,
            },
            "192": {
                "description": "Salary TDS",
                "tds_pending": 0,
                "tds_rate": None,
                "total_salary_ytd": 14_70_000,
                "tds_deducted": 1_10_250,
                "tds_deposited": 1_10_250,
                "last_deduction_date": None,
                "last_deposit_date": LAST_MONTH_7TH,
            },
        },
        "tds_returns": {
            "form_26q_q1_filed": True,
            "form_26q_q2_filed": True,
            "form_26q_q3_filed": True,
            "form_26q_q4_filed": True,
            "form_24q_q1_filed": True,
            "form_24q_q2_filed": True,
            "form_24q_q3_filed": True,
            "form_24q_q4_filed": True,
            # Per-quarter TDS for penalty cap calculation
            # Approximated as total/4 — in production from transaction records
            "quarterly_tds_26q": {"Q1": 2_975, "Q2": 2_975, "Q3": 2_975, "Q4": 2_975},
            "quarterly_tds_24q": {
                "Q1": 27_562,
                "Q2": 27_562,
                "Q3": 27_562,
                "Q4": 27_564,
            },
        },
        "tds_deductee": {
            "total_billed_to_tds_clients": 14_00_000,
            "expected_tds_credit": 1_40_000,
            "form_26as_credit_showing": 1_40_000,
            "mismatch_amount": 0,
            "client_wise_tds": [
                {
                    "client_name": "Infosys Limited",
                    "amount_billed": 8_00_000,
                    "tds_expected": 80_000,
                    "tds_in_26as": 80_000,
                    "form_16a_received": True,
                    "status": "matched",
                },
                {
                    "client_name": "Wipro Limited",
                    "amount_billed": 6_00_000,
                    "tds_expected": 60_000,
                    "tds_in_26as": 60_000,
                    "form_16a_received": True,
                    "status": "matched",
                },
            ],
        },
    },
    # ── Scenario 2: GST Threshold ────────────────────────────────────
    "TC002": {
        "client_id": "TC002",
        "financial_year": "2025-26",
        "months_elapsed": 7,
        "report_date": REPORT_DATE,
        "revenue": {
            "ytd_revenue": 17_50_000,
            "revenue_by_type": {
                "intrastate_karnataka": 17_50_000,
                "interstate_other_states": 0,
                "export_lut": 0,
            },
            "gst_threshold": 20_00_000,
            "business_category": "services",
            "threshold_status": "not_registered",
        },
        "expense_breakdown": {
            "salaries": 5_60_000,
            "contractor_payments": 1_40_000,
            "cloud_services": 63_000,
            "software_subscriptions": 28_000,
            "office_rent": 84_000,
            "professional_fees": 35_000,
            "marketing": 21_000,
            "miscellaneous": 14_000,
        },
        "financials": {
            "cash_balance": 4_20_000,
            "accounts_receivable": 2_80_000,
            "accounts_payable": 42_000,
        },
        "gst": {
            "gstin_status": "not_registered",
            "filing_frequency": None,
            "lut_registered": False,
            "output_tax": {
                "cgst_collected": 0,
                "sgst_collected": 0,
                "igst_collected": 0,
                "export_revenue": 0,
                "export_gst": 0,
            },
            "input_tax_credit": {
                "cgst_available": 0,
                "sgst_available": 0,
                "igst_available": 0,
            },
            "pending_deposit": 0,
            "pending_since": None,
            "filings": {
                "gstr1_status": "not_applicable",
                "gstr3b_status": "not_applicable",
                "last_gstr1_date": None,
                "last_gstr3b_date": None,
            },
        },
        "tds_summary": {
            "total_tds_deducted_ytd": 1_400,
            "total_tds_deposited_ytd": 1_400,
            "total_tds_pending": 0,
            "sections_with_pending": [],
            "any_overdue": False,
        },
        "tds_deductor": {
            "194C": {
                "description": "Individual contractor payments",
                "tds_pending": 0,
                "tds_rate": 0.01,
                "total_paid_ytd": 1_40_000,
                "tds_deducted": 1_400,
                "tds_deposited": 1_400,
                "last_deduction_date": LAST_MONTH_10TH,
                "last_deposit_date": LAST_MONTH_7TH,
            },
            "194J_professional": {
                "description": "Professional fees (CA, legal)",
                "tds_pending": 0,
                "tds_rate": 0.10,
                "total_paid_ytd": 35_000,
                "tds_deducted": 0,
                "tds_deposited": 0,
                "last_deduction_date": None,
                "last_deposit_date": None,
            },
            "192": {
                "description": "Salary TDS",
                "tds_pending": 0,
                "tds_rate": None,
                "total_salary_ytd": 5_60_000,
                "tds_deducted": 0,
                "tds_deposited": 0,
                "last_deduction_date": None,
                "last_deposit_date": None,
            },
        },
        "tds_returns": {
            "form_26q_q1_filed": True,
            "form_26q_q2_filed": True,
            "form_26q_q3_filed": True,
            "form_26q_q4_filed": True,
            "form_24q_q1_filed": True,
            "form_24q_q2_filed": True,
            "form_24q_q3_filed": True,
            "form_24q_q4_filed": True,
            "quarterly_tds_26q": {"Q1": 350, "Q2": 350, "Q3": 350, "Q4": 350},
            "quarterly_tds_24q": {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0},
        },
        "tds_deductee": {
            "total_billed_to_tds_clients": 0,
            "expected_tds_credit": 0,
            "form_26as_credit_showing": 0,
            "mismatch_amount": 0,
            "client_wise_tds": [],
        },
    },
    # ── Scenario 3: TDS Overdue ──────────────────────────────────────
    "TC003": {
        "client_id": "TC003",
        "financial_year": "2025-26",
        "months_elapsed": 7,
        "report_date": REPORT_DATE,
        "revenue": {
            "ytd_revenue": 28_00_000,
            "revenue_by_type": {
                "intrastate_karnataka": 12_00_000,
                "interstate_other_states": 16_00_000,
                "export_lut": 0,
            },
            "gst_threshold": 20_00_000,
            "business_category": "services",
            "threshold_status": "registered",
        },
        "expense_breakdown": {
            "salaries": 10_50_000,
            "contractor_payments": 4_80_000,
            "cloud_services": 1_26_000,
            "software_subscriptions": 56_000,
            "office_rent": 1_40_000,
            "professional_fees": 84_000,
            "marketing": 42_000,
            "miscellaneous": 35_000,
        },
        "financials": {
            "cash_balance": 5_50_000,
            "accounts_receivable": 6_40_000,
            "accounts_payable": 1_20_000,
        },
        "gst": {
            "gstin_status": "active",
            "filing_frequency": "monthly",
            "lut_registered": False,
            "output_tax": {
                "cgst_collected": 1_08_000,
                "sgst_collected": 1_08_000,
                "igst_collected": 2_88_000,
                "export_revenue": 0,
                "export_gst": 0,
            },
            "input_tax_credit": {
                "cgst_available": 25_200,
                "sgst_available": 25_200,
                "igst_available": 37_800,
            },
            "pending_deposit": 0,
            "pending_since": None,
            "filings": {
                "gstr1_status": "filed",
                "gstr3b_status": "filed",
                "last_gstr1_date": LAST_MONTH_11TH,
                "last_gstr3b_date": LAST_MONTH_20TH,
            },
        },
        "tds_summary": {
            "total_tds_deducted_ytd": 91_950,
            "total_tds_deposited_ytd": 81_550,
            "total_tds_pending": 10_400,
            "sections_with_pending": ["194C", "194J_professional"],
            "any_overdue": True,
        },
        "tds_deductor": {
            "194C": {
                "description": "Individual contractor payments",
                "tds_pending": 2_000,
                "tds_rate": 0.01,
                "total_paid_ytd": 4_80_000,
                "tds_deducted": 4_800,
                "tds_deposited": 2_800,
                "last_deduction_date": LAST_MONTH_25TH,
                "last_deposit_date": TWO_MONTHS_AGO_7TH,
            },
            "194J_professional": {
                "description": "Professional fees (CA, legal)",
                "tds_pending": 8_400,
                "tds_rate": 0.10,
                "total_paid_ytd": 84_000,
                "tds_deducted": 8_400,
                "tds_deposited": 0,
                "last_deduction_date": LAST_MONTH_20TH,
                "last_deposit_date": TWO_MONTHS_AGO_7TH,
            },
            "192": {
                "description": "Salary TDS",
                "tds_pending": 0,
                "tds_rate": None,
                "total_salary_ytd": 10_50_000,
                "tds_deducted": 78_750,
                "tds_deposited": 78_750,
                "last_deduction_date": None,
                "last_deposit_date": LAST_MONTH_7TH,
            },
        },
        "tds_returns": {
            "form_26q_q1_filed": True,
            "form_26q_q2_filed": False,
            "form_26q_q3_filed": False,
            "form_26q_q4_filed": False,
            "form_24q_q1_filed": True,
            "form_24q_q2_filed": True,
            "form_24q_q3_filed": True,
            "form_24q_q4_filed": True,
            "quarterly_tds_26q": {"Q1": 3_300, "Q2": 3_300, "Q3": 3_300, "Q4": 3_300},
            "quarterly_tds_24q": {
                "Q1": 19_688,
                "Q2": 19_688,
                "Q3": 19_688,
                "Q4": 19_686,
            },
        },
        "tds_deductee": {
            "total_billed_to_tds_clients": 16_00_000,
            "expected_tds_credit": 1_60_000,
            "form_26as_credit_showing": 1_60_000,
            "mismatch_amount": 0,
            "client_wise_tds": [
                {
                    "client_name": "TCS Limited",
                    "amount_billed": 9_00_000,
                    "tds_expected": 90_000,
                    "tds_in_26as": 90_000,
                    "form_16a_received": True,
                    "status": "matched",
                },
                {
                    "client_name": "HCL Technologies",
                    "amount_billed": 7_00_000,
                    "tds_expected": 70_000,
                    "tds_in_26as": 70_000,
                    "form_16a_received": True,
                    "status": "matched",
                },
            ],
        },
    },
    # ── Scenario 4: Form 26AS Mismatch ──────────────────────────────
    "TC004": {
        "client_id": "TC004",
        "financial_year": "2025-26",
        "months_elapsed": 7,
        "report_date": REPORT_DATE,
        "revenue": {
            "ytd_revenue": 35_00_000,
            "revenue_by_type": {
                "intrastate_karnataka": 10_00_000,
                "interstate_other_states": 25_00_000,
                "export_lut": 0,
            },
            "gst_threshold": 20_00_000,
            "business_category": "services",
            "threshold_status": "registered",
        },
        "expense_breakdown": {
            "salaries": 12_60_000,
            "contractor_payments": 3_50_000,
            "cloud_services": 1_68_000,
            "software_subscriptions": 63_000,
            "office_rent": 1_54_000,
            "professional_fees": 91_000,
            "marketing": 56_000,
            "miscellaneous": 28_000,
        },
        "financials": {
            "cash_balance": 6_80_000,
            "accounts_receivable": 7_50_000,
            "accounts_payable": 98_000,
        },
        "gst": {
            "gstin_status": "active",
            "filing_frequency": "monthly",
            "lut_registered": False,
            "output_tax": {
                "cgst_collected": 90_000,
                "sgst_collected": 90_000,
                "igst_collected": 4_50_000,
                "export_revenue": 0,
                "export_gst": 0,
            },
            "input_tax_credit": {
                "cgst_available": 20_475,
                "sgst_available": 20_475,
                "igst_available": 40_950,
            },
            "pending_deposit": 0,
            "pending_since": None,
            "filings": {
                "gstr1_status": "filed",
                "gstr3b_status": "filed",
                "last_gstr1_date": LAST_MONTH_11TH,
                "last_gstr3b_date": LAST_MONTH_20TH,
            },
        },
        "tds_summary": {
            "total_tds_deducted_ytd": 1_07_100,
            "total_tds_deposited_ytd": 1_07_100,
            "total_tds_pending": 0,
            "sections_with_pending": [],
            "any_overdue": False,
        },
        "tds_deductor": {
            "194C": {
                "description": "Individual contractor payments",
                "tds_pending": 0,
                "tds_rate": 0.01,
                "total_paid_ytd": 3_50_000,
                "tds_deducted": 3_500,
                "tds_deposited": 3_500,
                "last_deduction_date": LAST_MONTH_12TH,
                "last_deposit_date": LAST_MONTH_7TH,
            },
            "194J_professional": {
                "description": "Professional fees (CA, legal)",
                "tds_pending": 0,
                "tds_rate": 0.10,
                "total_paid_ytd": 91_000,
                "tds_deducted": 9_100,
                "tds_deposited": 9_100,
                "last_deduction_date": LAST_MONTH_12TH,
                "last_deposit_date": LAST_MONTH_7TH,
            },
            "192": {
                "description": "Salary TDS",
                "tds_pending": 0,
                "tds_rate": None,
                "total_salary_ytd": 12_60_000,
                "tds_deducted": 94_500,
                "tds_deposited": 94_500,
                "last_deduction_date": None,
                "last_deposit_date": LAST_MONTH_7TH,
            },
        },
        "tds_returns": {
            "form_26q_q1_filed": True,
            "form_26q_q2_filed": True,
            "form_26q_q3_filed": True,
            "form_26q_q4_filed": True,
            "form_24q_q1_filed": True,
            "form_24q_q2_filed": True,
            "form_24q_q3_filed": True,
            "form_24q_q4_filed": True,
            "quarterly_tds_26q": {"Q1": 3_150, "Q2": 3_150, "Q3": 3_150, "Q4": 3_150},
            "quarterly_tds_24q": {
                "Q1": 23_625,
                "Q2": 23_625,
                "Q3": 23_625,
                "Q4": 23_625,
            },
        },
        "tds_deductee": {
            "total_billed_to_tds_clients": 25_00_000,
            "expected_tds_credit": 2_50_000,
            "form_26as_credit_showing": 1_75_000,
            "mismatch_amount": 75_000,
            "client_wise_tds": [
                {
                    "client_name": "Infosys Limited",
                    "amount_billed": 10_00_000,
                    "tds_expected": 1_00_000,
                    "tds_in_26as": 1_00_000,
                    "form_16a_received": True,
                    "status": "matched",
                },
                {
                    "client_name": "Wipro Limited",
                    "amount_billed": 8_00_000,
                    "tds_expected": 80_000,
                    "tds_in_26as": 45_000,
                    "form_16a_received": False,
                    "status": "mismatch",
                    "mismatch_reason": "TDS deducted but not yet deposited by client",
                },
                {
                    "client_name": "StartupABC Pvt Ltd",
                    "amount_billed": 7_00_000,
                    "tds_expected": 70_000,
                    "tds_in_26as": 30_000,
                    "form_16a_received": False,
                    "status": "mismatch",
                    "mismatch_reason": "Wrong PAN quoted by client in TDS return",
                },
            ],
        },
    },
    # ── Scenario 5: Cash Crisis ──────────────────────────────────────
    "TC005": {
        "client_id": "TC005",
        "financial_year": "2025-26",
        "months_elapsed": 7,
        "report_date": REPORT_DATE,
        "revenue": {
            "ytd_revenue": 22_00_000,
            "revenue_by_type": {
                "intrastate_karnataka": 22_00_000,
                "interstate_other_states": 0,
                "export_lut": 0,
            },
            "gst_threshold": 20_00_000,
            "business_category": "services",
            "threshold_status": "registered",
        },
        "expense_breakdown": {
            "salaries": 12_60_000,
            "contractor_payments": 2_80_000,
            "cloud_services": 1_26_000,
            "software_subscriptions": 63_000,
            "office_rent": 1_05_000,
            "professional_fees": 63_000,
            "marketing": 42_000,
            "miscellaneous": 21_000,
        },
        "financials": {
            "cash_balance": 1_20_000,
            "accounts_receivable": 9_50_000,
            "accounts_payable": 2_10_000,
        },
        "gst": {
            "gstin_status": "active",
            "filing_frequency": "monthly",
            "lut_registered": False,
            "output_tax": {
                "cgst_collected": 1_98_000,
                "sgst_collected": 1_98_000,
                "igst_collected": 0,
                "export_revenue": 0,
                "export_gst": 0,
            },
            "input_tax_credit": {
                "cgst_available": 16_965,
                "sgst_available": 16_965,
                "igst_available": 0,
            },
            "pending_deposit": 28_000,
            "pending_since": PENDING_SINCE,
            "filings": {
                "gstr1_status": "filed",
                "gstr3b_status": "pending",
                "last_gstr1_date": LAST_MONTH_11TH,
                "last_gstr3b_date": TWO_MONTHS_AGO_20TH,
            },
        },
        "tds_summary": {
            "total_tds_deducted_ytd": 1_03_600,
            "total_tds_deposited_ytd": 63_000,
            "total_tds_pending": 40_600,
            "sections_with_pending": ["194C", "194J_professional", "192"],
            "any_overdue": True,
        },
        "tds_deductor": {
            "194C": {
                "description": "Individual contractor payments",
                "tds_pending": 2_800,
                "tds_rate": 0.01,
                "total_paid_ytd": 2_80_000,
                "tds_deducted": 2_800,
                "tds_deposited": 0,
                "last_deduction_date": LAST_MONTH_28TH,
                "last_deposit_date": TWO_MONTHS_AGO_7TH,
            },
            "194J_professional": {
                "description": "Professional fees (CA, legal)",
                "tds_pending": 6_300,
                "tds_rate": 0.10,
                "total_paid_ytd": 63_000,
                "tds_deducted": 6_300,
                "tds_deposited": 0,
                "last_deduction_date": LAST_MONTH_15TH,
                "last_deposit_date": TWO_MONTHS_AGO_7TH,
            },
            "192": {
                "description": "Salary TDS",
                "tds_pending": 31_500,
                "tds_rate": None,
                "total_salary_ytd": 12_60_000,
                "tds_deducted": 94_500,
                "tds_deposited": 63_000,
                "last_deduction_date": None,
                "last_deposit_date": TWO_MONTHS_AGO_7TH,
            },
        },
        "tds_returns": {
            "form_26q_q1_filed": True,
            "form_26q_q2_filed": False,
            "form_26q_q3_filed": False,
            "form_26q_q4_filed": False,
            "form_24q_q1_filed": True,
            "form_24q_q2_filed": False,
            "form_24q_q3_filed": False,
            "form_24q_q4_filed": False,
            "quarterly_tds_26q": {"Q1": 2_275, "Q2": 2_275, "Q3": 2_275, "Q4": 2_275},
            "quarterly_tds_24q": {
                "Q1": 23_625,
                "Q2": 23_625,
                "Q3": 23_625,
                "Q4": 23_625,
            },
        },
        "tds_deductee": {
            "total_billed_to_tds_clients": 0,
            "expected_tds_credit": 0,
            "form_26as_credit_showing": 0,
            "mismatch_amount": 0,
            "client_wise_tds": [],
        },
    },
}
