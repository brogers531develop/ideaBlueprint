
from .financial_super_agent import enhance_finance
from .marketing_super_agent import enhance_marketing
from .infra_super_agent import enhance_infrastructure
from .legal_super_agent import enhance_legal
from .risk_super_agent import enhance_risk

def enhance_section(section, *, mode=None, **kwargs):
    """
    mode: e.g. "super" | "openai" | "local" | None
    kwargs: future-proofing for new flags
    """
    # If you need mode-specific behavior:
    if mode == "super":
        return enhance_section_super(section, **kwargs)
    if mode == "openai":
        return enhance_section_openai(section, **kwargs)

    # default behavior
    return enhance_section_local(section, **kwargs)