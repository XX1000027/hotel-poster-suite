#!/usr/bin/env python3
"""Independent Package v2 route validator: PDF evidence + relation graph + registry."""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODEL = ROOT / "scripts/package_route_model.py"


def load_model():
    spec = importlib.util.spec_from_file_location("package_route_model_independent", MODEL)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load route model: {MODEL}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extract_pdf_text(pdf: pathlib.Path) -> str:
    runtime = pathlib.Path(sys.executable)
    if importlib.util.find_spec('pdfplumber') is None:
        runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3'
    if not runtime.is_file():
        raise RuntimeError('table-aware PDF extraction requires the configured pdfplumber runtime')
    result = subprocess.run([str(runtime), str(ROOT / 'scripts/extract_package_table_source.py'), str(pdf)], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "table-aware PDF extraction failed")
    return json.loads(result.stdout)['text']


def normalized(value: str) -> str:
    return re.sub(r"\s+", "", value).replace('（', '(').replace('）', ')')


def resolve_effective_source(pdf_text: str, facts: dict) -> tuple[str, list[str], list[dict]]:
    """Apply ordered, field-scoped user amendments without changing the PDF.

    source_amendments entries: target (JSON pointer into these facts), context
    (unique source quote), before, after, source=user-current-turn|user-confirmed,
    instruction_ref and instruction_quote. The agent must verify the actual user
    instruction; a nonempty reference is traceability, not semantic proof.
    """
    effective = pdf_text
    errors, applied, final_values = [], [], {}
    entries = facts.get('source_amendments', [])
    if not isinstance(entries, list):
        return pdf_text, ['source_amendments must be an ordered list'], []
    for index, entry in enumerate(entries):
        prefix = f'source_amendments[{index}]'
        if not isinstance(entry, dict) or any(not isinstance(entry.get(k), str) or not entry[k].strip() for k in ('target', 'context', 'before', 'after', 'source', 'instruction_ref', 'instruction_quote')):
            errors.append(f'{prefix}: field, old/new values and user instruction evidence are required'); continue
        if entry['source'] not in {'user-current-turn', 'user-confirmed'}:
            errors.append(f'{prefix}: only explicit user amendments may override the PDF'); continue
        target = entry['target']
        if not re.fullmatch(r'/(?:package_groups|benefits|rules)/[A-Za-z0-9_/-]+', target) or target.endswith(('/id', '/price_refs', '/scope', '/presentation', '/source_amendments')):
            errors.append(f'{prefix}: target must identify one content field, not a routing decision'); continue
        if any(c in entry['before'] + entry['after'] for c in '\r\n') or any(marker in entry['before'] + entry['after'] for marker in ('套餐sku', '共同权益or单店权益', '使用政策')):
            errors.append(f'{prefix}: cannot replace a whole source block or its structural headings'); continue
        compact = normalized(effective)
        context, before = normalized(entry['context']), normalized(entry['before'])
        if not context or not before or compact.count(context) != 1 or context.count(before) != 1:
            errors.append(f'{prefix}: old value must occur exactly once inside a uniquely identified source context'); continue
        start = compact.index(context) + context.index(before)
        # Map whitespace-normalized offsets back to the original source text.
        offsets = [i for i, char in enumerate(effective) if not char.isspace()]
        effective = effective[:offsets[start]] + entry['after'] + effective[offsets[start + len(before) - 1] + 1:]
        final_values[target] = entry['after']
        applied.append({k: entry[k] for k in ('target', 'before', 'after', 'source', 'instruction_ref', 'instruction_quote')})
    for target, after in final_values.items():
        value = facts
        try:
            for key in target.strip('/').split('/'):
                value = value[int(key)] if isinstance(value, list) else value[key]
        except (KeyError, IndexError, TypeError, ValueError):
            errors.append(f'amendment target cannot be resolved: {target}'); continue
        if not isinstance(value, str) or normalized(value) != normalized(after):
            errors.append(f'amendment target {target} does not contain the latest approved value')
    # Invalid or ambiguous amendments never create a partially trusted source.
    return (pdf_text if errors else effective), errors, ([] if errors else applied)


def extract_benefit_ownership(pdf_text: str) -> dict:
    sku_blocks = re.findall(r"套餐sku\s*\d+.*?(?=\n套餐sku\s*\d+|\n共同权益or单店权益|\n使用政策|\Z)", pdf_text, flags=re.S | re.I)
    parsed_skus = []
    for block in sku_blocks:
        prices = re.findall(r"价格[：:]\s*([^\n]+)", block)
        match = re.search(r"权益[：:]\s*(.*)$", block, flags=re.S)
        body = match.group(1).strip() if match else ""
        parsed_skus.append({"prices": prices, "benefit_text": body, "raw": block})
    shared_match = re.search(r"共同权益or单店权益[^\S\n]*(.*?)(?=\n使用政策|\Z)", pdf_text, flags=re.S | re.I)
    shared_text = shared_match.group(1).strip() if shared_match else ""
    return {"skus": parsed_skus, "shared_text": shared_text}


def price_signatures(value: str) -> set[tuple[int, int]]:
    found = {(int(nights), int(amount)) for amount, nights in re.findall(r"(\d+)\s*元(?:起)?\s*(\d+)\s*晚", value)}
    found.update((int(nights), int(amount)) for nights, amount in re.findall(r"(\d+)\s*晚\s*(\d+)\s*元(?:起)?", value))
    # Unitless compact prices are allowed only when the entire field consists
    # of stay/amount pairs. No amounts are inferred from surrounding prose.
    if re.fullmatch(r'(?:\d+\s*晚\s*\d+\s*(?:元(?:起)?)?\s*)+', value.strip()):
        found.update((int(nights), int(amount)) for nights, amount in re.findall(r'(\d+)\s*晚\s*(\d+)', value))
    return found


def validate_price_room_ownership(facts: dict, pdf_text: str) -> tuple[list[str], dict]:
    from collections import Counter

    errors: list[str] = []
    blocks = re.findall(r"套餐sku\s*\d+.*?(?=\n套餐sku\s*\d+|\n共同权益or单店权益|\n使用政策|\Z)", pdf_text, flags=re.S | re.I)
    # Compare room/night/price relationships, not presentation group boundaries.
    observed = Counter()
    valid_blocks = 0
    ignored_empty = 0
    for index, block in enumerate(blocks, 1):
        body = block.partition('\n')[2].strip()
        if not body:
            ignored_empty += 1
            continue
        # Multiple explicit price/room pairs can live in one table cell.
        # Keep that cell intact for benefit ownership; do not invent SKU rows.
        price_room_body = re.split(r"\n\s*权益(?:[：:]|同上(?:\s|$))", body, maxsplit=1)[0]
        price_starts = list(re.finditer(r"(?:^|\n)[^\S\n]*价格[：:]", price_room_body))
        if len(price_starts) > 1:
            segments = [price_room_body[m.start():price_starts[i + 1].start() if i + 1 < len(price_starts) else len(price_room_body)] for i, m in enumerate(price_starts)]
        else:
            segments = [price_room_body]
        for segment in segments:
            # Explicit inline SKU labels are delimiters, never room-name text.
            segment = re.sub(r"(?im)^\s*sku\s*\d+\s*$", "", segment)
            room_match = re.search(r"(?:^|\n)\s*房型[：:]\s*(.*?)(?=\n\s*(?:(?:价格|权益)[：:]|权益同上(?:\s|$))|\Z)", segment, re.S)
            room_text = room_match.group(1).strip() if room_match else ""
            # Bracket-led complete names on separate lines are distinct rooms;
            # other line wraps stay joined, preserving the legacy delimiters.
            room_text = re.sub(r"\n\s*(?=【)", "、", room_text)
            # Consecutive complete room names each ending in 房 are separate
            # entries; ordinary wrapped descriptions are still joined.
            room_text = re.sub(r"(?<=房)\s*\n\s*(?=[^\n、/／]+房(?:\s*$|\s*\n))", "、", room_text)
            rooms = [room for room in re.split(r"[/／、]+", normalized(room_text)) if room]
            price_match = re.search(r"(?:^|\n)\s*价格[：:]\s*(.*?)(?=\n\s*(?:房型|权益)[：:]|\Z)", segment, re.S)
            prices = price_signatures(price_match.group(1)) if price_match else set()
            if not rooms or not prices:
                errors.append(f"PDF SKU block {index} has content but no verifiable room/price relationship")
                continue
            valid_blocks += 1
            observed.update((room, nights, amount) for room in rooms for nights, amount in prices)
    if not valid_blocks:
        errors.append("no valid PDF SKU room/price relationships found")
    planned = Counter()
    matched = 0
    for group in facts.get("package_groups", []):
        group_prices = {}
        for price in group.get('prices', []):
            price_id = str(price.get('id'))
            signatures = price_signatures(str(price.get('label', '')))
            if price_id in group_prices or not signatures:
                errors.append(f"invalid or duplicate price {price_id!r} in package group {group.get('id')}")
            group_prices[price_id] = signatures
        used_refs = set()
        relationships = Counter()
        for room_group in group.get("room_groups", []):
            refs = {str(ref) for ref in room_group.get('price_refs', [])}
            rooms = [normalized(str(room)) for room in room_group.get('rooms', [])]
            if not refs or not rooms or '' in rooms or refs - group_prices.keys():
                errors.append(f"invalid room/price binding in room group {room_group.get('id')}")
            used_refs.update(refs)
            for ref in refs:
                relationships.update((room, nights, amount) for room in rooms for nights, amount in group_prices.get(ref, set()))
        if group_prices.keys() - used_refs:
            errors.append(f"unbound prices in package group {group.get('id')}: {sorted(group_prices.keys() - used_refs)}")
        if relationships and not relationships - observed:
            matched += 1
        planned.update(relationships)
    missing, extra = observed - planned, planned - observed
    if missing:
        errors.append(f"price relationship mismatch: missing room/night/price relationships {sorted(missing.elements())}")
    if extra:
        errors.append(f"price relationship mismatch: unsupported or duplicate room/night/price relationships {sorted(extra.elements())}")
    return errors, {"pdf_sku_blocks": len(blocks), "valid_pdf_skus": valid_blocks, "ignored_empty_pdf_skus": ignored_empty, "matched_package_groups": matched, "verified_relationships": sum(observed.values()) if not errors else 0}


def validate_html_benefit_bindings(facts: dict, html_text: str) -> tuple[list[str], dict]:
    from html.parser import HTMLParser
    class BindingText(HTMLParser):
        """Read only the named carrier, including inline text, not later siblings.

        Static hidden/script content is excluded; computed CSS visibility is
        still owned by the existing browser validation.
        """
        VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
                'link', 'meta', 'param', 'source', 'track', 'wbr'}
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack = []
            self.records = {}
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            parent = self.stack[-1] if self.stack else (None, None, False)
            ignored = (parent[2] or tag in {'script', 'style', 'template'} or
                       'hidden' in attrs or attrs.get('aria-hidden') == 'true' or
                       bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\s*(?:!important\s*)?(?:;|$)', attrs.get('style', ''), re.I)))
            record = parent[1]
            if 'data-benefit-binding-id' in attrs:
                record = {'refs': set(re.split(r'[\s,]+', (attrs.get('data-price-refs') or '').strip())) - {''},
                          'parts': [], 'closed': False}
                self.records.setdefault(attrs['data-benefit-binding-id'], []).append(record)
            if tag not in self.VOID:
                self.stack.append((tag, record, ignored))
        def handle_endtag(self, tag):
            for index in range(len(self.stack) - 1, -1, -1):
                if self.stack[index][0] == tag:
                    for offset in range(len(self.stack) - 1, index - 1, -1):
                        record = self.stack[offset][1]
                        parent_record = self.stack[offset - 1][1] if offset else None
                        if record is not None and record is not parent_record:
                            record['closed'] = True
                    del self.stack[index:]
                    break
        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            if tag not in self.VOID:
                self.handle_endtag(tag)
        def handle_data(self, data):
            if self.stack:
                _, record, ignored = self.stack[-1]
                if record is not None and not ignored:
                    record['parts'].append(data)
    parser = BindingText()
    parser.feed(html_text)
    parser.close()
    errors: list[str] = []
    bindings = [binding for binding in (facts.get("benefits") or {}).get("bindings", []) if binding.get("scope") == "per_price"]
    for binding in bindings:
        binding_id = str(binding.get("id", ""))
        records = parser.records.get(binding_id, [])
        if not records:
            errors.append(f"HTML is missing per-price benefit binding marker {binding_id!r}")
            continue
        if len(records) != 1:
            errors.append(f"HTML benefit binding {binding_id} has duplicate carriers")
            continue
        record = records[0]
        if not record['closed']:
            errors.append(f"HTML benefit binding {binding_id} carrier is not closed")
        declared_refs = record['refs']
        expected_refs = {str(ref) for ref in binding.get("price_refs") or []}
        if declared_refs != expected_refs:
            errors.append(f"HTML benefit binding {binding_id} price refs mismatch: expected={sorted(expected_refs)}, rendered={sorted(declared_refs)}")
        visible_text = ''.join(record['parts'])
        for item in binding.get("items") or []:
            if normalized(str(item.get("label", ""))) not in normalized(visible_text):
                errors.append(f"HTML benefit binding {binding_id} is missing item {item.get('label')!r}")
    return errors, {"required_per_price_bindings": len(bindings)}


def validate_benefit_ownership(facts: dict, pdf_text: str) -> tuple[list[str], dict]:
    errors: list[str] = []
    observed = extract_benefit_ownership(pdf_text)
    benefits = facts.get("benefits") or {}
    shared_items = benefits.get("shared_items") or []
    bindings = benefits.get("bindings") or []
    compact_shared = normalized(observed["shared_text"])
    for item in shared_items:
        quote = str(item.get("evidence_quote", "")).strip()
        if not quote or normalized(quote) not in compact_shared:
            errors.append(f"shared benefit evidence is not inside PDF common-benefits region: {quote!r}")

    price_labels = {
        str(price.get("id", "")): str(price.get("label", ""))
        for group in facts.get("package_groups", [])
        for price in group.get("prices", [])
    }
    covered_sku_indexes: set[int] = set()
    for binding in bindings:
        if binding.get("scope") != "per_price":
            continue
        target_indexes: set[int] = set()
        for ref in binding.get("price_refs") or []:
            label = normalized(price_labels.get(str(ref), ""))
            matches = [index for index, sku in enumerate(observed["skus"]) if label and label in normalized(sku["raw"])]
            if not matches:
                errors.append(f"per-price benefit binding cannot locate price {ref!r} in a PDF SKU block")
            target_indexes.update(matches)
        for item in binding.get("items") or []:
            quote = str(item.get("evidence_quote", "")).strip()
            if not quote or not any(normalized(quote) in normalized(observed["skus"][index]["benefit_text"]) for index in target_indexes):
                errors.append(f"per-price benefit evidence is not inside its referenced PDF SKU: {quote!r}")
        covered_sku_indexes.update(target_indexes)

    sku_indexes_with_benefits = {index for index, sku in enumerate(observed["skus"]) if normalized(sku["benefit_text"])}
    if sku_indexes_with_benefits and not bindings:
        errors.append("PDF contains SKU-local benefits but source_facts_v2.benefits.bindings is empty")
    uncovered = sorted(sku_indexes_with_benefits - covered_sku_indexes)
    if uncovered and any(binding.get("scope") == "per_price" for binding in bindings):
        errors.append(f"PDF SKU-local benefits are not covered by per-price bindings: SKU indexes {uncovered}")
    if shared_items and not compact_shared:
        errors.append("plan declares shared benefits but PDF common-benefits region is empty")
    if benefits.get("scope") in {"shared_all", "mixed"} and compact_shared and not shared_items:
        errors.append("PDF contains a common-benefits region but source_facts_v2.benefits.shared_items is empty")
    return errors, {
        "sku_blocks": len(observed["skus"]),
        "sku_blocks_with_benefits": len(sku_indexes_with_benefits),
        "shared_region_present": bool(compact_shared),
        "declared_shared_items": len(shared_items),
        "declared_bindings": len(bindings),
    }


def validate_rule_ownership(facts: dict, pdf_text: str) -> tuple[list[str], dict]:
    """Verify every declared rule item against the PDF policy region."""
    rules = facts.get("rules") or {}
    match = re.search(r"使用政策\s*(.*?)(?=门店信息|\Z)", pdf_text, flags=re.S | re.I)
    region = match.group(1).strip() if match else ""
    compact_region = normalized(region)
    items = list(rules.get("items") or [])
    for binding in rules.get("bindings") or []:
        if isinstance(binding, dict):
            items.extend(binding.get("items") or [])
    errors: list[str] = []
    for item in items:
        quote = str(item.get("evidence_quote", "")).strip() if isinstance(item, dict) else ""
        if not quote or normalized(quote) not in compact_region:
            errors.append(f"rule evidence is not inside PDF policy region: {quote!r}")
    if rules.get("scope") != "none" and compact_region and not items:
        errors.append("PDF contains a policy region but source_facts_v2.rules has no items or bindings")
    return errors, {"policy_region_present": bool(compact_region), "declared_rule_items": len(items)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True, type=pathlib.Path)
    parser.add_argument("--plan", required=True, type=pathlib.Path)
    parser.add_argument("--module-id", default="package-main")
    parser.add_argument("--html", type=pathlib.Path)
    parser.add_argument("--report", required=True, type=pathlib.Path)
    args = parser.parse_args()
    errors: list[str] = []
    pdf = args.pdf.expanduser().resolve()
    plan_path = args.plan.expanduser().resolve()
    if not pdf.is_file(): errors.append(f"source PDF missing: {pdf}")
    if not plan_path.is_file(): errors.append(f"asset plan missing: {plan_path}")
    relation = ""
    candidates: list[str] = []
    ranked_candidates: list[str] = []
    evidence_checked = 0
    benefit_ownership = {}
    price_room_ownership = {}
    html_benefit_bindings = {}
    rule_ownership = {}
    applied_amendments = []
    if not errors:
        model = load_model()
        try:
            pdf_text = extract_pdf_text(pdf)
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append(f"source table extraction failed: {exc}")
            pdf_text = ""
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        modules = [m for m in plan.get("modules", []) if str(m.get("id", "")) == args.module_id]
        if not modules:
            errors.append(f"package module not found: {args.module_id}")
        else:
            route = modules[0].get("package_route") or {}
            for key in ("source_facts", "eligible_layouts", "recommended_layout", "price_room_binding", "benefit_scope", "container_relationship"):
                if key in route:
                    errors.append(f"{key} is retired; source_facts_v2 and the Package registry are authoritative")
            for index, item in enumerate(route.get("candidate_assessment") or []):
                if isinstance(item, dict) and "priority" in item:
                    errors.append(f"candidate_assessment[{index}].priority is retired")
                if isinstance(item, dict) and "status" in item:
                    errors.append(f"candidate_assessment[{index}].status is retired")
            facts = route.get("source_facts_v2") or {}
            errors.extend(model.validate_source_facts_v2(facts))
            effective_text, amendment_errors, applied_amendments = resolve_effective_source(pdf_text, facts)
            errors.extend(amendment_errors)
            if not errors:
                relation = model.relation_signature(facts)
                candidates = sorted(model.derive_candidates_v2(facts))
                ranked_candidates = model.rank_candidates_v2(facts)
                if route.get("relation_signature") != relation:
                    errors.append(f"relation signature mismatch: graph={relation}, plan={route.get('relation_signature')}")
                if "eligible_layouts" in route:
                    errors.append("eligible_layouts is retired; ranked_candidates is authoritative")
                if "recommended_layout" in route:
                    errors.append("recommended_layout is retired; ranked_candidates plus selection_override are authoritative")
                declared_ranked = [str(v).upper() for v in route.get("ranked_candidates", [])]
                if declared_ranked != ranked_candidates:
                    errors.append(f"ranked candidate mismatch: graph={ranked_candidates}, plan={declared_ranked}")
                expected_assessment = model.candidate_assessment_v2(facts)
                if route.get("candidate_assessment") != expected_assessment:
                    errors.append("candidate_assessment must be the harness-generated v2 assessment")
                selected = str(route.get("selected_layout", "")).upper()
                resolved, override_errors = model.selected_layout_v2(
                    facts, route.get("selection_override"), {"user-current-turn", "full-poster-contract"}
                )
                errors.extend(override_errors)
                if not ranked_candidates or selected != resolved:
                    errors.append(f"selected layout {selected or 'none'} is not the default or recorded compatible choice for relation {relation}")
                compact_pdf = normalized(effective_text)
                evidence = facts.get("source_evidence") or []
                if not evidence:
                    errors.append("source_facts_v2.source_evidence must contain exact effective-source quotes (PDF plus approved field amendments)")
                for item in evidence:
                    quote = str(item.get("quote", "")).strip() if isinstance(item, dict) else ""
                    if not quote or normalized(quote) not in compact_pdf:
                        errors.append(f"source evidence quote not found in effective source (PDF plus approved field amendments): {quote!r}")
                    else:
                        evidence_checked += 1
                ownership_errors, benefit_ownership = validate_benefit_ownership(facts, effective_text)
                errors.extend(ownership_errors)
                rule_errors, rule_ownership = validate_rule_ownership(facts, effective_text)
                errors.extend(rule_errors)
                price_room_errors, price_room_ownership = validate_price_room_ownership(facts, effective_text)
                errors.extend(price_room_errors)
                if (facts.get("benefits") or {}).get("bindings"):
                    if not args.html or not args.html.expanduser().is_file():
                        errors.append("final HTML is required when Package has bound benefits")
                    else:
                        html_errors, html_benefit_bindings = validate_html_benefit_bindings(facts, args.html.expanduser().read_text(encoding="utf-8"))
                        errors.extend(html_errors)
    result = {"status":"passed" if not errors else "failed","pdf":str(pdf),"plan":str(plan_path),"source_basis":"PDF plus explicit field amendments","applied_amendments":applied_amendments,"relation_signature":relation,"ranked_candidates":ranked_candidates,"evidence_quotes_checked":evidence_checked,"benefit_ownership":benefit_ownership,"rule_ownership":rule_ownership,"price_room_ownership":price_room_ownership,"html_benefit_bindings":html_benefit_bindings,"errors":errors}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__": raise SystemExit(main())
