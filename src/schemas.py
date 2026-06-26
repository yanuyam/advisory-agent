from typing import Optional

from pydantic import BaseModel


class NetGSTPayable(BaseModel):
    cgst_payable: float
    sgst_payable: float
    igst_payable: float
    total_net_payable: float
    status: str


class FilingStatus(BaseModel):
    status: str
    due_date: str
    days_remaining: Optional[int] = None
    days_overdue: Optional[int] = None
    cgst_late_fee: Optional[float] = 0.0
    sgst_late_fee: Optional[float] = 0.0
    total_late_fee: Optional[float] = 0.0
    message: str


class PendingDeposit(BaseModel):
    status: str
    pending_amount: float
    days_pending: Optional[int] = 0
    interest_accrued: Optional[float] = 0.0
    message: str


class PenaltyExposure(BaseModel):
    estimated_uncollected_gst: float
    late_registration_penalty: float
    action: str
    export_revenue: Optional[float] = None
    lut_registered: Optional[bool] = None
    lut_warning: Optional[str] = None  # populated only when export > 0 and no LUT


class ThresholdAnalysis(BaseModel):
    ytd_revenue: float
    gst_threshold: float
    monthly_run_rate: float
    projected_year_end_revenue: float
    threshold_status: str
    crossing_analysis: str
    severity: str
    note: str
    penalty_exposure: Optional[PenaltyExposure] = None  # single object


class GSTSummary(BaseModel):
    report_date: str
    gst_status: str
    net_gst_payable: Optional[NetGSTPayable] = None
    filing_status: Optional[FilingStatus] = None
    threshold_analysis: Optional[ThresholdAnalysis] = None
    pending_deposit: Optional[PendingDeposit] = None
    pending_exposure: Optional[list[PenaltyExposure]] = None
    advisory: str


class TDSDepositStatus(BaseModel):
    # ALWAYS present — required fields
    status: str
    section: str
    interest_accrued: float
    tds_pending: float
    deadline: Optional[str] = None
    days_overdue: Optional[int] = 0
    disallowance_risk: Optional[bool] = False
    days_left: Optional[int] = 0
    months_overdue: Optional[int] = 0
    message: str


class TDSMismatchInfo(BaseModel):
    client_name: str
    status: str
    amount_billed: float
    tds_expected: float
    tds_in_26as: float
    form_16a_received: bool
    mismatch_reason: str
    mismatch_amount: float
    mismatch_type: str
    action_required: str


class TDSDeductee(BaseModel):
    status: str
    mismatch_amount: float
    mismatch_info: list[TDSMismatchInfo] = []
    message: str


class TDSSummary(BaseModel):
    # ALWAYS present — required fields
    report_date: str
    client: str
    total_tds_deducted_ytd: float
    total_tds_pending: float
    any_overdue: bool
    tds_deposit_status: list[TDSDepositStatus]
    tds_deductee: list[TDSDeductee]
    advisory: str


class CashRunway(BaseModel):
    severity: str
    runway_months: float
    monthly_burn: float
    cash_balance: float
    total_expenses_ytd: float
    months_elapsed: int
    message: str


class DSO(BaseModel):
    severity: str
    dso: float
    daily_revenue: float
    accounts_receivable: float
    ytd_revenue: float
    months_elapsed: int


class ResultRatios(BaseModel):
    gross_margin_pct: float
    expense_ratio: float
    receivables_ratio: float
    payables_ratio: float


class FinancialSummary(BaseModel):
    cash_runway: CashRunway
    dso: DSO
    result_ratios: ResultRatios
    risk_flags: list[str]
    advisory: str


class AdvisoryInsight(BaseModel):
    client: str
    report_date: str
    gst: GSTSummary
    tds: TDSSummary
    financials: FinancialSummary
    recommended_actions: list[str]
    accountant_review_required: bool
    overall_risk: str
    headline: str  # One Line key summary of whole situation
    advisory: str  # O


class WebSearch(BaseModel):
    url: str
    title: str
    content: str


class WebSearchResult(BaseModel):
    web_search_results: list[WebSearch] = []
