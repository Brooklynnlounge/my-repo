"""The structured shape of a ticket resolution."""

from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class ProductArea(str, Enum):
    EXCHANGE_ONLINE = "Exchange Online"
    OUTLOOK = "Outlook"
    TEAMS = "Teams"
    SHAREPOINT_ONEDRIVE = "SharePoint / OneDrive"
    ENTRA_ID = "Entra ID (identity, sign-in, MFA)"
    INTUNE = "Intune / device management"
    M365_APPS = "Microsoft 365 Apps (Word, Excel, PowerPoint, activation)"
    ADMIN_LICENSING = "Admin center / licensing / billing"
    PURVIEW = "Purview / compliance"
    DEFENDER = "Defender / security"
    OTHER = "Other"


class Level(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class LikelyCause(BaseModel):
    cause: str
    likelihood: Level
    evidence: str = Field(description="What in the ticket points to this cause.")


class TroubleshootingStep(BaseModel):
    title: str
    detail: str = Field(description="What to do, where to click, in plain language.")
    command: str = Field(
        description="PowerShell or CLI command for this step, or an empty string if none."
    )
    expected_result: str
    if_it_fails: str = Field(description="What to do next if this step does not fix it.")


class Escalation(BaseModel):
    needed: bool
    when: str = Field(description="The condition under which to open a Microsoft support case.")
    what_to_collect: List[str] = Field(
        description="Logs, IDs and screenshots to gather before escalating."
    )


class Reference(BaseModel):
    title: str
    url: str


class Resolution(BaseModel):
    summary: str = Field(description="One or two sentences restating the customer's problem.")
    known_issue: str = Field(
        description="Yes, No or Not found, with the incident or message center ID and source if any."
    )
    product_area: ProductArea
    severity: Severity
    likely_causes: List[LikelyCause]
    clarifying_questions: List[str] = Field(
        description="Questions to ask the customer if key facts are missing."
    )
    troubleshooting_steps: List[TroubleshootingStep]
    resolution: str = Field(description="The most likely fix, stated directly.")
    escalation: Escalation
    references: List[Reference] = Field(
        description="Only Microsoft pages that appeared in the research notes."
    )
    customer_reply: str = Field(
        description="A professional, empathetic customer-facing email the engineer can send as is."
    )
    confidence: Level
    assumptions: List[str] = Field(
        description="Guesses made because the ticket did not say; each one is a guess."
    )
