ENUM = {"attack_vector": ["NETWORK","ADJACENT","LOCAL","PHYSICAL"], "attack_complexity": ["LOW","HIGH"],
        "privileges_required": ["NONE","LOW","HIGH"], "user_interaction": ["NONE","REQUIRED"],
        "scope": ["UNCHANGED","CHANGED"], "confidentiality": ["NONE","LOW","HIGH"],
        "integrity": ["NONE","LOW","HIGH"], "availability": ["NONE","LOW","HIGH"]}
SCHEMA = {"type": "object", "properties": {k: {"type": "string", "enum": v} for k, v in ENUM.items()},
          "required": list(ENUM), "additionalProperties": False}
SYSTEM = "You score software vulnerabilities with CVSS v3.1. Respond only with a JSON object."
USER = ("Assign the eight CVSS v3.1 base metrics to the vulnerability described below.\nAllowed values:\n"
        + "\n".join(f"{k}: {', '.join(v)}" for k, v in ENUM.items()) + "\n\nDescription:\n{text}")
SHORT = dict(zip(("AV","AC","PR","UI","S","C","I","A"), ENUM))
def vector(d):
    try: return {s: d[k][0] for s, k in SHORT.items()} if all(d[k] in ENUM[k] for k in ENUM) else None
    except (KeyError, TypeError): return None
