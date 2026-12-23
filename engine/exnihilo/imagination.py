"""Imagination engine (Gen 29): discover unbuilt capability combinations in the adjacent possible.

An idea skeleton is (problem domain, capability A, capability B): two technologies with DIFFERENT functional roles
(e.g. perceive speech + reach people) applied to a problem domain. Plumbing (languages, web frameworks, databases)
is not a capability and never forms an idea. History = every project before a cutoff; nothing after it is read.

Mechanisms (EX NIHILO principles applied to ideas):
  exaptation   a pair proven together in OTHER domains, never used in this domain   (Gen 17: function moves domains)
  adjacent     two capabilities each established in this domain, never combined anywhere yet (Kauffman/Tria adjacent possible)
  rising       growth of each capability over the last 12 months vs the 12 before breaks ties toward the frontier
  diversity    at most 3 candidates per technology per domain (no single gradient)
Controls: `frequency` samples unseen pairs by independence expectation; `obvious` takes the most expected unseen pairs.
No outcome (prize) is ever read by a generator.
"""
import math
import random
from collections import Counter, defaultdict
from itertools import combinations

ROLES = {
    'perceive_vision': 'opencv mediapipe yolo google-cloud-vision google-vision clarifai tesseract cv2 computer-vision cnn microsoft-cognitive-services',
    'speech_to_text': 'whisper google-web-speech-api assemblyai wit.ai deepgram speech-recognition',
    'text_to_speech': 'elevenlabs fishaudio google-text-to-speech text-to-speech',
    'reason_llm': 'openai gemini chatgpt gpt cohere claude llama groq langchain huggingface llm transformers anthropic cerebras perplexity gpt-4 gpt-3',
    'learn_model': 'tensorflow pytorch keras scikit-learn sklearn machine-learning deep-learning torch tensorflow.js sagemaker ml kaggle',
    'understand_text': 'natural-language-processing nltk spacy ibm-watson google-translate sentiment-analysis',
    'retrieve_memory': 'pinecone chromadb elasticsearch neo4j rag vector-database weaviate',
    'act_agent': 'letta mastra fetch.ai mcp uipath selenium browserbase agents autogen crewai',
    'sense_physical': 'arduino raspberry-pi esp32 esp8266 sensors particle bluetooth iot hardware myo leap-motion mqtt pebble',
    'actuate_physical': 'servo led 3dprinting motors robotics',
    'locate': 'google-maps mapbox gps google-places google-directions google-geocoding leaflet.js esri openstreetmap mapkit',
    'external_data': 'openweathermap newsapi yelp spotify twitter youtube rapidapi google-calendar facebook-graph beautiful-soup tweepy brightdata',
    'ledger_trust': 'solidity blockchain ethereum web3 polygon metamask hardhat chainlink ipfs truffle solana near hedera filecoin nft ethers.js web3.js wagmi openzeppelin moralis sui',
    'move_money': 'stripe square plaid capital-one',
    'immersive_3d': 'unity unreal-engine oculus vuforia arkit arcore ar vr augmented-reality echoar sparkar lensstudio microsoft-hololens google-cardboard three.js webgl godot',
    'reach_people': 'twilio sendgrid discord slack telegram facebook-messenger discord.py vapi',
    'realtime_stream': 'socket.io websockets webrtc livekit',
    'visualize_data': 'd3.js chart.js plotly matplotlib tableau seaborn powerbi',
    'voice_assistant': 'amazon-alexa alexa voiceflow dialogflow google-assistant',
    'mobile_device': 'android-studio android swift flutter react-native kotlin ios swiftui expo.io xcode ionic objective-c iphone-sdk',
}
ROLE_OF = {t: r for r, ts in ROLES.items() for t in ts.split()}

DOMAINS = {
    'health': 'health medical patient patients doctor doctors hospital disease symptom symptoms medication medicine clinic diagnosis',
    'mental_health': 'mental stress anxiety depression mood wellbeing wellness therapy meditation loneliness',
    'education': 'learn learning student students education teacher teachers study tutor course classroom',
    'environment': 'climate carbon sustainability sustainable environment environmental recycling waste energy emissions pollution',
    'finance': 'finance financial money budget budgeting invest investing bank banking payment payments savings stock',
    'accessibility': 'accessibility accessible blind deaf visually impaired disability disabilities',
    'food': 'food recipe recipes meal meals cooking nutrition diet grocery groceries restaurant',
    'mobility': 'traffic transit transportation driving parking bike commute vehicle',
    'safety': 'safety emergency disaster crime rescue wildfire earthquake flood',
    'community': 'community volunteer volunteers neighbors donate donation donations charity nonprofit homeless',
    'work': 'productivity meeting meetings resume job jobs interview interviews hiring',
    'play': 'game games gaming music art story stories',
    'fitness': 'fitness workout workouts exercise sport sports gym posture',
    'agriculture': 'farm farmers farming agriculture crop crops garden gardening',
    'security': 'security privacy password scam scams fraud phishing',
    'travel': 'travel trip trips tourism tourist hotel',
}
DOMAIN_OF = {w: d for d, ws in DOMAINS.items() for w in ws.split()}
GENERATORS = ('exaptation', 'adjacent', 'portfolio', 'frequency', 'obvious')


def profile(row):
    """(domains, capability tags) of a compact project row: domains from its own words, capabilities from its tags."""
    words = [t for t in row['tok'] if not t.startswith('t:')]
    return {DOMAIN_OF[w] for w in words if w in DOMAIN_OF}, sorted({t for t in row['tags'] if t in ROLE_OF})


def key(a, b):
    return (a, b) if a < b else (b, a)


def ideas_of(domains, caps):
    for d in domains:
        for a, b in combinations(caps, 2):
            if ROLE_OF[a] != ROLE_OF[b]: yield (d, a, b)


class History:
    """Counts from projects that ENDED before the cutoff (ordinal day)."""
    def __init__(self, rows, cutoff):
        self.tag_dom, self.pair_dom, self.pair_all = defaultdict(Counter), defaultdict(Counter), Counter()
        recent, older = Counter(), Counter()
        for r in rows:
            if r['n'] >= cutoff: continue
            doms, caps = profile(r)
            pairs = [key(a, b) for a, b in combinations(caps, 2) if ROLE_OF[a] != ROLE_OF[b]]
            self.pair_all.update(pairs)
            for d in doms:
                self.tag_dom[d].update(caps); self.pair_dom[d].update(pairs)
            age = cutoff - r['n']
            if age < 365: recent.update(caps)
            elif age < 730: older.update(caps)
        rs, os_ = sum(recent.values()) or 1, sum(older.values()) or 1
        self.growth = {t: math.log(((recent[t] + 1) / rs) / ((older[t] + 1) / os_)) for t in ROLE_OF}

    def unseen(self, d, min_tag=1):
        tags = [t for t, c in self.tag_dom[d].items() if c >= min_tag]
        for a, b in combinations(sorted(tags), 2):
            if ROLE_OF[a] != ROLE_OF[b] and self.pair_dom[d][(a, b)] == 0: yield a, b


def _diverse(scored, k):
    out, per = [], Counter()
    for _, (a, b) in sorted(scored, key=lambda x: (-x[0], x[1])):
        if per[a] < 3 and per[b] < 3: out.append((a, b)); per[a] += 1; per[b] += 1
        if len(out) == k: break
    return out


def generate(h, kind, k_per_domain=20, seed=0):
    """Return a set of (domain, a, b) idea skeletons from history h."""
    rng = random.Random(f'{seed}:{kind}'); out = set()
    for d in DOMAINS:
        if kind == 'portfolio':
            half = k_per_domain // 2
            ex = generate_one(h, d, 'exaptation', half, rng); ad = generate_one(h, d, 'adjacent', k_per_domain - half, rng, exclude=ex)
            out |= {(d, a, b) for a, b in ex + ad}
        else:
            out |= {(d, a, b) for a, b in generate_one(h, d, kind, k_per_domain, rng)}
    return out


def generate_one(h, d, kind, k, rng, exclude=()):
    td = h.tag_dom[d]; g = h.growth; exclude = set(exclude)
    if kind == 'exaptation':
        scored = [(math.log(h.pair_all[(a, b)] + 1) + g[a] + g[b], (a, b))
                  for (a, b), c in h.pair_all.items() if c >= 5 and h.pair_dom[d][(a, b)] == 0 and (a, b) not in exclude]
        return _diverse(scored, k)
    cands = [p for p in h.unseen(d) if p not in exclude]
    if kind == 'adjacent':
        scored = [(math.log(td[a]) + math.log(td[b]) + g[a] + g[b], (a, b)) for a, b in cands
                  if td[a] >= 3 and td[b] >= 3 and h.pair_all[(a, b)] == 0]
        return _diverse(scored, k)
    if kind == 'obvious':
        return [p for _, p in sorted(((-td[a] * td[b], (a, b)) for a, b in cands))[:k]]
    if kind == 'frequency':
        if not cands: return []
        weights = [td[a] * td[b] for a, b in cands]; out = set()
        for _ in range(k * 20):
            out.add(rng.choices(cands, weights)[0])
            if len(out) == k: break
        return sorted(out)
    raise ValueError(kind)


def describe(idea):
    d, a, b = idea
    return f"{d.replace('_', ' ')}: {a} ({ROLE_OF[a].replace('_', ' ')}) + {b} ({ROLE_OF[b].replace('_', ' ')})"
