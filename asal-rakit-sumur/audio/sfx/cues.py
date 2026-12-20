"""Sound-effect cue sheet: each cue is tied to the same word anchors the animation uses (story.py)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
T = json.load(open(os.path.join(ROOT, 'timing.json'))); WD = T['words']
def W(i, d=0): return WD[i]['f0'] + d
P0 = W(133, 22)
# id: (ElevenLabs sound-generation prompt, seconds)
SOUNDS = {
    'dig':      ('a steel hoe chopping into damp soil, single hit, close', 0.8),
    'gush':     ('water suddenly gushing up from the ground with a splash', 1.6),
    'whoosh':   ('quick cartoon whoosh, short swish', 0.6),
    'thud':     ('person landing on dirt ground, soft thud with a little dust', 0.6),
    'rope':     ('rope sliding through hands, bucket lowering into a well', 1.6),
    'plop':     ('small bucket dropping into well water, deep splash with echo', 1.2),
    'collapse': ('dirt wall collapsing into a well, rumbling crumble of soil and stones', 2.2),
    'mudsplash':('heavy clumps of mud falling into water, thick splash', 1.0),
    'ring':     ('heavy concrete ring dropping and landing with a deep thump', 0.9),
    'rain':     ('sudden heavy tropical rain on a village yard with a roll of thunder', 9.0),
    'trickle':  ('muddy rainwater trickling over ground into a hole', 3.0),
    'trowel':   ('trowel scraping wet cement on bricks, laying bricks', 2.5),
    'bleat':    ('a single goat bleat, short and surprised', 1.0),
    'bigsplash':('a goat falling into a well, big splash with echo', 1.4),
    'laugh':    ('a man laughing loudly and mockingly, short hearty laugh', 1.8),
    'bricks':   ('bricks being stacked one on another, clacking', 1.6),
    'pour':     ('pouring a bucket of water onto the ground', 1.6),
    'cement':   ('wet cement being poured and smoothed with a trowel', 2.4),
    'flow':     ('water flowing down a small concrete gutter', 2.5),
    'leaves':   ('dry leaves rustling and falling from a tree', 2.0),
    'bird':     ('a bird flapping its wings and chirping as it flies past', 1.4),
    'lid':      ('a wooden lid sliding over a well and landing with a thump', 1.2),
    'creak':    ('a wooden hatch creaking open', 0.9),
    'rub':      ('a rope rubbing and grinding against a rough stone edge while being pulled', 3.0),
    'hammer':   ('hammer nailing wood posts, a few hits', 2.0),
    'clank':    ('metal pulley wheel clanking into place', 0.8),
    'pulley':   ('a metal pulley wheel spinning as rope runs over it, squeaky', 3.0),
    'steps':    ('footsteps walking on dirt, a few steps', 1.6),
    'sparkle':  ('magical sparkle chime, short', 1.0),
    'reveal':   ('warm magical whoosh reveal with chimes', 2.0),
    'tiptoe':   ('cartoon sneaky tiptoe footsteps', 1.6),
    'clang':    ('a metal bucket slamming into a wooden beam, clang', 0.8),
    'drench':   ('a bucket of water splashing down on a person, big splash', 1.4),
    'flop':     ('a small cap falling on the ground, soft flop', 0.6),
    'ambience': ('calm rural Indonesian village yard ambience, distant chickens and birds, light breeze, no music', 22.0),
}
# (scene frame, sound id, gain dB)
CUES = [(f, 'dig', -6) for f in (6, 17, 28, 39, 50, 61)] + [
    (W(6), 'gush', -4), (W(6, 7), 'whoosh', -10), (W(6, 19), 'thud', -8), (W(8, 2), 'rope', -10), (W(10, 12), 'plop', -8),
    (W(17, -2), 'collapse', -4), (W(17, 10), 'mudsplash', -8), (W(19, 4), 'whoosh', -10),
    (W(22, 6), 'ring', -6), (W(22, 15), 'ring', -8), (W(22, 24), 'ring', -8), (W(22, 33), 'ring', -9),
    (W(28, -10), 'rain', -6), (W(30, -6), 'trickle', -10), (W(36, 6), 'trowel', -10),
    (W(48), 'bleat', -6), (W(52, 8), 'bigsplash', -4), (W(52, 10), 'laugh', -6),
    (W(54), 'bricks', -8), (W(59, 4), 'pour', -8), (W(66), 'cement', -9), (W(70), 'pour', -10), (W(73, 8), 'flow', -10),
    (W(76, -6), 'leaves', -9), (W(78, -24), 'bird', -8), (W(79, 11), 'plop', -12), (W(81, 4), 'laugh', -6),
    (W(85), 'whoosh', -10), (W(87, 2), 'lid', -6), (W(90, -6), 'creak', -8), (W(92), 'rub', -8),
    (W(98, 4), 'hammer', -7), (W(101), 'clank', -6), (W(101, 8), 'pulley', -10), (W(106, -2), 'pulley', -8),
    (W(112, -12), 'steps', -9), (W(114, 7), 'mudsplash', -10), (W(115, 9), 'mudsplash', -10), (W(118, 6), 'laugh', -6),
    (W(122), 'sparkle', -8), (W(128), 'reveal', -8),
    (P0 + 2, 'tiptoe', -8), (P0 + 24, 'whoosh', -8), (P0 + 24, 'pulley', -9), (P0 + 33, 'clang', -4), (P0 + 42, 'drench', -3),
    (P0 + 58, 'flop', -8), (W(136, 6), 'pulley', -12),
]
if __name__ == '__main__':
    json.dump(dict(sounds=SOUNDS, cues=CUES), open(os.path.join(ROOT, 'audio', 'sfx', 'cues.json'), 'w'), indent=1)
    print(len(CUES), 'cues,', len(SOUNDS), 'sounds')
