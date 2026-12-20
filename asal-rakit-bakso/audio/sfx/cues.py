"""Sound-effect cue sheet for 'Gerobak Bakso': every cue sits on the same word anchors the animation uses (story.py)."""
import json, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
T = json.load(open(os.path.join(ROOT, 'timing.json'))); WD = T['words']
def W(i, d=0): return WD[i]['f0'] + d
def WE(i, d=0): return WD[i]['f1'] + d
# id: (ElevenLabs sound-generation prompt, seconds)
SOUNDS = {
    'pot':      ('a heavy aluminium cooking pot full of soup set down on a wooden table, slosh and clunk', 1.0),
    'cheer':    ('short happy cartoon "ta-da" sting, small', 0.8),
    'hammer':   ('hammer nailing wood, three quick hits', 1.4),
    'castor':   ('small metal castor wheels rolling fast on a dirt road, rattling', 2.4),
    'whoosh':   ('quick cartoon whoosh, short swish', 0.6),
    'scrape':   ('wooden cart scraping and bumping against a concrete wall, stuck, grinding', 2.0),
    'laugh':    ('a man laughing loudly and mockingly, short hearty laugh', 1.8),
    'clunk':    ('heavy wooden cart dropping onto two big wheels, clunk', 0.7),
    'boing':    ('cartoon boing, heavy pot bouncing', 0.6),
    'roll':     ('big bicycle-type wheels of a wooden food cart rolling on a dirt alley, soft creak', 2.6),
    'crash':    ('a wooden food cart tipping forward and slamming nose-first into the ground, soup splash', 1.4),
    'steps':    ('footsteps walking on dirt, a few steps', 1.6),
    'slurp':    ('a woman sipping soup from a bowl, slurp', 0.8),
    'brr':      ('cartoon shiver, teeth chattering, brrr', 0.9),
    'ignite':   ('gas stove igniting with a click and a whoomp of flame', 1.0),
    'wind':     ('strong gust of wind blowing through a village street, leaves rustling', 2.8),
    'fizzle':   ('small gas flame blown out, puff', 0.6),
    'tin':      ('thin tin sheet metal being bent and nailed, wobbly metallic', 1.6),
    'bump':     ('cart wheels hitting a road speed bump, hard jolt', 0.6),
    'clatter':  ('ceramic bowls and plastic sauce bottles falling on a road, clatter', 1.6),
    'drawer':   ('a wooden drawer sliding open and closed', 0.9),
    'buzz':     ('several house flies buzzing around food', 3.5),
    'swat':     ('swatting at flies with a hand, swish swish', 0.9),
    'glass':    ('a glass display cabinet being set down, glassy clink', 0.8),
    'tap':      ('a fly bumping into a glass window, tiny tap', 0.3),
    'motor':    ('a small motorbike passing by on a dirt road', 2.2),
    'ting':     ('a metal spoon striking a ceramic bowl once, clear ting', 0.5),
    'rain':     ('sudden heavy tropical rain on a village street with a roll of thunder', 6.0),
    'cicada':   ('hot midday tropical cicadas buzzing', 2.4),
    'sparkle':  ('magical sparkle chime, short', 1.0),
    'reveal':   ('warm magical whoosh reveal with chimes', 2.0),
    'tiptoe':   ('cartoon sneaky tiptoe footsteps', 1.6),
    'meow':     ('a cat meowing sharply, alert', 0.8),
    'hiss':     ('an angry cat hissing and yowling while chasing', 1.4),
    'scamper':  ('running footsteps and a cat scampering in a chase, cartoon', 3.0),
    'ambience': ('calm Indonesian kampung street ambience, distant chickens, birds and a far motorbike, light breeze, no music', 22.0),
}
# (scene frame, sound id, gain dB)
CUES = [
    (W(3, 2), 'pot', -6), (W(8), 'cheer', -12), (W(25), 'hammer', -8), (W(27, 4), 'clunk', -9),
    (W(28), 'castor', -9), (W(30), 'whoosh', -10), (W(35, 0), 'scrape', -7), (W(38), 'scrape', -9),
    (W(39, -4), 'laugh', -8), (W(43), 'hammer', -8), (W(45), 'clunk', -6), (W(53), 'boing', -9),
    (W(57), 'roll', -10), (W(61, 4), 'roll', -10), (W(66, 4), 'roll', -11),
    (W(71, 4), 'crash', -4), (W(72), 'laugh', -6),
    (W(76), 'clunk', -10), (W(77), 'hammer', -8), (W(82), 'hammer', -8),
    (W(85, 20), 'roll', -10), (W(86), 'whoosh', -10), (W(88, 4), 'slurp', -7), (W(90), 'brr', -6), (W(91, 4), 'laugh', -6),
    (W(96), 'clunk', -10), (W(99, -2), 'ignite', -6),
    (W(100, -6), 'wind', -6), (W(103), 'fizzle', -6), (W(107), 'tin', -8), (W(109), 'wind', -10), (W(110), 'ignite', -10),
    (W(114, 8), 'roll', -10), (W(115, 10), 'bump', -4), (W(115, 14), 'clatter', -5), (W(119), 'laugh', -5),
    (W(126), 'hammer', -9), (W(129), 'drawer', -7), (W(131, 2), 'bump', -10),
    (W(131, -6), 'buzz', -9), (W(133), 'swat', -8), (W(134, 2), 'swat', -8),
    (W(141), 'glass', -6), (W(146, 4), 'tap', -10), (W(147, 4), 'tap', -10), (W(152, -10), 'motor', -12),
    (W(155, -10), 'roll', -11), (W(162), 'laugh', -5),
    (W(166), 'ting', -4), (W(170), 'ting', -2), (W(171), 'ting', -2), (W(172), 'ting', -2), (W(172, 8), 'steps', -9),
    (W(174), 'cicada', -10), (W(179, 6), 'rain', -6), (W(180, 4), 'laugh', -6), (W(182), 'hammer', -8),
    (W(188), 'sparkle', -9), (W(189), 'sparkle', -10), (W(190), 'sparkle', -10), (W(192), 'sparkle', -10),
    (W(195), 'ting', -5), (W(198), 'reveal', -8),
    (W(200, 4), 'tiptoe', -8), (W(207), 'ting', -10),
    (W(209, -4), 'ting', -4), (W(210), 'meow', -5), (W(210, 6), 'whoosh', -9), (W(212), 'hiss', -6), (W(212), 'scamper', -8),
    (W(215), 'scamper', -9), (W(218), 'hiss', -10), (W(219, 10), 'scamper', -10), (W(222), 'laugh', -10),
]
if __name__ == '__main__':
    json.dump(dict(sounds=SOUNDS, cues=CUES), open(os.path.join(ROOT, 'audio', 'sfx', 'cues.json'), 'w'), indent=1)
    print(len(CUES), 'cues,', len(SOUNDS), 'sounds')
