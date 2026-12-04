from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_virtual_company_interface_contract_and_bootstrap_preservation():
    source = (ROOT / "app/static/app.js").read_text()
    public_core = (ROOT / "public/static/app-core.js").read_text()
    bootstrap = (ROOT / "public/static/app.js").read_text()
    css = (ROOT / "app/static/labs.css").read_text()
    public_css = (ROOT / "public/static/labs.css").read_text()

    assert source == public_core
    assert css == public_css
    assert bootstrap != source
    assert "__PLACEAI_PRODUCTION_BOOTSTRAP__" in bootstrap
    assert "/static/app-core.js" in bootstrap

    for marker in (
        "virtualCompanyEnabled",
        "data-view=\\"virtual-company\\"",
        "renderVirtualCompany",
        "data-vc-session-list",
        "data-vc-detail",
        "data-vc-status",
        "vc-simulation-badge",
        "Simulation",
        "simulated professional evidence only",
        "not employment experience or broad mastery",
    ):
        assert marker in source

    for marker in (
        ".virtual-company-workspace",
        ".vc-timeline",
        ".vc-code-editor",
        ".vc-review-options",
        ".vc-simulation-badge",
        "--lab-blue: var(--pa-lock-blue-600, #0068e6)",
        "--lab-navy: var(--pa-lock-navy-900, #001c49)",
    ):
        assert marker in css


def test_virtual_company_progressive_disclosure_copy_is_stage_specific():
    source = (ROOT / "app/static/app.js").read_text()
    onboarding = source.index("Understand the product and your responsibility")
    reproduce = source.index("Reproduce the reported defect")
    implement = source.index("Repair the implementation")
    review = source.index("Defend the root cause")
    complete = source.index("Ticket completed")
    assert onboarding < reproduce < implement < review < complete
    assert "Work the ticket, not a chatbot" in source
    assert "server-owned hidden tests" in source
