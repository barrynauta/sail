"""AI risk check of a run: the EU AI Act tier of the system and the data level of what the run feeds to AI.

Used by check_gate.py (step 30b: the gate fails when this check fails) and by run.py (no step starts
when it fails, also with --from). The classification and the allow-list are in guidelines/ai-risk.yaml
of the engine (PROVISIONAL, to confirm against the AI@EC risk-level guidance); a project file with the
same name overrides it per key.

Declared once in the governance layer of the project, governance/ai-risk.yaml (the outer ring of the
life cycle: set by the people who own governance, not per component):

  ai_risk:
    ai_act_tier: minimal          # prohibited, high-risk, limited, minimal (the system being built)
    data_level: 1                 # 1 PA, 2 Commission use, 3 SNC, 4 EU classified (what runs feed to AI)
    rationale: why these two values
    confirmed_by: name of the person who checked it (required for high-risk and data level 3)
    account: corporate            # CNECT condition 3; 'personal' fails, empty is a warning
    account_exception:            # only with account personal: accepted_by, date, scope (until optional);
                                  # the run then passes with a warning that names the exception

Type of work: `work: commission` (the default when nothing is said) follows the rules above. `work: personal`
is for a project of your own, outside Commission work: any account, no data level, and one simple rule instead,
`private_data: false` or `true` (private data, passwords, keys). With true only a local model may be used.
Material of the Commission is never personal work: a data_level above 1 is then an error. The rest of the engine,
its gates and its tests, is the same for both. work_types in guidelines/ai-risk.yaml holds the differences.

Every component inherits it. A component may only make it stricter (build.yaml ai_risk with a higher
data_level or a stricter tier, for example a run fed with Jira content), never looser; a looser value
is an error. project.yaml ai_risk is read as the governance value when governance/ai-risk.yaml is absent.

The provider is agents.provider (build.yaml or project.yaml); without it, agents.command 'claude'
means the Anthropic API, or AWS Bedrock or Google Vertex when CLAUDE_CODE_USE_BEDROCK or
CLAUDE_CODE_USE_VERTEX is set (then the EU-region provider of the allow-list is assumed).

Run alone: python3 pipeline/ai_risk.py <component>   (exit 0 when it passes)
"""
import datetime
import os
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from project import CFG, ENGINE, ROOT, component_dir  # noqa: E402
import routing  # noqa: E402

NOTE = "provisional, to confirm against the AI@EC risk-level guidance"


def load_policy():
    pol = yaml.safe_load((ENGINE / "guidelines/ai-risk.yaml").read_text(encoding="utf-8"))
    own = ROOT / "guidelines/ai-risk.yaml"
    if own.exists():
        pol = {**pol, **(yaml.safe_load(own.read_text(encoding="utf-8")) or {})}
    return pol


TIER_ORDER = ["minimal", "limited", "high-risk", "prohibited"]


def governance():
    f = ROOT / "governance/ai-risk.yaml"
    if f.exists():
        doc = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        return doc.get("ai_risk", doc), str(f.relative_to(ROOT))
    return (CFG.get("ai_risk") or {}), "project.yaml"


def declared(prof, errors=None):
    """Governance value, made stricter (never looser) by the component's build.yaml ai_risk."""
    gov, _ = governance()
    own = (prof or {}).get("ai_risk") or {}
    out = {**gov}
    for k, v in own.items():
        if k == "work" and work_type(own) != work_type(gov):
            if errors is not None and gov:
                errors.append(f"component work {v} differs from governance {work_type(gov)}: only the governance layer sets it")
            if gov:
                continue
        if k == "private_data" and gov.get("private_data") is True and v is not True:
            if errors is not None:
                errors.append("component private_data is looser than governance true")
            continue
        if k == "data_level" and gov.get("data_level") is not None:
            try:
                if int(v) < int(gov["data_level"]):
                    if errors is not None:
                        errors.append(f"component data_level {v} is looser than governance {gov['data_level']}")
                    continue
            except (TypeError, ValueError):
                pass
        if k == "ai_act_tier" and gov.get("ai_act_tier") in TIER_ORDER and v in TIER_ORDER:
            if TIER_ORDER.index(v) < TIER_ORDER.index(gov["ai_act_tier"]):
                if errors is not None:
                    errors.append(f"component ai_act_tier {v} is looser than governance {gov['ai_act_tier']}")
                continue
        out[k] = v
    return out


def work_type(ai):
    """commission unless the governance layer says otherwise, so silence never loosens a rule."""
    return str((ai or {}).get("work") or "commission").strip().lower()


def agent_settings(prof):
    pa, ca = CFG.get("agents") or {}, (prof or {}).get("agents") or {}
    return {**pa, **ca, "models": {**(pa.get("models") or {}), **(ca.get("models") or {})}}


def model_provider(model, ag, policy=None, env=os.environ):
    """The provider a model name belongs to (models of guidelines/ai-risk.yaml); 'run' means the run's provider."""
    for m in (policy or load_policy()).get("models") or []:
        if re.match(m["pattern"], str(model or "")):
            return run_provider(ag, env) if m["provider"] == "run" else m["provider"]
    return None


def run_provider(ag, env=os.environ):
    if ag.get("provider"):
        return ag["provider"]
    if os.path.basename(str(ag.get("command") or "claude")) == "claude":
        if env.get("CLAUDE_CODE_USE_BEDROCK"):
            return "aws-bedrock-eu"
        if env.get("CLAUDE_CODE_USE_VERTEX"):
            return "google-vertex-eu"
        return "anthropic-api"
    return None


def check(prof, policy=None, env=os.environ):
    """Returns (passed, errors, warnings, summary dict)."""
    pol = policy or load_policy()
    errors, warnings = [], []
    ai = declared(prof, errors)
    if not ai:
        return False, ["no ai_risk in the governance layer (governance/ai-risk.yaml: ai_act_tier, data_level, rationale, confirmed_by)"], [], {}
    tiers, levels, provs = pol["ai_act_tiers"], pol["data_levels"], pol["providers"]
    work = work_type(ai)
    if work not in pol["work_types"]:
        errors.append(f"work '{work}' is not one of {', '.join(pol['work_types'])}")
    personal = work == "personal"
    tier = str(ai.get("ai_act_tier", "")).strip()
    if tier not in tiers:
        errors.append(f"ai_act_tier '{tier}' is not one of {', '.join(tiers)}")
    elif tier == "prohibited":
        errors.append("ai_act_tier prohibited: a prohibited AI practice is never built")
    try:
        level = int(ai.get("data_level"))
    except (TypeError, ValueError):
        level = None
    if personal:
        if ai.get("data_level") is not None and level != 1:
            errors.append(f"data_level '{ai.get('data_level')}' with work personal: material above level 1 is Commission work")
        private = ai.get("private_data")
        if not isinstance(private, bool):
            errors.append("work personal needs private_data: false or true (private data, passwords, keys)")
        # One level of its own, read by the provider check below.
        level = "private" if private is not False else "shareable"
        levels = pol["work_types"]["personal"]["levels"]
    elif level not in levels:
        errors.append(f"data_level '{ai.get('data_level')}' is not one of {', '.join(map(str, levels))}")
    if not str(ai.get("rationale") or "").strip():
        errors.append("ai_risk has no rationale")
    who = str(ai.get("confirmed_by") or "").strip()
    lv = levels.get(level, {}) if level in levels else {}
    if tier == "high-risk" and not who:
        errors.append("ai_act_tier high-risk needs confirmed_by")
    if lv.get("needs_confirmed_by") and not who:
        errors.append(f"data_level {level} needs confirmed_by")
    if not who and not errors:
        warnings.append("confirmed_by is empty: nobody has checked the classification yet")
    acct = str(ai.get("account") or "").strip().lower()
    exc = ai.get("account_exception") or {}
    if personal:
        pass                     # your own project: your own account is the normal case
    elif acct == "personal":
        # A personal account passes only with a recorded exception: who accepted it, when, and for what
        # (for example research only, nothing goes to production, until a corporate environment exists).
        missing = [k for k in ("accepted_by", "date", "scope") if not str(exc.get(k) or "").strip()]
        if missing:
            errors.append("account personal: CNECT condition 3 asks for corporate accounts; "
                          f"an account_exception needs {', '.join(missing)}")
        else:
            warnings.append(f"account personal under exception: accepted by {exc['accepted_by']} on {exc['date']}, "
                            f"scope: {exc['scope']}" + (f", until: {exc['until']}" if exc.get("until") else ""))
    elif not acct:
        warnings.append("account not declared (CNECT condition 3: corporate accounts, not personal ones)")

    ag = agent_settings(prof)
    rp = run_provider(ag, env)
    allowed = set(lv.get("providers") or [])
    used = {}
    # Every model a role resolves to (guidelines/model-routing.yaml), next to the default and agents.models.
    pairs = dict([("default", ag.get("model") or "")] + sorted((ag.get("models") or {}).items()))
    for key, model in sorted(routing.label_models(ag, routing.load_rules()).items()):
        if key not in pairs and model != (ag.get("model") or ""):
            pairs[key] = model
    for key, model in pairs.items():
        model = str(model or "")
        prov = None
        for m in pol.get("models") or []:
            if re.match(m["pattern"], model):
                prov = rp if m["provider"] == "run" else m["provider"]
                break
        if prov is None:
            errors.append(f"model '{model}' ({key}) is not in the allow-list models of guidelines/ai-risk.yaml")
            continue
        used.setdefault(prov, []).append(f"{key}={model or 'default'}")
    for prov, keys in used.items():
        cls = (provs.get(prov) or {}).get("class") if prov else None
        if cls is None:
            errors.append(f"provider '{prov}' ({', '.join(keys)}) is not in the allow-list providers")
        elif level in levels and cls not in allowed:
            errors.append(f"provider {prov} ({cls}) is not allowed at data level {level}"
                          f" ({levels[level]['name']}); allowed: {', '.join(sorted(allowed)) or 'none'}")
        elif not personal and level in levels and int((provs.get(prov) or {}).get("max_level", 4)) < level:
            errors.append(f"provider {prov} is cleared up to data level {provs[prov]['max_level']}, not {level}"
                          f" ({levels[level]['name']})")
    if level == 4:
        errors.append("data_level 4: no AI tool may receive this material")
    tools = set(ag.get("allowed_tools") or [])
    bad_tools = sorted(tools & set(lv.get("forbid_tools") or []))
    if bad_tools:
        errors.append(f"agents.allowed_tools has {', '.join(bad_tools)}, not allowed at data level {level}")
    summary = {"work": work, "ai_act_tier": tier, "data_level": level, "data_level_name": lv.get("name", "?"),
               "providers": {p: (provs.get(p) or {}).get("class", "?") for p in used},
               "models": [k for ks in used.values() for k in ks], "confirmed_by": who, "account": acct, "account_exception": exc or None,
               "rationale": str(ai.get("rationale") or "").strip(), "status": pol.get("status", NOTE)}
    return not errors, errors, warnings, summary


def markdown(passed, errors, warnings, s):
    md = ["## AI risk (step 30b)", "",
          f"**{'PASSED' if passed else 'NOT PASSED'}.** Classification and allow-list are in guidelines/ai-risk.yaml"
          + ("." if (s or {}).get("work") == "personal" else f": {NOTE}."), ""]
    if s:
        md += ["| Item | Value |", "|---|---|",
               f"| Type of work | {s['work']} |",
               f"| EU AI Act tier of the system | {s['ai_act_tier']} |",
               f"| Data level fed to AI | {s['data_level']} ({s['data_level_name']}) |",
               f"| Providers | {', '.join(f'{p} ({c})' for p, c in s['providers'].items()) or 'none'} |",
               f"| Models | {', '.join(s['models'])} |",
               f"| Confirmed by | {s['confirmed_by'] or '(nobody yet)'} |",
               f"| Account | {s['account'] or '(not declared)'} |",
               f"| Rationale | {s['rationale']} |", ""]
    if errors:
        md += ["### Refused", ""] + [f"- {e}" for e in errors] + [""]
    if warnings:
        md += ["### Warnings", ""] + [f"- {w}" for w in warnings] + [""]
    return md


def acknowledgement(models, year=None, policy=None, work="commission"):
    """The line every deliverable made with AI carries: CNECT condition 7, or the plain one of personal work."""
    pol = policy or load_policy()
    names = sorted({m for m in models if m and m != "default"})
    tools = "Claude Code (Anthropic" + (", models " + ", ".join(names) if names else "") + ")"
    line = (pol["work_types"].get(work) or {}).get("acknowledgement") or pol["acknowledgement"]
    return line.format(year=year or datetime.date.today().year, tools=tools)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    comp = component_dir(sys.argv[1])
    prof = yaml.safe_load((comp / "build.yaml").read_text(encoding="utf-8")) if (comp / "build.yaml").exists() else {}
    passed, errors, warnings, s = check(prof)
    print("\n".join(markdown(passed, errors, warnings, s)))
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
