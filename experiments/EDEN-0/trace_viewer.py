"""A simple step-through viewer for an EDEN-0 decision trace (rei/eden_trace.py): one self-contained HTML file.

    py -3.12 -I experiments/EDEN-0/trace_viewer.py TRACE.jsonl VIEWER.html

For each step: the grid and REI's decision (candidates, scores, the reason) are shown first; "What did she expect?"
reveals the model's prediction and the competing hypotheses; "Advance" reveals what happened, which predictions failed,
which hypotheses were eliminated or synthesized, and whether the revision changed her next choice. Every sentence is
rendered from recorded fields. "I chose this because..." appears only when the selector's own scores single out the
action. Agreement is shown as program counts, never as a confidence percentage.
"""
import html
import json
import sys
from pathlib import Path


def _grid(g, agent):
    if not g:
        return ''
    ax, ay = agent
    rows = []
    for y, r in enumerate(g):
        rows.append(' '.join('@' if (x, y) == (ax, ay) else str(v) for x, v in enumerate(r)))
    return '\n'.join(rows)


def _vals(preds):
    return ' vs '.join(f"{p['value']} ({p['programs']} program{'s' if p['programs'] != 1 else ''})" for p in preds)


def steps(events):
    by_id = {e['event']: e for e in events}
    out, last_plan = [], None
    for e in events:
        if e['kind'] == 'STRATEGY_FINISHED' and e['source'] == 'plan':
            last_plan = e['outputs'].get('actions')
        if e['kind'] != 'KNOWLEDGE_ACQUIRED':
            continue
        dec = next((by_id[d] for d in e['deps'] if by_id.get(d, {}).get('kind') == 'CANDIDATE_SELECTED'), None)
        dis = next((x for x in events if x['kind'] == 'HYPOTHESES_DISAGREE' and dec and dec['event'] in x['deps']), None)
        after = [x for x in events if e['event'] in x['deps'] and x['kind'] in ('PREDICTION_FAILED', 'HYPOTHESIS_REJECTED',
                                                                              'HYPOTHESIS_CREATED', 'MODEL_REVISED', 'KNOWLEDGE_REUSED')]
        s = {'step': e['inputs']['step'], 'action': e['inputs']['action'], 'grid': _grid(e['inputs'].get('grid_before'), e['inputs']['before']['agent']),
             'decision': [], 'expect': [], 'outcome': [], 'grid_after': _grid(e['outputs'].get('grid_after'), e['outputs']['observed']['agent'])}
        a = s['action']
        if dec is None:
            s['decision'].append(f"Following the plan over the learned model{': ' + str(last_plan) if last_plan else ''}; next action {a}.")
        else:
            o = dec['outputs']; cands = dec['inputs']['candidates']
            s['decision'].append('Candidates: ' + '; '.join(
                f"action {c['action']}: disagreement {c['disagreement']}, novelty {c['novelty']}" for c in cands if c['score'] is not None))
            if o['reason'] == 'score':
                for f in (o.get('chosen_factors') or []):
                    if len(f['predictions']) > 1:
                        s['decision'].append(f"These models predict different outcomes if I take action {a}: "
                                             f"{f['component']} = {_vals(f['predictions'])}.")
                    elif f['unseen']:
                        s['decision'].append(f"I have never observed {f['component']} for {f['row']}, so my programs only generalize there.")
                ch = next(c for c in cands if c['action'] == a)
                if o['tied']:
                    s['decision'].append(f"Actions {o['tied']} tie at score {o['best_score']}; I took the smallest id, {a}.")
                else:
                    s['decision'].append(f"I chose action {a} because its score {ch['score']} (disagreement {ch['disagreement']} + "
                                         f"novelty {ch['novelty']}) is the highest of the candidates.")
                if ch['novelty'] and not ch['disagreement']:
                    s['decision'].append('Novelty decided it: this action tests a cell context I have never experienced.')
            elif o['reason'] == 'navigation':
                s['decision'].append(f"No action here is informative; I take the first step ({a}) toward the nearest state where one is.")
            else:
                s['decision'].append('Nothing informative is reachable.')
        x = e['outputs']['expected']
        if x is None:
            s['expect'].append(f"My model has no grounded prediction for action {a} yet (its effect has never been observed).")
        else:
            s['expect'].append(f"I expect to be at {x['agent']} with scalars {x['scalars']}" + (', reaching the goal.' if x.get('goal') else '.'))
        if dis:
            for f in dis['outputs']['components']:
                s['expect'].append(f"My surviving hypotheses disagree on {f['component']}: {_vals(f['predictions'])}.")
        ob = e['outputs']['observed']
        s['outcome'].append(f"I ended at {ob['agent']} with scalars {ob['scalars']}" + (', at the goal.' if ob.get('goal') else '.'))
        fails = any(y['kind'] == 'PREDICTION_FAILED' and y['outputs']['components'] for y in after)
        if e['outputs']['surprise']:
            s['outcome'].append('That contradicts my prediction.')
        elif x is not None and fails:
            s['outcome'].append('As my leading hypothesis predicted; competing hypotheses were contradicted:')
        elif x is not None:
            s['outcome'].append('As predicted.')
        elif fails:
            s['outcome'].append('I had no full prediction for this action, but some of my component hypotheses could be checked:')
        else:
            s['outcome'].append('I had no prediction to check.')
        for y in after:
            if y['kind'] == 'PREDICTION_FAILED':
                for c in y['outputs']['components']:
                    s['outcome'].append(f"{c['component']}: {len(c['wrong'])} hypothes{'is' if len(c['wrong']) == 1 else 'es'} predicted "
                                        f"{sorted({str(w['predicted']) for w in c['wrong']})}, but {c['observed']} happened "
                                        f"({', '.join(w['id'] for w in c['wrong'])}).")
            elif y['kind'] == 'HYPOTHESIS_REJECTED' and y['source'] == 'schema':
                s['outcome'].append(f"The schema I brought from an earlier world does not fit {y['outputs']['component']}; I synthesize it from scratch.")
            elif y['kind'] == 'HYPOTHESIS_REJECTED':
                s['outcome'].append(f"Eliminated {len(y['outputs']['hypotheses'])}: " + ', '.join(h['id'] for h in y['outputs']['hypotheses']) + '.')
            elif y['kind'] == 'HYPOTHESIS_CREATED':
                for h in y['outputs']['hypotheses']:
                    s['outcome'].append(f"New hypothesis {h['id']}: {h['program']}")
            elif y['kind'] == 'KNOWLEDGE_REUSED' and y['source'] == 'schema':
                s['outcome'].append(f"I reused a schema from an earlier world for {y['outputs']['component']}: "
                                    f"{len(y['outputs']['hypotheses'])} instantiation(s) fit every row so far.")
            elif y['kind'] == 'MODEL_REVISED':
                for c in y['outputs']['components']:
                    s['outcome'].append(f"No hypothesis for {c['component']} survived (or its inputs were rebuilt); resynthesized: "
                                        f"{len(c['old'])} -> {len(c['new'])} hypotheses.")
                im = y['outputs'].get('impact')
                if im:
                    o, n = im['old_model'], im['revised_model']
                    s['outcome'].append(f"Did it matter? With the old model I would next choose {o['next_action']}, with the revised "
                                        f"model {n['next_action']}" + (' (the same action).' if im['same_next_action'] else '.'))
                    s['outcome'].append(f"Plan from here: old model {o['plan']}, revised model {n['plan']}"
                                        + (' (the same plan).' if im['same_plan'] else '.'))
        out.append(s)
    return out


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>EDEN-0 decision trace</title>
<style>body{font-family:system-ui,sans-serif;max-width:880px;margin:2em auto;line-height:1.45}
pre{background:#f4f4f4;padding:.6em;display:inline-block}button{margin:.3em .4em .3em 0;padding:.4em .9em}
.box{border:1px solid #ccc;border-radius:6px;padding:.6em 1em;margin:.6em 0}.hid{display:none}h2{margin-bottom:.2em}</style>
</head><body><h1>EDEN-0: what did REI expect?</h1>
<p>Step through REI's own decisions. Everything shown is from her trace (observations, actions, outcomes, her own
hypotheses); nothing comes from the world's hidden rules.</p>
<div><button onclick="go(-1)">&larr; Previous</button><button onclick="go(1)">Next step &rarr;</button>
<span id="pos"></span></div>
<div class="box"><h2 id="title"></h2><pre id="grid"></pre><div id="dec"></div></div>
<button id="bexp" onclick="show('exp')">What did she expect?</button>
<div class="box hid" id="exp"></div>
<button id="badv" onclick="show('out')">Advance (take the action)</button>
<div class="box hid" id="out"></div>
<script>
const S = __DATA__; let i = 0;
function li(a){return a.map(t=>'<p>'+t.replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</p>').join('')}
function render(){const s=S[i]; document.getElementById('pos').textContent=' step '+(i+1)+' of '+S.length;
 document.getElementById('title').textContent='Step '+s.step+': action '+s.action;
 document.getElementById('grid').textContent=s.grid; document.getElementById('dec').innerHTML=li(s.decision);
 document.getElementById('exp').innerHTML=li(s.expect); document.getElementById('out').innerHTML=li(s.outcome)+
 (s.grid_after?'<pre>'+s.grid_after+'</pre>':''); ['exp','out'].forEach(k=>document.getElementById(k).classList.add('hid'));}
function show(k){document.getElementById(k).classList.remove('hid')}
function go(d){i=Math.max(0,Math.min(S.length-1,i+d)); render()}
render();
</script></body></html>"""


def write(trace, out):
    with open(trace, encoding='utf-8') as fh:
        events = [json.loads(l) for l in fh if l.strip()]
    data = json.dumps(steps(events)).replace('</', '<\\/')
    Path(out).write_text(PAGE.replace('__DATA__', data), encoding='utf-8')


if __name__ == '__main__':
    write(sys.argv[1], sys.argv[2])
