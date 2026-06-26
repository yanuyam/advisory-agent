import json

from dateutil.relativedelta import relativedelta

from scenarios import SCENARIOS

# GST Summary Helper tools


def _months_remaining(months_elapsed: int) -> int:

    if months_elapsed is None:
        raise ValueError(f"months_elapsed is required for analysis")
    if months_elapsed == 0:
        raise ValueError(f"Financial year not started yet. No proper analysis possible")
    if months_elapsed <= 2:
        raise ValueError(
            f"Insufficient data. Needs atleast 3 months financial data for proper analysis"
        )

    months_remaining = 12 - months_elapsed
    return months_remaining


def _monthly_run_rate(ytd_revenue: int, months_elapsed: int) -> float:
    _months_remaining(months_elapsed)
    if ytd_revenue is None:
        raise ValueError("ytd_revenue is required for analysis")
    if ytd_revenue <= 0:
        raise ValueError("ytd_revenue must be greater than 0")
    return ytd_revenue / months_elapsed


def _projected_additional(monthly_run_rate: float, months_remaining: int) -> float:
    return monthly_run_rate * months_remaining


def _projected_year_end(ytd_revenue: int, projected_additional: float) -> float:
    return ytd_revenue + projected_additional


def _gap_to_threshold(ytd_revenue: int, threshold: int = 20_00_000) -> dict:
    gap_to_threshold = threshold - ytd_revenue
    if gap_to_threshold <= 0:
        return {
            "threshold_status": "ALREADY_CROSSED",
            "gap": 0,
            "message": f"{ytd_revenue} has already exceeded the GST threshold",
        }
    return {
        "threshold_status": "NOT_CROSSED",
        "gap": gap_to_threshold,
        "message": f"{gap_to_threshold} units are needed to cross the GST threshold",
    }


def _threshold_cross_time(gap_to_threshold: dict, monthly_run_rate: float) -> dict:

    if gap_to_threshold.get("threshold_status") == "ALREADY_CROSSED":
        return {
            "months_to_cross": 0,
            "severity": "ALREADY_CROSSED",
            "message": "Threshold has already been crossed",
        }

    months_to_cross = gap_to_threshold.get("gap") / monthly_run_rate

    if months_to_cross <= 1:
        return {
            "months_to_cross": months_to_cross,
            "severity": "CRITICAL",
            "message": f"GST threshold breach in {months_to_cross:.1f} month, register immediately.",
        }
    elif months_to_cross <= 3:
        return {
            "months_to_cross": months_to_cross,
            "severity": "HIGH",
            "message": f"GST threshold breach in {months_to_cross:.1f} months. Begin registration process.",
        }
    else:
        return {
            "months_to_cross": months_to_cross,
            "severity": "ADVISORY",
            "message": f"On track to cross the GST threshold in {months_to_cross:.1f} months. Monitor monthly.",
        }


def _net_gst_payable(
    cgst_collected: float,
    sgst_collected: float,
    igst_collected: float,
    cgst_available: float,
    sgst_available: float,
    igst_available: float,
) -> dict:

    # Step 1: IGST credit against IGST liability first
    igst_after_credit = round(igst_collected - igst_available, 2)

    if igst_after_credit < 0:
        excess_igst = abs(igst_after_credit)
        igst_payable = 0.0
    else:
        excess_igst = 0.0
        igst_payable = igst_after_credit

    # Step 2: Split remaining IGST credit between CGST and SGST
    # GST portal default: use against CGST first, then SGST
    cgst_after_credit = round(cgst_collected - cgst_available, 2)
    cgst_after_igst = round(cgst_after_credit - excess_igst, 2)

    if cgst_after_igst < 0:
        # excess IGST still remaining after settling CGST
        excess_igst_remaining = abs(cgst_after_igst)
        cgst_payable = 0.0
    else:
        excess_igst_remaining = 0.0
        cgst_payable = cgst_after_igst

    # use remaining IGST against SGST
    sgst_after_credit = round(sgst_collected - sgst_available, 2)
    sgst_after_igst = round(sgst_after_credit - excess_igst_remaining, 2)

    if sgst_after_igst < 0:
        excess_igst_final = abs(sgst_after_igst)
        sgst_payable = 0.0
    else:
        excess_igst_final = 0.0
        sgst_payable = sgst_after_igst

    # Step 3: CGST credit against CGST (already done above)
    # remaining CGST credit can only go against IGST
    # if IGST already settled — carry forward
    excess_cgst = round(max(0, cgst_available - cgst_collected), 2)

    # Step 4: SGST credit against SGST (already done above)
    # remaining SGST credit can only go against IGST
    # if IGST already settled — carry forward
    excess_sgst = round(max(0, sgst_available - sgst_collected), 2)

    # any excess IGST after all offsets
    total_carry_forward = round(excess_igst_final + excess_cgst + excess_sgst, 2)

    total_payable = round(igst_payable + cgst_payable + sgst_payable, 2)

    if total_carry_forward > 0:
        return {
            "status": "REFUND_OR_CARRY_FORWARD",
            "igst_payable": igst_payable,
            "cgst_payable": cgst_payable,
            "sgst_payable": sgst_payable,
            "total_payable": total_payable,
            "excess_itc": total_carry_forward,
            "message": (
                f"Net GST payable ₹{total_payable:,.2f}. "
                f"Excess ITC of ₹{total_carry_forward:,.2f} — "
                f"carry forward to next period or file refund claim if due to exports."
            ),
        }

    return {
        "status": "PAYABLE",
        "igst_payable": igst_payable,
        "cgst_payable": cgst_payable,
        "sgst_payable": sgst_payable,
        "total_payable": total_payable,
        "excess_itc": 0.0,
        "message": f"Net GST payable ₹{total_payable:,.2f} after ITC utilisation.",
    }


def _check_filing_status(
    filing_frequency: str,
    gstr3b_status: str,
    last_gstr3b_date: str,
    report_date: str,
    cgst_collected: float = 0,
    sgst_collected: float = 0,
    igst_collected: float = 0,
) -> dict:
    from datetime import date

    from dateutil.relativedelta import relativedelta

    # ── Case 0: not applicable ──────────────────────────────────────
    if gstr3b_status == "not_applicable" or filing_frequency is None:
        return {
            "status": "NOT_APPLICABLE",
            "due_date": None,
            "days_overdue": 0,
            "net_late_fee": 0,
            "cgst_collected": 0,
            "sgst_collected": 0,
            "igst_collected": 0,
            "message": f"GSTR-3B not applicable. for filing frequency : {filing_frequency}",
        }

    # ── Case 1: never filed ─────────────────────────────────────────
    if last_gstr3b_date is None:
        return {
            "status": "NEVER_FILED",
            "due_date": None,
            "days_overdue": 0,
            "net_late_fee": 0,
            "cgst_collected": 0,
            "sgst_collected": 0,
            "igst_collected": 0,
            "message": "GSTR-3B never filed. Check if gst threshold crossed.",
        }

    last_filed = date.fromisoformat(last_gstr3b_date)
    report = date.fromisoformat(report_date)

    # ── Calculate due date
    if filing_frequency.lower() == "monthly":
        due_date = (last_filed + relativedelta(months=1)).replace(day=20)
    elif filing_frequency.lower() == "quarterly":
        due_date = (last_filed + relativedelta(months=3)).replace(day=20)
    else:
        raise ValueError(f"Invalid filing frequency: {filing_frequency}")

    # ── Determine nil vs regular
    is_nil = cgst_collected == 0 and sgst_collected == 0 and igst_collected == 0
    late_fee_cap = 500 if is_nil else 2000
    cgst_per_day = 10 if is_nil else 25
    sgst_per_day = 10 if is_nil else 25

    # ── Case 2: not overdue
    if report <= due_date:
        days_left = (due_date - report).days
        if gstr3b_status == "filed":
            return {
                "status": "CURRENT",
                "days_left": days_left,
                "due_date": str(due_date),
                "cgst_late_fee": 0.0,
                "sgst_late_fee": 0.0,
                "total_late_fee": 0.0,
                "message": f"GSTR-3B filed. Next due date : {due_date}. Days remaining before filing : {days_left} days",
            }
        else:
            return {
                "status": "DUE_SOON",
                "days_left": days_left,
                "due_date": str(due_date),
                "late_fee_cap": late_fee_cap,
                "cgst_late_fee": 0.0,
                "sgst_late_fee": 0.0,
                "total_late_fee": 0.0,
                "message": f"GSTR-3B not filed. Next due date : {due_date}. Days remaining before filing : {days_left} days",
            }

    # ── Case 3: overdue ─────────────────────────────────────────────
    days_overdue = (report - due_date).days

    # severity
    if days_overdue <= 7:
        severity = "WARNING"
    elif days_overdue <= 30:
        severity = "OVERDUE"
    else:
        severity = "CRITICAL"

    # late fee calculation — remember cap and no IGST
    cgst_late_fee = min(cgst_per_day * days_overdue, late_fee_cap // 2)
    sgst_late_fee = min(sgst_per_day * days_overdue, late_fee_cap // 2)
    total_late_fee = cgst_late_fee + sgst_late_fee

    return {
        "status": severity,
        "days_overdue": days_overdue,
        "due_date": str(due_date),
        "cap_reached": total_late_fee >= late_fee_cap,
        "late_fee_cap": late_fee_cap,
        "total_late_fee": total_late_fee,
        "cgst_late_fee": cgst_late_fee,
        "sgst_late_fee": sgst_late_fee,
        "message": f"GSTR-3B overdue. Days overdue: {days_overdue}. Total late fee: {total_late_fee}. Severity : {severity}",
    }


def _check_pending_deposit(
    pending_deposit: float, pending_since: str, report_date: str
) -> dict:
    from datetime import date

    # Case 1 — nothing pending
    if not pending_deposit:
        return {
            "status": "CLEAR",
            "pending_deposit": 0,
            "pending_days": 0,
            "interest_accrued": 0,
            "message": "CLEAR: No pending deposit. No dues to pay.",
        }

    # Case 2 — pending but no date known
    if pending_since is None:
        return {
            "status": "PENDING_UNKNOWN",
            "pending_deposit": pending_deposit,
            "pending_days": 0,
            "interest_accrued": 0,
            "message": "PENDING_UNKNOWN: Cannot calculate interest accrued. Pending since unknown. Review manually.",
        }

    # Case 3 — pending with known date
    report = date.fromisoformat(report_date)
    since = date.fromisoformat(pending_since)
    pending_days = max(0, (report - since).days)

    interest_accrued = round(pending_deposit * 0.18 * pending_days / 365, 2)

    if pending_days <= 7:
        severity = "PENDING"
    elif pending_days <= 20:
        severity = "WARNING"
    else:
        severity = "CRITICAL"

    return {
        "status": severity,
        "pending_deposit": pending_deposit,
        "pending_days": pending_days,
        "interest_accrued": interest_accrued,
        "message": f"₹{pending_deposit:,.2f} pending since {pending_since}. Interest accrued: ₹{interest_accrued:,.2f}",
    }


def gst_analysis(client: str) -> str:
    """
    Analyse complete GST position for an Indian IT services client.
    Call this tool first before any other financial analysis.
    Pass the scenario name as situation parameter.
    Valid values: 'healthy', 'gst_threshold', 'tds_overdue',
    'form_26as_mismatch', 'cash_crisis'.
    Returns complete GST compliance analysis including threshold
    status, net payable, filing status and pending deposits.
    """
    try:
        # Load scenario data from SCENARIOS dict
        # In production this would come from Xero API or a database
        # Never hardcode client data in production — use environment-specific data sources
        scenario = SCENARIOS.get(client)
        if scenario is None:
            return f"Unknown scenario: {client}. Valid values: {list(SCENARIOS.keys())}"

        # Extract top level fields
        # months_elapsed is critical — all projections depend on it
        # If this is wrong, every downstream calculation is wrong
        # Validate it exists before proceeding
        gstin_status = scenario.get("gst", {}).get("gstin_status")
        ytd_revenue = scenario.get("revenue", {}).get("ytd_revenue")
        months_elapsed = scenario.get("months_elapsed", 0)
        report_date = str(scenario.get("report_date"))

        lines = []
        lines.append("=== GST ANALYSIS ===")
        lines.append(f"Report date: {report_date}")
        lines.append(f"GST Status: {gstin_status.upper()}")
        lines.append("")

        # ── PATH 1: NOT REGISTERED ────────────────────────────────
        # Business has not registered for GST
        # Two sub-cases:
        #   A) Revenue approaching threshold — urgent action needed
        #   B) Revenue well below threshold — voluntary registration may still benefit them (ITC claims)
        # Nuance: run rate projection assumes linear revenue growth
        # A single large project can invalidate this projection entirely
        # Always mention this limitation in the output
        if gstin_status == "not_registered":
            threshold = scenario.get("revenue", {}).get("gst_threshold", 20_00_000)

            # _months_remaining validates months_elapsed >= 3
            # raises ValueError if data is insufficient for reliable projection
            months_remaining = _months_remaining(months_elapsed)

            # monthly_run_rate = ytd_revenue / months_elapsed
            # This is a simple average — does not account for seasonal revenue spikes
            # IT services revenue is often lumpy — one big project distorts the average
            monthly_run_rate = _monthly_run_rate(ytd_revenue, months_elapsed)

            # projected_additional = run_rate * months_remaining
            # This is the revenue expected to be earned between now and March 31st
            projected_additional = _projected_additional(
                monthly_run_rate, months_remaining
            )

            # projected_year_end = ytd_revenue + projected_additional
            # This is what total annual revenue will be IF growth continues at current pace
            projected_year_end = _projected_year_end(ytd_revenue, projected_additional)

            # gap_to_threshold returns a dict with status and gap amount
            # If status is ALREADY_CROSSED — business crossed threshold without registering
            # This is a serious compliance violation — penalties apply from crossing date
            gap_result = _gap_to_threshold(ytd_revenue, threshold)

            # threshold_cross_time uses gap_result dict — not raw numbers
            # This is intentional — gap_result already handles the ALREADY_CROSSED case
            # So threshold_cross_time never divides by zero if helpers called in correct order
            cross_result = _threshold_cross_time(gap_result, monthly_run_rate)

            lines.append("--- THRESHOLD ANALYSIS ---")
            lines.append(f"YTD Revenue: ₹{ytd_revenue:,.0f}")
            lines.append(f"GST Threshold: ₹{threshold:,.0f}")
            lines.append(f"Monthly run rate: ₹{monthly_run_rate:,.0f}")
            lines.append(f"Projected year end revenue: ₹{projected_year_end:,.0f}")
            lines.append(f"Threshold status: {gap_result.get('threshold_status')}")
            lines.append(f"Crossing analysis: {cross_result.get('message')}")
            lines.append(f"Severity: {cross_result.get('severity')}")
            lines.append("")

            # Nuance: projection caveat — always include this
            # A single ₹15L project arriving in month 8 completely changes this picture
            lines.append("NOTE: Projection assumes current monthly run rate continues.")
            lines.append(
                "A single large project could accelerate threshold crossing significantly."
            )
            lines.append("Review client pipeline before relying on this projection.")
            lines.append("")

            # Penalty exposure if already crossed or about to cross
            # Penalty = 10% of GST that should have been collected
            # Minimum ₹10,000 regardless of how small the amount
            # PLUS the business owes the uncollected GST from their own pocket
            # This double hit (GST + penalty) is why late registration is painful
            if cross_result.get("severity") in ["CRITICAL", "HIGH", "ALREADY_CROSSED"]:
                uncollected_gst = (
                    round((ytd_revenue - threshold) * 0.18, 2)
                    if ytd_revenue > threshold
                    else 0
                )
                penalty = (
                    max(round(uncollected_gst * 0.10, 2), 10000)
                    if uncollected_gst > 0
                    else 10000
                )
                lines.append("--- PENALTY EXPOSURE ---")
                lines.append(f"Estimated uncollected GST: ₹{uncollected_gst:,.2f}")
                lines.append(
                    f"Late registration penalty (10% of uncollected GST, min ₹10,000): ₹{penalty:,.2f}"
                )
                lines.append(
                    "Action: Register on GST portal immediately. Process takes 7-10 working days."
                )

        # ── PATH 2: ACTIVE ────────────────────────────────────────
        # Business is registered and filing
        # Three things to check:
        #   1. Net GST payable after ITC utilisation
        #   2. Filing status — is GSTR-3B filed on time?
        #   3. Pending deposit — is collected GST deposited?
        # Nuance: ITC utilisation follows a strict legal sequence (IGST first)
        # CGST credit cannot offset SGST and vice versa — only IGST can cross
        # Nuance: late filing affects YOUR buyers — they cannot claim ITC until you file
        # This is often more damaging than the ₹50/day late fee
        elif gstin_status == "active":
            gst = scenario.get("gst", {})
            output_tax = gst.get("output_tax", {})
            itc = gst.get("input_tax_credit", {})
            filings = gst.get("filings", {})

            # Extract output tax components
            # Export revenue (LUT) is never included in output tax — always 0% under LUT
            # Nuance: export-heavy businesses may have excess ITC — file refund claim
            cgst_collected = output_tax.get("cgst_collected", 0)
            sgst_collected = output_tax.get("sgst_collected", 0)
            igst_collected = output_tax.get("igst_collected", 0)
            export_revenue = output_tax.get("export_revenue", 0)
            lut_registered = gst.get("lut_registered", False)

            # Extract ITC components
            # These are pre-verified eligible credits — blocked credits already excluded
            # Nuance: in production verify these against GSTR-2B not just own invoice records
            # ITC can only be claimed if vendor has filed their GSTR-1
            cgst_available = itc.get("cgst_available", 0)
            sgst_available = itc.get("sgst_available", 0)
            igst_available = itc.get("igst_available", 0)

            # Extract filing info
            filing_frequency = gst.get("filing_frequency")
            gstr3b_status = filings.get("gstr3b_status")
            last_gstr3b_date = filings.get("last_gstr3b_date")

            # Extract pending deposit info
            # pending_since is critical for interest calculation
            # Interest starts from DAY 1 after due date — no grace period
            # Rate: 18% per annum on unpaid amount
            # Nuance: portal may show pending even after payment due to 24-48hr reflection lag
            pending_deposit = gst.get("pending_deposit", 0)
            pending_since = gst.get("pending_since")

            # Calculate net GST payable
            # ITC sequence: IGST first → remaining IGST against CGST → remaining IGST against SGST
            # CGST credit → CGST then IGST only (cannot touch SGST)
            # SGST credit → SGST then IGST only (cannot touch CGST)
            net_payable = _net_gst_payable(
                cgst_collected,
                sgst_collected,
                igst_collected,
                cgst_available,
                sgst_available,
                igst_available,
            )

            # Check filing status
            # Nil return late fee cap: ₹500 | Regular return late fee cap: ₹2,000
            # No IGST portion in late fee — only CGST and SGST split equally
            # Cap reached? → late fee frozen but interest keeps running indefinitely
            filing = _check_filing_status(
                filing_frequency=filing_frequency,
                gstr3b_status=gstr3b_status,
                last_gstr3b_date=last_gstr3b_date,
                report_date=report_date,
                cgst_collected=cgst_collected,
                sgst_collected=sgst_collected,
                igst_collected=igst_collected,
            )

            # Check pending deposit
            # Interest = pending_amount × 18% × days / 365
            # Starts from day 1 after due date — not after 7 days
            # Excess ITC claimed attracts 24% not 18% — not implemented here
            deposit = _check_pending_deposit(
                pending_deposit=pending_deposit,
                pending_since=pending_since,
                report_date=report_date,
            )

            lines.append("--- NET GST PAYABLE ---")
            lines.append(f"CGST payable: ₹{net_payable.get('cgst_payable', 0):,.2f}")
            lines.append(f"SGST payable: ₹{net_payable.get('sgst_payable', 0):,.2f}")
            lines.append(f"IGST payable: ₹{net_payable.get('igst_payable', 0):,.2f}")
            lines.append(
                f"Total net payable: ₹{net_payable.get('total_payable', 0):,.2f}"
            )
            lines.append(f"Status: {net_payable.get('status')}")
            if export_revenue > 0:
                lines.append(f"Export revenue (LUT, 0% GST): ₹{export_revenue:,.0f}")
                if not lut_registered:
                    # Nuance: without LUT the business must pay IGST on exports upfront
                    # then claim refund — serious cash flow impact
                    lines.append(
                        "WARNING: LUT not registered. Export revenue attracting IGST."
                    )
                    lines.append(
                        "Register LUT immediately to avoid 18% GST outflow on exports."
                    )
            lines.append("")

            lines.append("--- FILING STATUS ---")
            lines.append(f"Status: {filing.get('status')}")
            lines.append(f"Due date: {filing.get('due_date')}")
            if filing.get("days_overdue", 0) > 0:
                lines.append(f"Days overdue: {filing.get('days_overdue')}")
                lines.append(f"CGST late fee: ₹{filing.get('cgst_late_fee', 0):,.2f}")
                lines.append(f"SGST late fee: ₹{filing.get('sgst_late_fee', 0):,.2f}")
                lines.append(f"Total late fee: ₹{filing.get('total_late_fee', 0):,.2f}")
                if filing.get("cap_reached"):
                    lines.append(
                        "Late fee cap reached. No further increase in late fee."
                    )
                    lines.append("However interest on unpaid tax continues at 18% p.a.")
            else:
                lines.append(f"Days remaining: {filing.get('days_left', 0)}")
            lines.append(f"Message: {filing.get('message')}")
            lines.append("")

            lines.append("--- PENDING DEPOSIT ---")
            lines.append(f"Status: {deposit.get('status')}")
            lines.append(f"Pending amount: ₹{deposit.get('pending_deposit', 0):,.2f}")
            if deposit.get("pending_days", 0) > 0:
                lines.append(f"Days pending: {deposit.get('pending_days')}")
                lines.append(
                    f"Interest accrued: ₹{deposit.get('interest_accrued', 0):,.2f}"
                )
            lines.append(f"Message: {deposit.get('message')}")

        else:
            # Unknown status — could be suspended, cancelled, or data error
            # Nuance: suspended GSTIN means business cannot legally issue tax invoices
            # All corporate client contracts become void until reinstated
            lines.append(f"Unknown GST status: {gstin_status}")
            lines.append("Manual review required.")
            lines.append("If GSTIN is suspended — reinstate immediately.")
            lines.append(
                "Suspended GSTIN = cannot issue valid invoices = corporate contracts void."
            )

        return "\n".join(lines)

    except ValueError as e:
        # ValueError comes from helper validation — bad data, insufficient months etc.
        return f"GST analysis validation error: {str(e)}"
    except Exception as e:
        # Catch all — tool must never crash the agent
        # Log the full error for debugging but return clean message to LLM
        return f"GST analysis failed: {str(e)}"


def _check_tds_deposit_deadline(
    tds_pending: float, last_deduction_date: str, report_date: str, section: str
) -> dict:
    import math
    from datetime import date

    from dateutil.relativedelta import relativedelta

    # Case 1: nothing pending
    if not tds_pending:
        return {
            "status": "CLEAR",
            "section": section,
            "tds_pending": 0,
            "interest_accrued": 0.0,
            "message": f"{section}: No TDS pending. All deposits current.",
        }

    # Case 2: pending but no deduction date
    if last_deduction_date is None:
        # 192 salary — use start of current month as reference
        deduction_date = date.fromisoformat(report_date).replace(day=1)
    else:
        deduction_date = date.fromisoformat(last_deduction_date)

    report = date.fromisoformat(report_date)

    # deadline = 7th of following month after deduction
    deadline = (deduction_date + relativedelta(months=1)).replace(day=7)

    days_overdue = (report - deadline).days

    # Case 3: not yet overdue
    if days_overdue <= 0:
        days_left = abs(days_overdue)
        return {
            "status": "DUE_SOON",
            "section": section,
            "tds_pending": tds_pending,
            "deadline": str(deadline),
            "days_left": days_left,
            "interest_accrued": 0.0,
            "message": f"{section}: ₹{tds_pending:,.2f} TDS pending. Deposit by {deadline} ({days_left} days remaining).",
        }

    # Case 4: overdue — calculate interest
    # Interest: 1.5% per month, rounded up to nearest month
    months_overdue = math.ceil(days_overdue / 30)
    interest = round(tds_pending * 0.015 * months_overdue, 2)

    if days_overdue <= 30:
        severity = "OVERDUE"
    else:
        severity = "CRITICAL"

    # expense disallowance risk after 3 months
    disallowance_risk = months_overdue >= 3

    return {
        "status": severity,
        "section": section,
        "tds_pending": tds_pending,
        "deadline": str(deadline),
        "days_overdue": days_overdue,
        "months_overdue": months_overdue,
        "interest_accrued": interest,
        "disallowance_risk": disallowance_risk,
        "message": (
            f"{section}: ₹{tds_pending:,.2f} TDS overdue by {days_overdue} days. "
            f"Interest accrued: ₹{interest:,.2f}. "
            + (
                "EXPENSE DISALLOWANCE RISK — payment may be added back to taxable income."
                if disallowance_risk
                else ""
            )
        ),
    }


def _check_tds_returns_filed(
    tds_returns: dict, total_tds_deducted: float, report_date: str
) -> dict:
    from datetime import date

    DUE_DATES = {
        "form_26q_q1": date(2025, 7, 15),
        "form_26q_q2": date(2025, 10, 15),
        "form_26q_q3": date(2026, 1, 15),
        "form_26q_q4": date(2026, 5, 15),
        "form_24q_q1": date(2025, 7, 31),
        "form_24q_q2": date(2025, 10, 31),
        "form_24q_q3": date(2026, 1, 31),
        "form_24q_q4": date(2026, 5, 31),
    }

    # collect unfiled returns — only check _filed keys, ignore quarterly amount dicts
    not_filed = [
        key for key, value in tds_returns.items() if "_filed" in key and not value
    ]

    if not not_filed:
        return {
            "status": "COMPLIANT",
            "any_overdue": False,
            "overdue_count": 0,
            "total_penalty": 0,
            "overdue_returns": [],
            "message": "All TDS returns filed. No penalties.",
        }

        # get quarter-specific TDS amount for penalty cap
    q_not_filed = []
    for tds_q in not_filed:
        quarter_key = next(
            (q.upper() for q in ["q1", "q2", "q3", "q4"] if q in tds_q), None
        )
        if "26q" in tds_q:
            quarterly_dict = tds_returns.get("quarterly_tds_26q", {})
        elif "24q" in tds_q:
            quarterly_dict = tds_returns.get("quarterly_tds_24q", {})
        else:
            quarterly_dict = {}
        amount = quarterly_dict.get(quarter_key, 0)
        q_not_filed.append((tds_q, amount))

    penalty_tds = []
    report = date.fromisoformat(report_date)

    for q in q_not_filed:
        due_key = q[0].replace("_filed", "")
        if due_key not in DUE_DATES:
            continue
        due_date = DUE_DATES[due_key]
        days_overdue = (report - due_date).days

        if days_overdue <= 0:
            penalty = 0
        else:
            penalty = min(days_overdue * 200, q[1])

        section_271h_risk = days_overdue > 30

        penalty_tds.append(
            {
                "return": q[0],
                "due_date": str(due_date),
                "days_overdue": max(0, days_overdue),
                "tds_amount": q[1],
                "penalty": penalty,
                "section_271h_risk": section_271h_risk,
                "message": (
                    f"{q[0]}: {days_overdue} days overdue. "
                    f"Penalty ₹{penalty:,.0f}. "
                    + (
                        "Section 271H additional penalty risk (₹10,000-₹1,00,000)."
                        if section_271h_risk
                        else ""
                    )
                ),
            }
        )

    total_penalty = sum(x["penalty"] for x in penalty_tds)

    severity = "CRITICAL" if len(penalty_tds) >= 3 else "NON_COMPLIANT"

    return {
        "status": severity,
        "any_overdue": True,
        "overdue_count": len(penalty_tds),
        "total_penalty": total_penalty,
        "overdue_returns": penalty_tds,
        "message": f"{len(penalty_tds)} TDS return(s) overdue. Total penalty: ₹{total_penalty:,.0f}.",
    }


def _analyse_26as_mismatch(tds_deductee: dict, report_date: str) -> dict:

    # Case 1 — no mismatch
    if tds_deductee.get("mismatch_amount", 0) == 0:
        return {
            "status": "CLEAR",
            "mismatch_amount": 0,
            "mismatch_info": [],
            "message": "No mismatch. All TDS credits match Form 26AS.",
        }

    # Case 2 — mismatch exists
    ACTION_MAP = {
        "wrong pan": "Request PAN correction on TRACES portal from client",
        "not yet deposited": "Contact client accounts team for deposit confirmation",
        "timing lag": "Wait 3-4 working days for portal update",
    }

    mismatch_info = []
    for c in tds_deductee.get("client_wise_tds", []):
        if c.get("status") != "mismatch":
            continue

        diff = c.get("tds_in_26as", 0) - c.get("tds_expected", 0)
        mismatch_type = "SHORTAGE" if diff < 0 else "EXCESS"
        mismatch_amount = abs(diff)

        reason = c.get("mismatch_reason", "").lower()
        action = next(
            (v for k, v in ACTION_MAP.items() if k in reason),
            "Manual verification required with client",
        )

        entry = dict(c)  # copy to avoid mutating scenario data
        entry["mismatch_amount"] = mismatch_amount
        entry["mismatch_type"] = mismatch_type
        entry["action_required"] = action
        mismatch_info.append(entry)

    return {
        "status": "TDS_MISMATCH",
        "mismatch_amount": tds_deductee.get("mismatch_amount", 0),
        "mismatch_info": mismatch_info,
        "message": f"₹{tds_deductee.get('mismatch_amount', 0):,.0f} TDS mismatch across {len(mismatch_info)} client(s).",
    }


def _calculate_cash_runway(
    cash_balance: float, total_expenses_ytd: float, months_elapsed: int
) -> dict:

    monthly_burn = total_expenses_ytd / months_elapsed
    runway_months = round((cash_balance / monthly_burn), 2)

    if runway_months >= 6:
        severity = "HEALTHY"
    elif runway_months >= 3:
        severity = "WARNING"
    else:
        severity = "UNHEALTHY"

    return {
        "severity": severity,
        "runway_months": runway_months,
        "monthly_burn": monthly_burn,
        "cash_balance": cash_balance,
        "total_expenses_ytd": total_expenses_ytd,
        "months_elapsed": months_elapsed,
        "message": f"cash runway: {severity} (runway: {runway_months:.1f} months)",
    }


def _calculate_dso(
    accounts_receivable: float, ytd_revenue: float, months_elapsed: int
) -> dict:

    daily_revenue = round(ytd_revenue / (months_elapsed * 30), 2)
    dso = round((accounts_receivable / daily_revenue), 2)

    if dso < 45:
        severity = "HEALTHY"
    elif dso < 90:
        severity = "WARNING"
    else:
        severity = "UNHEALTHY"

    return {
        "severity": severity,
        "dso": dso,
        "daily_revenue": daily_revenue,
        "accounts_receivable": accounts_receivable,
        "ytd_revenue": ytd_revenue,
        "months_elapsed": months_elapsed,
    }


def _calculate_financial_ratios(
    ytd_revenue: float,
    total_expenses_ytd: float,
    accounts_receivable: float,
    accounts_payable: float,
) -> dict:

    gross_margin_pct = round(
        ((ytd_revenue - total_expenses_ytd) / ytd_revenue * 100), 2
    )
    expense_ratio = round((total_expenses_ytd / ytd_revenue * 100), 2)
    receivables_ratio = round((accounts_receivable / ytd_revenue * 100), 2)
    payables_ratio = round((accounts_payable / ytd_revenue * 100), 2)

    return {
        "gross_margin_pct": gross_margin_pct,
        "expense_ratio": expense_ratio,
        "receivables_ratio": receivables_ratio,
        "payables_ratio": payables_ratio,
    }


def _identify_risk_flags(
    runway_months: float,
    dso_days: float,
    gross_margin_pct: float,
    total_tds_pending: float,
    gst_pending_deposit: float,
    any_tds_overdue: bool,
) -> list:

    flags = []
    if runway_months < 3:
        flags.append("CRITICAL: Less than 3 months cash runway")
    if dso_days > 90:
        flags.append("WARNING: DSO above 90 days")
    if gross_margin_pct < 20:
        flags.append("WARNING: Gross margin below 20%")
    if total_tds_pending > 0:
        flags.append(f"TDS pending deposit: ₹{total_tds_pending:,.0f}")
    if gst_pending_deposit > 0:
        flags.append(f"GST pending deposit: ₹{gst_pending_deposit:,.0f}")
    if any_tds_overdue:
        flags.append("TDS returns overdue — vendor credits blocked")
    return flags


def tds_analysis(client_name: str) -> str:
    """
    Analyse complete TDS position for an Indian IT services client.
    Checks TDS deposit deadlines, return filing status, and Form 26AS mismatches.
    Pass the scenario name: healthy, gst_threshold, tds_overdue,
    form_26as_mismatch, or cash_crisis.
    """

    try:
        lines = []
        client = SCENARIOS.get(client_name)
        if client is None:
            return (
                f"Unknown client: {client_name}. Check the client name and try again. "
            )

        tds_summary = client.get("tds_summary")
        if tds_summary is None:
            return f"No TDS summary available for client: {client_name}."
        any_tds_overdue = tds_summary.get("any_overdue", False)
        report_date = str(client.get("report_date"))
        tds_deductor = client.get("tds_deductor", {})
        total_tds_deducted = tds_summary.get("total_tds_deducted_ytd", 0.0)
        lines.append("=== TDS ANALYSIS ===")
        lines.append(f"Report date: {report_date}")
        lines.append(f"Client: {client_name}")
        lines.append(f"Total TDS deducted YTD: ₹{total_tds_deducted:,.0f}")
        lines.append(
            f"Total TDS pending: ₹{tds_summary.get('total_tds_pending', 0):,.0f}"
        )
        lines.append(f"Any overdue: {any_tds_overdue}")
        lines.append("")
        lines.append("--- TDS DEPOSIT STATUS ---")
        for section, data in tds_deductor.items():
            result = _check_tds_deposit_deadline(
                tds_pending=data.get("tds_pending", 0),
                last_deduction_date=data.get("last_deduction_date"),
                report_date=report_date,
                section=section,
            )
            lines.append(
                f"[{section}]\n{json.dumps(result, indent=2, default=str, ensure_ascii=False)}"
            )

        tds_deductee = client.get("tds_deductee", {})
        result_3 = _analyse_26as_mismatch(tds_deductee, report_date)
        lines.append(
            f"[tds_deductee]\n{json.dumps(result_3, indent=2, default=str, ensure_ascii=False)}"
        )

        return "\n".join(lines)

    except Exception as e:
        return f"TDS analysis failed: {str(e)}"


def financial_analysis(client_name: str) -> str:
    client = SCENARIOS.get(client_name, None)
    if client is None:
        return f"Unknown client: {client_name}. Check the client name and try again. "

    try:
        lines = []

        financials = client.get("financials", {})

        if not financials:
            return "No financial data available for this client."

        cash_balance = financials.get("cash_balance", 0)
        expenses_ytd = client.get("expense_breakdown", {})
        if not expenses_ytd:
            return "No expenses information available for this client."

        lines.append("==== FINANCIAL ANALYSIS ====")
        total_expenses_ytd = sum(expenses_ytd.values())
        months_elapsed = client.get("months_elapsed", 0)

        result = _calculate_cash_runway(
            cash_balance, total_expenses_ytd, months_elapsed
        )
        lines.append(
            f"[cash runaway]\n{json.dumps(result, indent=2, default=str, ensure_ascii=False)}"
        )

        accounts_receivable = financials.get("accounts_receivable", 0)
        ytd_revenue = client.get("revenue", {}).get("ytd_revenue", 0)
        accounts_payable = financials.get("accounts_payable", 0)

        runway_months = result.get("runway_months", 0)

        result_dso = _calculate_dso(accounts_receivable, ytd_revenue, months_elapsed)
        lines.append(
            f"[dso]\n{json.dumps(result_dso, indent=2, default=str, ensure_ascii=False)}"
        )

        dso_days = result_dso.get("dso", 0)
        result_ratios = _calculate_financial_ratios(
            ytd_revenue, total_expenses_ytd, accounts_receivable, accounts_payable
        )
        lines.append(
            f"[result_ratios]\n{json.dumps(result_ratios, indent=2, default=str, ensure_ascii=False)}"
        )
        gross_margin_pct = result_ratios.get("gross_margin_pct", 0)
        total_tds_pending = client.get("tds_summary", {}).get("total_tds_pending", 0)
        gst_pending_deposit = client.get("gst", {}).get("pending_deposit", 0)
        total_tds_pending = client.get("tds_summary", {}).get("total_tds_pending", 0)
        any_tds_overdue = client.get("tds_summary", {}).get("any_overdue", False)

        result_risk_flags = _identify_risk_flags(
            runway_months,
            dso_days,
            gross_margin_pct,
            total_tds_pending,
            gst_pending_deposit,
            any_tds_overdue,
        )
        lines.append(
            f"[risk_flags]\n{json.dumps(result_risk_flags, indent=2, default=str, ensure_ascii=False)}"
        )

        return "\n".join(lines)
    except Exception as e:
        return f"FINANCIAL ANALYSIS failed : {str(e)}"
