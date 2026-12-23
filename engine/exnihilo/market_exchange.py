"""Gen 26: conventions between agents — capability exchange valued by the importer.

Two engines explore different worlds. Periodically each may import abstractions from
the other. Value is not a score we choose: an import is accepted only if it opens new
distinctions (input partitions) on the *importer's* own self-made conditions, measured
exactly as in sleep. The exporter is credited in a ledger. No probes or tasks are read.
"""
from __future__ import annotations
import copy
from .cosmos import (expanded, partition_of, child_partitions, infer, redundant, size, digest, dump)


def distinctions(s):
    """Partitions the engine already knows, per root, on its persisted condition sets."""
    conds = s.get('condition_sets', {}); known = {}
    for t in s['trials']:
        if not t.get('novel') or not t.get('ok'): continue
        w = s['worlds'].get(t['world'])
        if not w or w.get('law') or w['root'] not in conds: continue
        e = expanded(w, t['program'], s['lib'])
        if e is None: continue
        known.setdefault(w['root'], set()).add(partition_of(e, conds[w['root']], digest(conds[w['root']])))
    return known


def value_to(s, entry, known):
    """Importer-defined value: new distinctions the abstraction opens one operator away."""
    conds = s.get('condition_sets', {}); best = (0, None)
    for root, w in sorted(s['worlds'].items()):
        if w['depth'] != 0 or w['kind'] != entry['input_kind'] or root not in conds: continue
        q = entry['program']
        try: outk = infer(q, w['kind'], {})
        except ValueError: continue
        if redundant(q): continue
        key = digest(conds[root])
        opened = {p for p in child_partitions(q, conds[root], key, outk) if len(set(p)) > 1 and p not in known.get(root, set())}
        if len(opened) > best[0]: best = (len(opened), root)
    return best


def exchange(importer, exporter, n, limit=2, name_in='A', name_out='B'):
    known = distinctions(importer); offers = []
    for pid, entry in sorted(exporter['lib'].items()):
        if pid in importer['lib'] or 'abstraction' not in entry: continue
        v, root = value_to(importer, entry, known)
        if v >= 1: offers.append((v, pid, root, entry))
    offers.sort(key=lambda o: (-o[0], o[1])); accepted = []
    for v, pid, root, entry in offers[:limit]:
        copy_entry = copy.deepcopy(entry); copy_entry.update(world=root, born=n, imported_from=name_out, import_value=v)
        importer['lib'][pid] = copy_entry; accepted.append({'abstraction': pid, 'value': v, 'root': root})
    ledger = importer.setdefault('market', {'imports': [], 'credit_to': {}})
    for a in accepted:
        ledger['imports'].append({'trial': n, 'from': name_out, **a})
        ledger['credit_to'][name_out] = ledger['credit_to'].get(name_out, 0) + a['value']
    return accepted
