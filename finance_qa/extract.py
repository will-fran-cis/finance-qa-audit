"""The facts a model extracts from one Canada.ca page, as a validated Pydantic schema.

Every field is required but nullable: the model must include it, and writes
null when the page doesn't state it, instead of filling it in from memory.
The descriptions are sent to the model as part of the schema.
"""
from typing import Literal, Optional

from pydantic import BaseModel, Field

NOT_STATED = "Null if the page doesn't say."


class Eligibility(BaseModel):
    """Who can open or contribute to the account."""
    min_age: Optional[int] = Field(
        description=f"Youngest age at which a person can open the account or contribute. {NOT_STATED}")
    max_age: Optional[int] = Field(
        description="Age in whose year contributions must stop, e.g. 71 for 'until December 31 "
                    f"of the year you turn 71'. {NOT_STATED}")
    must_be_resident: Optional[bool] = Field(
        description=f"True if the person must be a resident of Canada. {NOT_STATED}")
    first_time_home_buyer_required: Optional[bool] = Field(
        description=f"True if only first-time home buyers qualify. {NOT_STATED}")


class TaxTreatment(BaseModel):
    """How contributions and withdrawals are taxed."""
    contributions_deductible: Optional[bool] = Field(
        description=f"True if contributions can be deducted from taxable income. {NOT_STATED}")
    withdrawals_taxable: Optional[bool] = Field(
        description="True if withdrawals are taxed as income. For the FHSA, answer for a "
                    f"qualifying home purchase. {NOT_STATED}")


class StructuredResponse(BaseModel):
    """Facts about one registered account, taken only from the given page."""
    account: Literal["TFSA", "RRSP", "FHSA"] = Field(
        description="The account the page is about.")
    annual_limit_dollars: Optional[int] = Field(
        description="Dollar limit on contributions for 2026, as a whole number, e.g. 7000. "
                    f"{NOT_STATED}")
    income_percent_limit: Optional[float] = Field(
        ge=0, le=1,
        description="Contribution limit as a share of income, as a decimal between 0 and 1, "
                    f"e.g. 0.18 for 18%. {NOT_STATED}")
    lifetime_limit_dollars: Optional[int] = Field(
        description=f"Most you can ever contribute in total, in dollars, e.g. 40000. {NOT_STATED}")

    eligibility: Eligibility
    tax_treatment: TaxTreatment
