"""Turn a Resolution into readable Markdown for the terminal or a ticket note."""

from .schema import Resolution


def to_markdown(r: Resolution) -> str:
    out = [
        "# Resolution",
        "",
        f"**Summary:** {r.summary}",
        f"**Product area:** {r.product_area.value}  ",
        f"**Severity:** {r.severity.value}  ",
        f"**Confidence:** {r.confidence.value}  ",
        f"**Known issue?** {r.known_issue}",
        "",
        "## Most likely fix",
        r.resolution,
        "",
        "## Likely causes",
    ]
    for c in r.likely_causes:
        out.append(f"- **{c.cause}** ({c.likelihood.value}) - {c.evidence}")

    if r.clarifying_questions:
        out += ["", "## Ask the customer"]
        out += [f"- {q}" for q in r.clarifying_questions]

    out += ["", "## Troubleshooting steps"]
    for i, s in enumerate(r.troubleshooting_steps, 1):
        out.append(f"{i}. **{s.title}**  ")
        out.append(f"   {s.detail}")
        if s.command.strip():
            out += ["", "   ```powershell", *("   " + line for line in s.command.splitlines()), "   ```"]
        out.append(f"   - Expected: {s.expected_result}")
        out.append(f"   - If it fails: {s.if_it_fails}")

    e = r.escalation
    out += ["", "## Escalation", f"**Escalate to Microsoft:** {'yes' if e.needed else 'only if needed'}. {e.when}"]
    out += [f"- Collect: {item}" for item in e.what_to_collect]

    if r.references:
        out += ["", "## References"]
        out += [f"- [{ref.title}]({ref.url})" for ref in r.references]

    if r.assumptions:
        out += ["", "## Assumptions (guesses to confirm)"]
        out += [f"- {a}" for a in r.assumptions]

    out += ["", "## Reply to the customer", "", r.customer_reply, ""]
    return "\n".join(out)
