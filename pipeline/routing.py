#!/usr/bin/env python3
"""Model routing: which model does which job (17 Dec 2026). Rules in guidelines/model-routing.yaml.

  routing.py [component]     print the role table a run of the component would use, and the independence check

Every agent call has a label (write_code, review_45a, ...). The label belongs to a role; the role has a tier
and may have to be independent of other roles (another model family). resolve() gives the model of a label:
agents.models.<label>, else agents.roles.<role>.model, else agents.tiers.<tier>, else agents.model.
"""
import re
import sys
from pathlib import Path

import yaml

ENGINE = Path(__file__).resolve().parent.parent
RULES_FILE = ENGINE / "guidelines" / "model-routing.yaml"


def load_rules(path=RULES_FILE):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def role_of(label, rules):
    for role, r in (rules.get("roles") or {}).items():
        if label in (r.get("labels") or []):
            return role
    return None


def resolve(label, ag, rules, model_key=None):
    """(role, model, source) for one agent call. model_key: the label whose model a resumed call reuses."""
    key = model_key or label
    models = ag.get("models") or {}
    role = role_of(label, rules) or role_of(key, rules)
    for k in dict.fromkeys((label, key)):
        if models.get(k):
            return role, str(models[k]), f"agents.models.{k}"
    if role:
        r = (ag.get("roles") or {}).get(role) or {}
        if r.get("model"):
            return role, str(r["model"]), f"agents.roles.{role}"
        tier = ((rules.get("roles") or {}).get(role) or {}).get("tier")
        if tier and (ag.get("tiers") or {}).get(tier):
            return role, str(ag["tiers"][tier]), f"agents.tiers.{tier}"
    return role, str(ag.get("model") or ""), "agents.model"


def role_models(ag, rules):
    """{role: (model, source)} for every role that has agent labels today, plus roles given a model explicitly."""
    out = {}
    for role, r in (rules.get("roles") or {}).items():
        labels = r.get("labels") or []
        if labels:
            _, model, src = resolve(labels[0], ag, rules)
            out[role] = (model, src)
        elif ((ag.get("roles") or {}).get(role) or {}).get("model"):
            out[role] = (str(ag["roles"][role]["model"]), f"agents.roles.{role}")
    return out


def label_models(ag, rules):
    """{label: model} for every label the routing knows: what the AI risk check must cover."""
    out = {}
    for r in (rules.get("roles") or {}).values():
        for label in r.get("labels") or []:
            out[label] = resolve(label, ag, rules)[1]
    for role, r in (ag.get("roles") or {}).items():
        if (r or {}).get("model"):
            out.setdefault(f"role:{role}", str(r["model"]))
    return out


def family(model, rules, default_model=""):
    name = re.sub(r"^(ollama-cloud/|ollama/|ollama:)", "", str(model or default_model or ""))
    for f in rules.get("families") or []:
        if re.match(f["pattern"], name, re.I):
            return f["family"]
    return None


def independence(ag, rules):
    """(mode, problems): pairs of roles that must be independent but use the same model family."""
    mode = str(ag.get("independence") or rules.get("independence") or "warn")
    rm = role_models(ag, rules)
    problems = []
    for role, r in (rules.get("roles") or {}).items():
        if role not in rm:
            continue
        for other in r.get("independent_of") or []:
            if other not in rm:
                continue
            fa, fb = family(rm[role][0], rules), family(rm[other][0], rules)
            if fa is None or fb is None:
                problems.append(f"{role} ({rm[role][0] or 'default'}) and {other} ({rm[other][0] or 'default'}): "
                                "family unknown, cannot tell whether they are independent")
            elif fa == fb:
                problems.append(f"{role} and {other} both use the {fa} family "
                                f"({rm[role][0] or 'default'}, {rm[other][0] or 'default'})")
    return mode, problems


def table(ag, rules):
    rm = role_models(ag, rules)
    lines = ["| Role | Tier | Steps | Model | Set by | Family |", "|---|---|---|---|---|---|"]
    for role, r in (rules.get("roles") or {}).items():
        m, src = rm.get(role, ("", "not an engine agent yet"))
        lines.append(f"| {role} | {r.get('tier', '')} | {r.get('steps', '')} | {m or 'default'} | {src} | "
                     f"{family(m, rules) if role in rm else ''} |")
    return "\n".join(lines)


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import ai_risk
    prof = {}
    if len(sys.argv) > 1:
        from project import component_dir
        prof = yaml.safe_load((component_dir(sys.argv[1]) / "build.yaml").read_text(encoding="utf-8")) or {}
    ag = ai_risk.agent_settings(prof)
    rules = load_rules()
    print(table(ag, rules))
    mode, problems = independence(ag, rules)
    print(f"\nIndependence ({mode}): " + ("ok" if not problems else f"{len(problems)} problem(s)"))
    for p in problems:
        print(f"  - {p}")


if __name__ == "__main__":
    main()
